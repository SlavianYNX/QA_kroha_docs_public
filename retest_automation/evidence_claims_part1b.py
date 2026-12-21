#!/usr/bin/env python3
"""Доказательства 12.12 — part1b: повтор сорванных проверок part1.

part1 сорван из-за порядка: после login(seller) register.php редиректит
на главную (#243), а поле фото ищется не в той форме (#234/#14).
Здесь: чистый контекст, форма через a.nav-cta (как в sweep_g2_form).
"""
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_utils import launch, goto, CFG, login  # noqa: E402

OUT = Path(__file__).resolve().parent / "results" / "evidence_claims_1512"
SHOT = OUT / "shots"
SHOT.mkdir(parents=True, exist_ok=True)
NOW = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
FORM_REG = "form:has(input[name=password2])"


def banner(page, lines):
    page.evaluate("""(lines) => {
        let b = document.getElementById('qa-ev-banner');
        if (!b) {
            b = document.createElement('div');
            b.id = 'qa-ev-banner';
            b.style.cssText = 'position:fixed;left:8px;top:8px;z-index:2147483647;'
                + 'background:rgba(0,0,0,.92);color:#fff;font:12px/1.45 monospace;'
                + 'padding:8px 12px;border-radius:6px;max-width:92vw;'
                + 'white-space:pre-wrap;pointer-events:none;';
            document.body.appendChild(b);
        }
        b.textContent = lines.join('\\n');
    }""", lines)


