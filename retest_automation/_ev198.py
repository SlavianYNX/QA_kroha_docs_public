#!/usr/bin/env python3
"""#198: скриншот «новый сохранённый аватар + аватар в шапке».

Заказчик просит доказательство: новый аватар в настройках и аватар в шапке.
По факту sweep аватар меняется в обоих местах (дефект: меняется везде,
хотя должен только в настройках).
"""
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_utils import launch, goto, CFG, login, body_text  # noqa: E402

OUT = Path(__file__).resolve().parent / "results" / "evidence_1212"
TMP = Path(__file__).resolve().parent / "results" / "tmp"
TMP.mkdir(parents=True, exist_ok=True)


def banner(page, lines):
    page.evaluate("""(lines) => {
        let b = document.getElementById('qa-ev-banner');
        if (!b) {
            b = document.createElement('div');
            b.id = 'qa-ev-banner';
            b.style.cssText = 'position:fixed;left:8px;top:8px;'
                + 'z-index:2147483647;background:rgba(0,0,0,.88);color:#fff;'
                + 'font:13px/1.5 monospace;padding:10px 14px;border-radius:8px;'
                + 'max-width:94vw;white-space:pre-wrap;pointer-events:none;';
            document.body.appendChild(b);
        }
        b.textContent = lines.join('\\n');
    }""", lines)


def avatar_state(page):
    return page.evaluate("""() => ({
        setting: document.querySelector('.avatar-card img')?.getAttribute('src') || '',
        header: document.querySelector('.user-toggle img')?.getAttribute('src') || '',
        nav: document.querySelector('.user-toggle picture source')
                ?.getAttribute('srcset') || ''
    })""")


def main():
    p, b = launch()
    log = {}
    try:
        ctx = b.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(45000)
        for i in range(3):
            try:
                goto(page, CFG["base_url"], 700)
                break
            except Exception as exc:  # noqa: BLE001
                print("goto retry", i, str(exc)[:60])
                page.wait_for_timeout(2500)
        if not login(page, "authorized"):
            print("нет входа под authorized")
            return
        goto(page, CFG["account_url"] + "?tab=settings", 1200)
        if not page.locator(".avatar-card img").count():
            # пробуем перейти в настройки через меню
            page.locator("a:has-text('Настройки')").first.click()
            page.wait_for_timeout(1000)
        before = avatar_state(page)
        print("before:", before)

        from PIL import Image
        img = TMP / "ev198_avatar.jpg"
        Image.new("RGB", (200, 200), (70, 150, 200)).save(img, "JPEG")
        page.set_input_files("input[name='avatar[]']", str(img))
        page.wait_for_timeout(400)
        page.click("form.avatar-card button[type=submit]")
        page.wait_for_timeout(1500)
        after = avatar_state(page)
        print("after:", after)
        txt = body_text(page, 6000)
        saved = "Сохранено" in txt
        ts = datetime.now().strftime("%d.%m.%Y %H:%M:%S")

        banner(page, [
            "Дефект #198: смена аватара",
            f"до:    настройки={before['setting']}",
            f"       шапка={before['header'] or before['nav']}",
            f"после: настройки={after['setting']}",
            f"       шапка={after['header'] or after['nav']}",
            f"изменение в настройках: {before['setting'] != after['setting']}, "
            f"в шапке: "
            f"{before['header'] != after['header'] or before['nav'] != after['nav']}",
            f"«Сохранено»: {saved}",
            f"дата/время: {ts}",
        ])
        page.wait_for_timeout(500)
        page.screenshot(path=str(OUT / "ev_198_settings.png"))
        # крупный план шапки
        page.screenshot(path=str(OUT / "ev_198_header.png"),
                        clip={"x": 850, "y": 0, "width": 430, "height": 75})
        log = {"before": before, "after": after, "saved": saved, "at": ts,
               "setting_changed": before["setting"] != after["setting"],
               "header_changed": (before["header"] != after["header"]
                                  or before["nav"] != after["nav"])}
        print("log:", log)
        import json
        (OUT / "ev_198.json").write_text(
            json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
        ctx.close()
    finally:
        b.close()
        p.stop()


if __name__ == "__main__":
    main()
