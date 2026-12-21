#!/usr/bin/env python3
"""#43: попытка повторного подтверждения того же номера на тестовом аккаунте id=6."""
import json
import sys

import pma_query
import sweep_utils as su
from sweep_utils import OUT, body_text, goto, shot

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ACCOUNT = su.CFG["account_url"]
RESULT = OUT / "probe_phone43.json"
PHONE = "+79991234567"


def phone_row():
    heads, rows = pma_query.run(
        "SELECT id, phone, phone_verified_at, phone_otp, phone_otp_expires "
        "FROM users WHERE id=6")
    if not rows:
        return {}
    return dict(zip(heads, rows[-1][-len(heads):]))


def main():
    pw, br = su.launch()
    out = {"db_before": phone_row()}
    try:
        ctx = br.new_context(viewport={"width": 1280, "height": 900},
                             ignore_https_errors=True)
        p = ctx.new_page()
        p.set_default_timeout(12000)
        su.login(p, "authorized")
        goto(p, ACCOUNT + "?tab=settings", 650)
        out["controls"] = p.evaluate("""() => [...document.querySelectorAll('button,a')]
          .map(e => ({tag:e.tagName, t:(e.innerText||'').trim().slice(0,60),
                      cls:(''+e.className).slice(0,70), name:e.getAttribute('name')||'',
                      val:e.getAttribute('value')||''}))
          .filter(x => /номер|телефон|код|изменить/i.test(x.t)).slice(0,20)""")
        change = p.locator("button:has-text('Изменить номер'), a:has-text('Изменить номер')").first
        out["change_found"] = change.count() > 0
        if change.count():
            change.click(timeout=5000)
            p.wait_for_timeout(500)
        # Форма телефона лежит Inside <details>/свёрнутого блока — раскрываем.
        p.evaluate("""() => {
          document.querySelectorAll('details').forEach(d => { d.open = true; });
          document.querySelectorAll('[hidden]').forEach(e => {
            if (e.matches('form,div,section') && /phone|тел/i.test(e.outerHTML||'')) {
              e.removeAttribute('hidden');
            }
          });
        }""")
        p.wait_for_timeout(400)
        out["form"] = body_text(p, 6000)[:2800]
        out["form_html"] = p.evaluate("""() => {
          const els=[...document.querySelectorAll('form')]
            .filter(f => /phone|tel|код|номер/i.test(f.innerText||''));
          return els.map(f=>f.outerHTML.slice(0,3000)).slice(0,4);
        }""")
        out["form_shot"] = shot(p, "phone43_form")

        # Пробуем отправить тот же номер.
        inp = p.locator("input[name=phone], input[type=tel]").first
        out["input_found"] = inp.count() > 0
        if inp.count():
            inp.fill(PHONE)
        btn = p.locator("button[type=submit]:visible").last
        out["submit_text"] = btn.inner_text()[:80] if btn.count() else ""
        if btn.count():
            btn.click(timeout=5000)
            p.wait_for_timeout(900)
        out["after_submit_ui"] = body_text(p, 6000)[:2800]
        out["db_after_submit"] = phone_row()
        out["after_submit_shot"] = shot(p, "phone43_submit")

        # Если код сохранился в БД — вводим его.
        otp = out["db_after_submit"].get("phone_otp") or ""
        if otp:
            code = p.locator("input[name=otp], input[name=code], input[inputmode=numeric]").first
            out["otp_input_found"] = code.count() > 0
            if code.count():
                code.fill(otp)
                b = p.locator("button[type=submit]:visible").last
                if b.count():
                    b.click(timeout=5000)
                    p.wait_for_timeout(900)
            out["after_otp_ui"] = body_text(p, 6000)[:2800]
            out["db_after_otp"] = phone_row()
            out["after_otp_shot"] = shot(p, "phone43_otp")
        ctx.close()
    finally:
        br.close()
        pw.stop()
    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for k in ("db_before", "change_found", "input_found", "submit_text",
              "db_after_submit", "otp_input_found", "db_after_otp"):
        print(k, "=", json.dumps(out.get(k), ensure_ascii=False)[:500])
    print("итог:", RESULT)


if __name__ == "__main__":
    main()
