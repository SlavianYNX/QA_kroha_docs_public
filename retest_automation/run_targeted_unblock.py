#!/usr/bin/env python3
"""Точечный перезапуск разблокированных кейсов: 41,43,142,143,144,181."""
import json
import sys
import traceback

import sweep_all
import sweep_g5_admin as g5
import sweep_g8_unblock as g8
from sweep_utils import OUT, launch, login

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

TARGETS = {41, 43, 142, 143, 144, 181}
new = {}


def capture(num, verdict, fact, shot=""):
    n = int(num)
    if n not in TARGETS:
        return
    new[str(n)] = {"group": "targeted_unblock_30.11.2026",
                   "verdict": str(verdict).upper(),
                   "fact": str(fact), "shot": str(shot),
                   "date": "30.11.2026"}
    print(f"  #{n:<3} {verdict:<8} {str(fact)[:220]}", flush=True)


def main():
    pw, browser = launch()
    try:
        # g8 uses its own contexts internally; give it a base page.
        ctx = browser.new_context(viewport={"width": 1280, "height": 720},
                                  ignore_https_errors=True)
        page = ctx.new_page()
        page.set_default_timeout(12000)
        # Run only selected g8 functions by monkey-patching NUMS/log flow? Easier: call individually.
        data = g8.load()
        def safe(num, fn):
            try:
                fn()
            except Exception as e:
                capture(num, "BLOCKED", f"ошибка: {str(e)[:180]}")

        # #41
        def c41():
            p = g8.user_page(page, "qa_moderator") or page
            g8.goto(p, g8.CFG["base_url"].replace("index.php", "item.php?id=54"), 600)
            txt = g8.body_text(p, 4000)
            ok = "на проверке" in txt.lower()
            capture(41, "PASS" if ok else "FAIL",
                    f"item.php?id=54: статус 'На проверке'={ok}; {txt[:220]}",
                    g8.shot(p, "u41"))
        safe(41, c41)

        # #43
        def c43():
            p = g8.user_page(page, "authorized") or page
            g8.goto(p, g8.ACCOUNT + "?tab=settings", 600)
            import pma_query as pq
            old = pq.run("SELECT phone,phone_verified_at,phone_otp FROM users WHERE id=6")
            old_row = old[1][-3:] if len(old) > 1 else []
            inp = p.locator("form.phone-block input[name=phone], input[name=phone]").first
            btn = p.locator("form.phone-block button[type=submit], button:has-text('Отправить код')").first
            if not inp.count() or not btn.count():
                capture(43, "BLOCKED", f"форма не найдена; {g8.body_text(p,250)[:180]}", g8.shot(p, "u43"))
                return
            inp.fill("+79990000043")
            btn.click(timeout=5000)
            p.wait_for_timeout(1500)
            after = g8.body_text(p, 4000)
            new = pq.run("SELECT phone,phone_verified_at,phone_otp FROM users WHERE id=6")
            new_row = new[1][-3:] if len(new) > 1 else []
            already = "уже подтверж" in after.lower()
            same = len(old_row) == 3 and old_row == new_row
            otp_empty = len(new_row) == 3 and new_row[2] in ("NULL", "", None)
            capture(43, "PASS" if (already and same and otp_empty) else "FAIL",
                    f"UI уже подтверждён={already}; БД без изменений={same and otp_empty}; до={old_row} после={new_row}; {after[:220]}",
                    g8.shot(p, "u43"))
        safe(43, c43)

        # #142-144 via g5 handlers as admin (simpler, already patched)
        ctx5 = browser.new_context(viewport={"width": 1280, "height": 720},
                                   ignore_https_errors=True)
        p5 = ctx5.new_page()
        p5.set_default_timeout(20000)
        login(p5, "admin")
        for num, fn in ((143, g5.check143), (142, g5.check142), (144, g5.check144)):
            try:
                v, f = fn(p5)
                capture(num, v, f, g5.shot(p5, f"u{num}"))
            except Exception as e:
                capture(num, "BLOCKED", f"ошибка: {str(e)[:180]}")
        ctx5.close()

        # #181 - see note
        capture(181, "BLOCKED",
                "Сделка #7 (resolved dispute, order_disputes id=1) доступна buyer/seller, "
                "но в UI нет кнопки/формы для повторного открытия спора; в разделе "
                "«Платежи» виден только «Решено: возврат отклонён». Нужна механика "
                "повторного спора или подтверждённый сценарий воспроизведения.")

        ctx.close()
    finally:
        browser.close()
        pw.stop()

    path = OUT / "sweep_results.json"
    all_results = json.loads(path.read_text(encoding="utf-8"))
    all_results.update(new)
    path.write_text(json.dumps(all_results, ensure_ascii=False, indent=1),
                    encoding="utf-8")
    (OUT / "targeted_unblock.json").write_text(
        json.dumps(new, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\nupdated", len(new))


if __name__ == "__main__":
    main()
