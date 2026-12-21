#!/usr/bin/env python3
"""Продвинуть item/24 вместо проданного item/16 для проверок #151/#170–#172."""
import json
import sys

from sweep_utils import OUT, body_text, goto, launch, login, shot

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = "https://cu890693.tw1.ru"
RESULT = OUT / "seed_promo_item24.json"


def main():
    out = {"steps": []}
    pw, br = launch()
    try:
        ctx = br.new_context(viewport={"width": 1280, "height": 900},
                              ignore_https_errors=True)
        p = ctx.new_page()
        p.set_default_timeout(15000)
        out["login"] = bool(login(p, "masha"))
        for kind in ("bump", "highlight"):
            goto(p, f"{BASE}/promote.php?type=item&id=24", 700)
            text = body_text(p, 2500)
            form = p.locator(f"form:has(input[name=kind][value='{kind}'])").first
            if not form.count():
                out["steps"].append({"kind": kind, "status": "НЕТ ФОРМЫ",
                                     "text": text[:300]})
                continue
            form.locator("button[type=submit]").first.evaluate("e => e.click()")
            p.wait_for_timeout(1500)
            if "payment_mock" in p.url:
                btn = p.locator("button:has-text('Оплатить успешно'), a:has-text('Оплатить успешно')").first
                if btn.count():
                    btn.evaluate("e => e.click()")
                    p.wait_for_timeout(1800)
            out["steps"].append({"kind": kind, "url": p.url,
                                 "text_tail": body_text(p, 700)[-220:]})
        out["shot"] = shot(p, "seed_promo_item24")
        goto(p, BASE + "/index.php?type=all", 800)
        out["catalog"] = p.evaluate("""() => [...document.querySelectorAll('article.card')]
            .slice(0,5).map(e => ({title:(e.innerText||'').trim().replace(/\\n/g,' | ').slice(0,90),
                                   promoted:e.classList.contains('is-promoted')}))""")
        ctx.close()
    finally:
        br.close()
        pw.stop()
    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(" promotional steps:", len(out["steps"]))
    print(" catalog:", out.get("catalog"))


if __name__ == "__main__":
    main()
