#!/usr/bin/env python3
"""Диаг #13 с перехватом POST register.php: статус и тело ответа."""
import json
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_utils import launch, goto, CFG, body_text  # noqa: E402

OUT = Path(__file__).resolve().parent / "results" / "evidence_1212"


def main():
    p, b = launch()
    cap = {"post": None, "resp": None}
    try:
        ctx = b.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(45000)

        def on_resp(r):
            if "register" in r.url and r.request.method == "POST":
                cap["post"] = r.url
                cap["resp"] = {"status": r.status,
                               "location": r.headers.get("location")}
                try:
                    body = r.text()
                    cap["resp"]["body"] = body[:1500]
                except Exception as exc:  # noqa: BLE001
                    cap["resp"]["body_err"] = str(exc)[:100]

        page.on("response", on_resp)
        for i in range(3):
            try:
                goto(page, CFG["register_url"], 700)
                break
            except Exception as exc:  # noqa: BLE001
                print("goto retry", i, str(exc)[:60])
                page.wait_for_timeout(2500)
        uniq = "g1w%s@kroha.test" % (int(time.time() % 100000000))
        page.fill("#name", "Тест Диаг")
        page.fill("#email", uniq)
        page.fill("#city", "Москва")
        chk = page.locator(
            "form:has(input[name=password2]) input[type=checkbox]").first
        if chk.count() and not chk.is_checked():
            chk.check()
        page.fill("#password", "tttttttt")
        page.fill("#password2", "tttttttt")
        page.wait_for_timeout(300)
        page.locator(
            "form:has(input[name=password2]) button[type=submit]").first.click()
        page.wait_for_timeout(3500)

        txt = body_text(page, 9000)
        created = ("kabinet" in page.url or "account" in page.url
                   or "добро пожаловать" in txt.lower())
        print("time:", datetime.now().strftime("%d.%m.%Y %H:%M:%S"))
        print("created:", created, "URL:", page.url)
        print("POST:", json.dumps(cap, ensure_ascii=False)[:1600])
        page.screenshot(path=str(OUT / "ev_13_post.png"))
        (OUT / "ev_13_post.json").write_text(
            json.dumps({"created": created, "url": page.url, **cap},
                       ensure_ascii=False, indent=1), encoding="utf-8")
        ctx.close()
    finally:
        b.close()
        p.stop()


if __name__ == "__main__":
    main()
