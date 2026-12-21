#!/usr/bin/env python3
"""Финальная отмена своей заявки anna на бесплатном лоте item/17."""
import json
import sys

import sweep_utils as su

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

OUT = su.OUT
RESULT = OUT / "seed_data2.json"
BASE = su.CFG["base_url"].split("/index.php")[0].rstrip("/")
DATA = json.loads(RESULT.read_text(encoding="utf-8"))


def save():
    RESULT.write_text(json.dumps(DATA, ensure_ascii=False, indent=2), encoding="utf-8")


def go(page, url, wait=550):
    for attempt in range(4):
        try:
            su.goto(page, url, wait)
            return True
        except Exception as exc:
            print("[go] retry", str(exc)[:90], flush=True)
            page.wait_for_timeout(900 + attempt * 600)
    return False


def state(page):
    return page.evaluate("""() => {
        const main=document.querySelector('main')||document.body;
        return {text:main.innerText.slice(0,1800),
            buttons:[...main.querySelectorAll('button,a,input[type=submit]')]
              .filter(e=>e.getBoundingClientRect().width)
              .map(e=>({tag:e.tagName.toLowerCase(),text:(e.innerText||e.value||'').trim().slice(0,60),
                        href:e.getAttribute('href')||'',cls:String(e.className||'').slice(0,60),
                        form:e.closest('form')?e.closest('form').outerHTML.slice(0,450):''}))
              .filter(e=>/Заявк|Хочу купить|Купить|Отозвать|Отменить/i.test(e.text))};
    }""")


def main():
    p, browser = su.launch()
    try:
        ctx = browser.new_context(ignore_https_errors=True,
                                  viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(16000)
        ok = False
        for attempt in range(3):
            try:
                ok = su.login(page, "anna")
                if ok:
                    break
            except Exception as exc:
                print("[login]", str(exc)[:100], flush=True)
            page.wait_for_timeout(1800)
        print("anna login:", ok, flush=True)
        seed = json.loads((OUT / "seed_data.json").read_text(encoding="utf-8"))
        url = (seed.get("free_lots") or [{}])[0].get(
            "url", BASE + "/item/17-test-darom-retest-20261125174416")
        go(page, url, 650)
        before = state(page)
        DATA["free_lot_buttons_before_cancel"] = before["buttons"]
        print("до:", [(b["tag"], b["text"]) for b in before["buttons"]], flush=True)
        cancel = page.locator("button:has-text('Отозвать заявку')")
        if not cancel.count():
            cancel = page.locator("text=Отменить заявку")
        if cancel.count():
            cancel.first.evaluate("e=>e.click()")
            page.wait_for_timeout(1000)
            print("заявка отозвана", flush=True)
        else:
            # пробуем все кнопки с «заявк» через JS
            clicked = page.evaluate("""() => {
                const b=[...document.querySelectorAll('main button')].find(e =>
                    /Отозвать|Отменить/.test(e.innerText||'') && /заявк/i.test(e.innerText||''));
                if(b){b.click(); return b.innerText.trim();} return '';
            }""")
            print("JS click:", clicked, flush=True)
            page.wait_for_timeout(1000)
        go(page, url, 650)
        after = state(page)
        DATA["free_lot_buttons"] = after["buttons"]
        DATA["site_review"]["free_lot_final_text"] = after["text"][-800:]
        DATA["notes"] = [n for n in DATA["notes"]
                         if not n.startswith("fatal:")]
        DATA["notes"].append(
            "item/17: заявка anna отозвана; кнопки после отмены: " +
            ", ".join(b["text"] for b in after["buttons"] if b["text"]))
        DATA["notes"] = list(dict.fromkeys(DATA["notes"]))
        save()
        print("после:", [(b["tag"], b["text"]) for b in after["buttons"]], flush=True)
        ctx.close()
    except Exception as exc:
        print("fatal:", type(exc).__name__, str(exc)[:300], flush=True)
        DATA["notes"].append(f"free fatal: {type(exc).__name__}: {str(exc)[:200]}")
        save()
    finally:
        try:
            browser.close()
        finally:
            p.stop()


if __name__ == "__main__":
    main()