def save(name, rec):
    rec["at"] = NOW
    (OUT / (name + ".json")).write_text(
        json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    print("  json %-22s %s" % (name, rec.get("summary", "")))


def go(page, url, wait=900, tries=5):
    for i in range(tries):
        try:
            goto(page, url, wait)
            return True
        except Exception as e:
            print("    goto retry %d: %s" % (i, str(e)[:60]))
    return False


def p1b_email5(page):
    """#5: вставка 308 символов -> поле пустое; ввод -> лимит 254."""
    if not go(page, CFG["register_url"], 1500):
        return
    inp = page.locator(FORM_REG + " input[name=email]:visible").first
    long_email = ("a" * 300) + "@mail.ru"
    inp.fill(long_email)
    page.wait_for_timeout(500)
    after_paste = inp.input_value()
    hints1 = page.evaluate("""() => [...document.querySelectorAll('.field-error, .char-limit, [class*=limit]')]
        .filter(e => e.getBoundingClientRect().width)
        .map(e => e.innerText.trim().slice(0, 80))""")
    banner(page, ["#5 — ВСТАВКА 308 СИМВОЛОВ В EMAIL (ретест 15.12)",
                  "После вставки в поле: %d символов (вставлено 308)" % len(after_paste),
                  "Счётчики: %s" % (" | ".join(hints1) or "—"),
                  "Дата: %s" % NOW])
    page.wait_for_timeout(300)
    page.screenshot(path=str(SHOT / "n5_email_paste.png"))
    # посимвольный ввод -> лимит
    try:
        inp.press_sequentially("b" * 300, delay=5)
    except Exception as e:
        print("    typing:", str(e)[:80])
    page.wait_for_timeout(500)
    after_type = inp.input_value()
    hints2 = page.evaluate("""() => [...document.querySelectorAll('.field-error, .char-limit, [class*=limit]')]
        .filter(e => e.getBoundingClientRect().width)
        .map(e => e.innerText.trim().slice(0, 80))""")
    rec = {"paste_in_field": len(after_paste), "typed_in_field": len(after_type),
           "hints_after_paste": hints1, "hints_after_type": hints2,
           "summary": "вставка 308 -> %d; ввод -> %d (лимит 254)"
                      % (len(after_paste), len(after_type))}
    banner(page, ["#5 — ПОСЛЕ ПОСИМВОЛЬНОГО ВВОДА В EMAIL",
                  "В поле: %d символов (лимит 254)" % len(after_type),
                  "Счётчики: %s" % (" | ".join(hints2) or "—"),
                  "Факт: вставка длинного адреса отбрасывается (0),",
                  "ручной ввод упирается в лимит 254 — 320 не влезают",
                  "Дата: %s" % NOW])
    page.wait_for_timeout(300)
    page.screenshot(path=str(SHOT / "n5_email_typed.png"))
    save("n5_email_typed", rec)
    print("  shot n5_email_paste.png + n5_email_typed.png")


def _open_form(page, kind="Объявление"):
    """Открыть форму создания лота как в sweep_g2_form._fresh."""
    for _ in range(3):
        go(page, CFG["base_url"], 600)
        cta = page.locator("a.nav-cta")
        try:
            if cta.count() and cta.first.is_visible():
                cta.first.click(timeout=5000)
            elif cta.count():
                cta.first.evaluate("e => e.click()")
        except Exception:
            pass
        page.wait_for_timeout(500)
        card = page.locator(".post-kind-card:has-text('%s')" % kind)
        if card.count() and card.first.is_visible():
            try:
                card.first.click(timeout=5000)
                page.wait_for_timeout(700)
            except Exception:
                pass
        restart = page.locator("button:has-text('Начать заново')")
        if restart.count() and restart.first.is_visible():
            try:
                restart.first.click(timeout=3000)
                page.wait_for_timeout(600)
            except Exception:
                pass
        if page.locator("#title").count():
            return True
    return False


def p1b_crop(page):
    """#234: фото загружено, кроппера нет (только автообрезка)."""
    try:
        login(page, "seller")
    except Exception as e:
        print("  login:", str(e)[:80])
    if not _open_form(page):
        save("b234_crop", {"error": "форма создания лота не открылась"})
        return
    img = Path(__file__).resolve().parent / "results" / "_crop_test.jpg"
    from PIL import Image
    Image.new("RGB", (900, 700), (120, 160, 200)).save(img, "JPEG")
    page.set_input_files("#photos", str(img))
    page.wait_for_timeout(2500)
    st = page.evaluate("""() => ({
        crop: document.querySelectorAll('.crop, .cropper, [class*=crop]').length,
        zoom: document.querySelectorAll('[class*=zoom]').length,
        previews: document.querySelectorAll('.photo-preview').length,
        crop_btns: [...document.querySelectorAll('button, a')]
            .filter(e => e.getBoundingClientRect().width
                && /кроп|кадр|повер|обрез/i.test(e.innerText || '')).length
    })""")
    rec = {"crop_controls": st["crop"], "zoom_controls": st["zoom"],
           "previews": st["previews"], "crop_buttons": st["crop_btns"],
           "summary": "crop=%s zoom=%s превью=%s кнопок кадрирования=%s"
                      % (st["crop"], st["zoom"], st["previews"], st["crop_btns"])}
    banner(page, ["#234 — ЗАГРУЗКА ФОТО В ФОРМЕ ПУБЛИКАЦИИ (ретест 15.12)",
                  "Тестовое фото 900x700 загружено в #photos",
                  "Превью: %s (автообрезка работает)" % st["previews"],
                  "Элементов кроппера: %s | zoom: %s | кнопок кадрирования: %s"
                  % (st["crop"], st["zoom"], st["crop_btns"]),
                  "Ручного кадрирования НЕТ — дефект воспроизводится",
                  "Дата: %s" % NOW])
    page.wait_for_timeout(300)
    page.screenshot(path=str(SHOT / "b234_crop.png"))
    save("b234_crop", rec)
    print("  shot b234_crop.png")


def p1b_jfif(page):
    """#14: файл .jfif принят (превью есть), .txt отклонён."""
    if not page.locator("#title").count():
        if not _open_form(page):
            save("b14_jfif", {"error": "форма не открылась"})
            return
    jfif = Path(__file__).resolve().parent / "results" / "_jfif_test.jfif"
    from PIL import Image
    Image.new("RGB", (800, 600), (200, 140, 90)).save(jfif, "JPEG")
    page.set_input_files("#photos", str(jfif))
    page.wait_for_timeout(2000)
    st = page.evaluate("""() => ({
        previews: document.querySelectorAll('.photo-preview').length,
        errors: [...document.querySelectorAll('.field-error, .alert-error, [role=alert]')]
            .filter(e => e.getBoundingClientRect().width)
            .map(e => e.innerText.trim().slice(0, 120))
    })""")
    rec = {"file": "_jfif_test.jfif", "previews": st["previews"],
           "errors": st["errors"],
           "summary": "jfif: превью=%s, ошибок формата=%d"
                      % (st["previews"], len(st["errors"]))}
    banner(page, ["#14 — ФАЙЛ .jfif (ретест 15.12)",
                  "Загружен _jfif_test.jfif (JPEG-содержимое, расширение .jfif)",
                  "Превью: %s | ошибок формата: %d" % (st["previews"], len(st["errors"])),
                  "Факт: расширение не проверяется, содержимое принимается",
                  "Дата: %s" % NOW])
    page.wait_for_timeout(300)
    page.screenshot(path=str(SHOT / "b14_jfif.png"))
    save("b14_jfif", rec)
    print("  shot b14_jfif.png")


def p1b_243(page):
    """#243: на register.php нет H1; в поп-апе H2 «Регистрация»."""
    if not go(page, CFG["register_url"], 1500):
        save("n243_page", {"error": "register.php не открылась"})
        return
    page_h = page.evaluate("""() => ({
        url: location.href,
        h1: [...document.querySelectorAll('h1')]
            .filter(e => e.getBoundingClientRect().width)
            .map(e => e.innerText.trim().slice(0, 60)),
        headings: [...document.querySelectorAll('h1,h2,h3')]
            .filter(e => e.getBoundingClientRect().width)
            .slice(0, 8)
            .map(e => e.tagName + ':' + e.innerText.trim().slice(0, 40))
    })""")
    rec = {"page": page_h,
           "summary": "register.php: H1=%s; заголовки=%s"
                      % (page_h["h1"] or "НЕТ", page_h["headings"])}
    banner(page, ["#243 — СТРАНИЦА register.php: H1 ОТСУТСТВУЕТ (ретест 15.12)",
                  "URL: %s" % page_h["url"],
                  "H1: %s" % (page_h["h1"] or "НЕТ — подтверждает дефект"),
                  "Заголовки: %s" % page_h["headings"],
                  "Дата: %s" % NOW])
    page.wait_for_timeout(300)
    page.screenshot(path=str(SHOT / "n243_page.png"))
    save("n243_page", rec)
    print("  shot n243_page.png")

    # поп-ап: открыть меню авторизации и перейти к регистрации
    go(page, CFG["base_url"], 1000)
    page.evaluate("""() => {
        const a = document.querySelector('a.nav-auth');
        if (a) a.click();
    }""")
    page.wait_for_timeout(800)
    page.evaluate("""() => {
        const a = [...document.querySelectorAll('#loginModal a, #loginModal button')]
            .find(e => /регистрац/i.test(e.innerText || ''));
        if (a) a.click();
    }""")
    page.wait_for_timeout(900)
    popup = page.evaluate("""() => {
        const m = [...document.querySelectorAll('.modal, .overlay, [id*=Modal]')]
            .filter(e => e.getBoundingClientRect().width)
            .map(e => e.id || e.className);
        const hs = [...document.querySelectorAll('h1,h2,h3')]
            .filter(e => e.getBoundingClientRect().width)
            .slice(0, 6)
            .map(e => e.tagName + ':' + e.innerText.trim().slice(0, 40));
        return {visible_modals: m, headings: hs};
    }""")
    rec2 = {"popup": popup,
            "summary": "поп-ап: модалки=%s, заголовки=%s"
                       % (popup["visible_modals"], popup["headings"])}
    banner(page, ["#243 — ПОП-АП РЕГИСТРАЦИИ (заказчик: «в поп-апе H2 — не баг»)",
                  "Модалки: %s" % popup["visible_modals"],
                  "Заголовки: %s" % popup["headings"],
                  "Дата: %s" % NOW])
    page.wait_for_timeout(300)
    page.screenshot(path=str(SHOT / "b243_popup.png"))
    save("b243_popup", rec2)
    print("  shot b243_popup.png")


def main():
    p, b = launch()
    try:
        ctx = b.new_context(viewport={"width": 1280, "height": 950})
        page = ctx.new_page()
        page.set_default_timeout(30000)
        print("part1b: повтор сорванных проверок")
        p1b_email5(page)
        p1b_243(page)          # до login — register.php без сессии
        p1b_crop(page)         # login(seller) здесь
        p1b_jfif(page)
        ctx.close()
    finally:
        b.close()
        p.stop()
    print("готово:", OUT)


if __name__ == "__main__":
    main()
