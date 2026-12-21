#!/usr/bin/env python3
"""Проверка #65: удалить свой тестовый лот через кабинет."""
import json
import re
import sys

import sweep_utils as su

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

RESULT = su.OUT / "seed_data.json"
DATA = json.loads(RESULT.read_text(encoding="utf-8"))
rec = DATA["delete65"]


def save():
    RESULT.write_text(json.dumps(DATA, ensure_ascii=False, indent=2), encoding="utf-8")


def main():
    p, browser = su.launch()
    try:
        ctx = browser.new_context(ignore_https_errors=True)
        page = ctx.new_page()
        page.set_default_timeout(12000)
        print("masha login:", su.login(page, "masha"), flush=True)
        item_id = re.search(r"/item/(\d+)", rec.get("lot_url", ""))
        item_id = item_id.group(1) if item_id else "18"
        responses = []

        def on_response(r):
            if r.request.method != "GET":
                responses.append({"status": r.status, "url": r.url[:160],
                                  "method": r.request.method})
        page.on("response", on_response)

        def on_dialog(d):
            try:
                d.accept()
                rec["dialog"] = d.message[:200]
            except Exception:
                pass
        page.on("dialog", on_dialog)

        su.goto(page, su.CFG["account_url"] + "?tab=items", 700)
        btn = page.locator(f'article.mng-card[data-item-id="{item_id}"] button[value="delete"]')
        rec["delete_button_count"] = btn.count()
        if not btn.count():
            rec["status"] = "NO_DELETE_UI"
            rec["reason"] = "кнопки button[value=delete] в карточке лота нет"
        else:
            btn.first.click(force=True, timeout=5000)
            page.wait_for_timeout(1600)
            rec["http_status"] = responses[-1]["status"] if responses else None
            rec["responses"] = responses[-5:]
            rec["page_after_click"] = su.body_text(page, 2500)[-500:]
            su.goto(page, su.CFG["account_url"] + "?tab=items", 700)
            still = rec["title"] in su.body_text(page, 8000)
            rec["still_present"] = still
            rec["status"] = "DELETED" if not still else "STILL_PRESENT"
            rec["verification_url"] = su.CFG["account_url"] + "?tab=items"
            if still:
                rec["reason"] = "после нажатия кнопки удаления лот остался в кабинете"
            print("[delete65]", rec["status"], "http", rec["http_status"], flush=True)
        ctx.close()
    except Exception as exc:
        rec["status"] = "ERROR"
        rec["reason"] = f"{type(exc).__name__}: {str(exc)[:300]}"
        print("[delete65] error:", rec["reason"], flush=True)
    finally:
        save()
        try:
            browser.close()
        finally:
            p.stop()


if __name__ == "__main__":
    main()
