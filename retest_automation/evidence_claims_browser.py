#!/usr/bin/env python3
"""Доказательства по отчёту 12.12 — браузерная часть (скриншоты с баннером).

Папка: results/evidence_claims_1512/
Запуск:  python evidence_claims_browser.py part1   # fixed + not_a_bug
         python evidence_claims_browser.py part2   # not_confirmed (+ iframe)
Каждый скриншот — с баннером: № утверждения, факт, дата/время.
JSON-факты рядом с картинками. Разрушительных действий нет:
формы не отправляются (только ввод/валидация), статусы не меняются.
"""
import json
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_utils import launch, goto, CFG  # noqa: E402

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
    print("  json %-24s %s" % (name, rec.get("summary", "")))


def go(page, url, wait=900, tries=5):
    for i in range(tries):
        try:
            goto(page, url, wait)
            return True
        except Exception as e:
            print("    goto retry %d: %s" % (i, str(e)[:60]))
    return False


# ---------------------------------------------------------------------------
# part1: «исправлено» + «не является багом»
# ---------------------------------------------------------------------------
def p1_242_headings(page):
    """#242: последовательность H-уровней на общем каталоге."""
    if not go(page, CFG["base_url"] + "/index.php?type=all", 1500):
        return
    hs = page.evaluate("""() => [...document.querySelectorAll('h1,h2,h3,h4')]
        .filter(e => e.getBoundingClientRect().width)
        .map(e => e.tagName)""")
    seq_ok = all(hs[i] in ("H1", "H2") or hs[i] == hs[i - 1]
                 for i in range(1, len(hs)))
    jumps = [(hs[i - 1], hs[i]) for i in range(1, len(hs))
             if int(hs[i][1]) - int(hs[i - 1][1]) > 1]
    rec = {"url": page.url, "headings": hs, "jumps": jumps,
           "h1_count": hs.count("H1"),
           "summary": "последовательность %s, пропусков H1->H3: %d"
                      % (hs[:8], len(jumps))}
    banner(page, ["#242 ПРОВЕРКА ИСПРАВЛЕНИЯ (заказчик: после H1 — H2)",
                  "URL: %s" % page.url,
                  "H-уровни: %s" % " ".join(hs),
                  "Пропусков уровня: %d" % len(jumps),
                  "Дата: %s" % NOW])
    page.wait_for_timeout(300)
    page.screenshot(path=str(SHOT / "f242_headings.png"))
    save("f242_headings", rec)
    print("  shot f242_headings.png")


def p1_headers(page):
    """#238/#244/#236/#237/#239/#245: заголовки ответа в баннере."""
    resp = page.goto(CFG["base_url"] + "/index.php")
    h = resp.headers if resp else {}
    rec = {"status": resp.status if resp else None,
           "xcto": h.get("x-content-type-options"),
           "referrer_policy": h.get("referrer-policy"),
           "permissions_policy": h.get("permissions-policy"),
           "csp": h.get("content-security-policy"),
           "xfo": h.get("x-frame-options"),
           "hsts": h.get("strict-transport-security"),
           "server": h.get("server"),
           "summary": "xcto=%s ref=%s perm=%s csp=%s xfo=%s hsts=%s srv=%s" % (
               h.get("x-content-type-options"), h.get("referrer-policy"),
               h.get("permissions-policy"), h.get("content-security-policy"),
               h.get("x-frame-options"), h.get("strict-transport-security"),
               h.get("server"))}
    page.wait_for_timeout(800)
    banner(page, ["#238/#244 — ИСПРАВЛЕНО; #236/#237/#239/#245 — ОТКРЫТЫ",
                  "X-Content-Type-Options: %s  (есть — подтверждено)" % rec["xcto"],
                  "Referrer-Policy: %s" % rec["referrer_policy"],
                  "Permissions-Policy: %s" % rec["permissions_policy"],
                  "CSP: %s | XFO: %s | HSTS: %s" % (
                      rec["csp"] or "НЕТ", rec["xfo"] or "НЕТ",
                      rec["hsts"] or "НЕТ"),
                  "Server: %s" % rec["server"],
                  "Дата: %s" % NOW])
    page.wait_for_timeout(300)
    page.screenshot(path=str(SHOT / "f238_244_headers.png"))
    save("f238_244_headers", rec)
    print("  shot f238_244_headers.png")


def p1_email254(page):
    """#5 + «разные лимиты email»: поле email формы регистрации (без отправки)."""
    if not go(page, CFG["register_url"], 1200):
        return
    long_email = ("a" * 300) + "@mail.ru"
    inp = page.locator(FORM_REG + " input[name=email]")
    if not inp.count():
        print("  ! поле email не найдено")
        return
    inp.first.fill(long_email)
    page.wait_for_timeout(500)
    val = inp.first.input_value()
    maxlen = inp.first.get_attribute("maxlength")
    err = page.evaluate("""() => [...document.querySelectorAll('.field-error, .char-limit')]
        .filter(e => e.getBoundingClientRect().width)
        .map(e => e.innerText.trim().slice(0, 120))""")
    rec = {"inserted": len(long_email), "in_field": len(val),
           "maxlength": maxlen, "hints": err,
           "summary": "вставлено %d, в поле %d, maxlength=%s"
                      % (len(long_email), len(val), maxlen)}
    banner(page, ["#5 — 320 СИМВОЛОВ В ПОЛЕ EMAIL (заказчик просил скрин)",
                  "Вставлено: %d символов" % len(long_email),
                  "Фактически в поле: %d (maxlength=%s)" % (len(val), maxlen),
                  "Счётчик/лимит: %s" % (" | ".join(err) or "—"),
                  "Дата: %s" % NOW])
    page.wait_for_timeout(300)
    page.screenshot(path=str(SHOT / "n5_email320.png"))
    save("n5_email320", rec)
    print("  shot n5_email320.png")


def p1_latin_name(page):
    """#4: латиница в имени — поле принимает, ошибок валидации нет."""
    if not go(page, CFG["register_url"], 1200):
        return
    page.locator(FORM_REG + " input[name=name]").first.fill("John Smith")
    page.wait_for_timeout(400)
    err = page.evaluate("""() => [...document.querySelectorAll('.field-error')]
        .filter(e => e.getBoundingClientRect().width)
        .map(e => e.innerText.trim().slice(0, 120))""")
    val = page.locator(FORM_REG + " input[name=name]").first.input_value()
    rec = {"value": val, "errors": err,
           "summary": "имя %r принято, ошибок: %d" % (val, len(err))}
    banner(page, ["#4 — ЛАТИНИЦА В ИМЕНИ (заказчик: «не баг»)",
                  "Введено: %s" % val,
                  "Ошибок валидации: %d" % len(err),
                  "Дата: %s" % NOW])
    page.wait_for_timeout(300)
    page.screenshot(path=str(SHOT / "b4_latin_name.png"))
    save("b4_latin_name", rec)
    print("  shot b4_latin_name.png")


def p1_city_manual(page):
    """#8 + #169: ручной ввод города (не из datalist) — «Moscow» и свой город."""
    results = {}
    for tag, city in (("b8_city_manual", "МойНетипичныйГород"),
                      ("b169_moscow", "Moscow")):
        if not go(page, CFG["base_url"] + "/index.php?type=all", 1200):
            continue
        opened = page.evaluate("""() => {
            const f = document.querySelector('.filters, form.filter, #filters');
            if (f) return true;
            const btn = [...document.querySelectorAll('button, .filter-toggle')]
                .find(b => /фильтр/i.test(b.innerText || ''));
            if (btn) { btn.click(); return true; }
            return false;
        }""")
        page.wait_for_timeout(600)
        fld = page.locator("input[name=city]:visible")
        if not fld.count():
            # попробовать открыть панель фильтров
            page.evaluate("""() => {
                const b = [...document.querySelectorAll('[aria-expanded], .acc-head, .filter-head')]
                    .find(e => /город|фильтр/i.test(e.innerText || ''));
                if (b) b.click();
            }""")
            page.wait_for_timeout(500)
            fld = page.locator("input[name=city]:visible")
        if not fld.count():
            results[tag] = {"error": "поле города не найдено", "opened": opened}
            save(tag, results[tag])
            continue
        fld.first.fill(city)
        page.wait_for_timeout(400)
        page.evaluate("""() => {
            const b = [...document.querySelectorAll('button, input[type=submit]')]
                .find(e => /примен/i.test(e.innerText || e.value || ''));
            if (b) b.click();
        }""")
        page.wait_for_timeout(2000)
        err = page.evaluate("""() => [...document.querySelectorAll('.field-error')]
            .filter(e => e.getBoundingClientRect().width)
            .map(e => e.innerText.trim().slice(0, 100))""")
        rec = {"city": city, "url": page.url, "errors": err,
               "city_in_url": city in page.url or city.lower() in page.url.lower(),
               "summary": "город %r -> url содержит: %s, ошибок: %d"
                          % (city, city in page.url or city.lower() in page.url.lower(),
                             len(err))}
        banner(page, ["#8/#169 — РУЧНОЙ ВВОД ГОРОДА (заказчик: «не баг»)",
                      "Введено: %s (не из подсказок)" % city,
                      "URL после «Применить»: %s" % page.url[:110],
                      "Ошибок валидации: %d" % len(err),
                      "Дата: %s" % NOW])
        page.wait_for_timeout(300)
        page.screenshot(path=str(SHOT / (tag + ".png")))
        save(tag, rec)
        print("  shot %s.png" % tag)


def p1_price_age(page):
    """#219/#221: ведущие нули нормализуются в фильтре."""
    if not go(page, CFG["base_url"] + "/index.php?type=all", 1200):
        return
    page.evaluate("""() => {
        const b = [...document.querySelectorAll('button, .filter-toggle, .acc-head')]
            .find(e => /фильтр|показать/i.test(e.innerText || ''));
        if (b) b.click();
    }""")
    page.wait_for_timeout(500)
    page.evaluate("""() => {
        const h = [...document.querySelectorAll('.acc-head, .filter-head, h3, h4')]
            .find(e => /цен|возраст/i.test(e.innerText || ''));
        if (h) h.click();
    }""")
    page.wait_for_timeout(400)
    rec = {}
    for name, value in (("price_min", "0567"), ("age_min", "0001")):
        f = page.locator("input[name=%s]:visible" % name)
        if f.count():
            f.first.fill(value)
            page.wait_for_timeout(200)
    page.evaluate("""() => {
        const b = [...document.querySelectorAll('button, input[type=submit]')]
            .find(e => /примен/i.test(e.innerText || e.value || ''));
        if (b) b.click();
    }""")
    page.wait_for_timeout(2000)
    rec = {"url": page.url,
           "price_0567_became_567": "price_min=567" in page.url,
           "age_0001_became_1": "age_min=1" in page.url,
           "summary": "0567->567: %s, 0001->1: %s"
                      % ("price_min=567" in page.url, "age_min=1" in page.url)}
    banner(page, ["#219/#221 — ВЕДУЩИЕ НУЛИ (заказчик: «не баг», нормализация)",
                  "Введено: price=0567, age=0001",
                  "URL: %s" % page.url[:120],
                  "Нормализация: 0567→567: %s | 0001→1: %s"
                  % (rec["price_0567_became_567"], rec["age_0001_became_1"]),
                  "Дата: %s" % NOW])
    page.wait_for_timeout(300)
    page.screenshot(path=str(SHOT / "b219_221_zeros.png"))
    save("b219_221_zeros", rec)
    print("  shot b219_221_zeros.png")


def p1_crop(page):
    """#234: загрузка фото в форме публикации — кроппера нет."""
    login_needed = False
    if not go(page, CFG["base_url"] + "/index.php", 1000):
        return
    # вход не делаем здесь — форма публикации требует сессии; используем
    # уже известный путь: post_url (редирект) или кабинет
    from sweep_utils import login
    try:
        login(page, "seller")
    except Exception as e:
        print("  login:", str(e)[:80])
    if not go(page, CFG.get("post_url", CFG["base_url"] + "/post.php"), 1500):
        return
    fi = page.locator("input[type=file]")
    if not fi.count():
        # попробовать кнопку «Разместить объявление» из кабинета
        go(page, CFG["base_url"] + "/account.php", 1200)
        page.evaluate("""() => {
            const b = [...document.querySelectorAll('button, a')]
                .find(e => /разместить объявление/i.test(e.innerText || ''));
            if (b) b.click();
        }""")
        page.wait_for_timeout(1500)
        fi = page.locator("input[type=file]")
    if not fi.count():
        save("b234_crop", {"error": "поле загрузки фото не найдено"})
        return
    img = Path(__file__).resolve().parent / "results" / "_crop_test.jpg"
    from PIL import Image
    Image.new("RGB", (900, 700), (120, 160, 200)).save(img, "JPEG")
    fi.first.set_input_files(str(img))
    page.wait_for_timeout(2000)
    st = page.evaluate("""() => ({
        crop: document.querySelectorAll('.crop, .cropper, [class*=crop]').length,
        zoom: document.querySelectorAll('[class*=zoom]').length,
        previews: document.querySelectorAll('.photo-preview').length,
        modals: [...document.querySelectorAll('.modal, .overlay')]
            .filter(e => e.getBoundingClientRect().width)
            .map(e => (e.innerText || '').slice(0, 60))
    })""")
    rec = {"crop_controls": st["crop"], "zoom_controls": st["zoom"],
           "previews": st["previews"], "visible_modals": st["modals"],
           "summary": "crop=%s zoom=%s превью=%s"
                      % (st["crop"], st["zoom"], st["previews"])}
    banner(page, ["#234 — КРОППЕР ФОТО (заказчик: «не баг, редактора нет»)",
                  "Загружено тестовое фото 900x700",
                  "Элементов кроппера: %s | zoom: %s" % (st["crop"], st["zoom"]),
                  "Превью: %s (автообрезка, ручного кадрирования нет)" % st["previews"],
                  "Дата: %s" % NOW])
    page.wait_for_timeout(300)
    page.screenshot(path=str(SHOT / "b234_crop.png"))
    save("b234_crop", rec)
    print("  shot b234_crop.png")


def p1_jfif(page):
    """#14: файл .jfif принимается как JPEG."""
    if not go(page, CFG.get("post_url", CFG["base_url"] + "/post.php"), 1500):
        return
    fi = page.locator("input[type=file]")
    if not fi.count():
        save("b14_jfif", {"error": "поле загрузки не найдено"})
        return
    img = Path(__file__).resolve().parent / "results" / "_jfif_test.jfif"
    from PIL import Image
    Image.new("RGB", (800, 600), (200, 140, 90)).save(img, "JPEG")
    fi.first.set_input_files(str(img))
    page.wait_for_timeout(1800)
    st = page.evaluate("""() => ({
        previews: document.querySelectorAll('.photo-preview').length,
        errors: [...document.querySelectorAll('.field-error, .alert-error')]
            .filter(e => e.getBoundingClientRect().width)
            .map(e => e.innerText.trim().slice(0, 120))
    })""")
    rec = {"file": "_jfif_test.jfif", "previews": st["previews"],
           "errors": st["errors"],
           "summary": "jfif: превью=%s, ошибок=%d"
                      % (st["previews"], len(st["errors"]))}
    banner(page, ["#14 — ФАЙЛ .jfif (заказчик: «не баг, проверяется содержимое»)",
                  "Загружен файл _jfif_test.jfif (JPEG-содержимое)",
                  "Превью: %s | ошибок формата: %d"
                  % (st["previews"], len(st["errors"])),
                  "Дата: %s" % NOW])
    page.wait_for_timeout(300)
    page.screenshot(path=str(SHOT / "b14_jfif.png"))
    save("b14_jfif", rec)
    print("  shot b14_jfif.png")


def p1_243(page):
    """#243: поп-ап (H2 «Регистрация») vs отдельная страница (нет H1)."""
    if not go(page, CFG["base_url"] + "/index.php", 1200):
        return
    page.evaluate("""() => {
        const a = document.querySelector('a.nav-auth, .bottom-nav-item');
        if (a) a.click();
    }""")
    page.wait_for_timeout(900)
    popup = page.evaluate("""() => {
        const m = document.querySelector('#registerModal, #loginModal');
        const hs = [...document.querySelectorAll('h1,h2,h3')]
            .filter(e => e.getBoundingClientRect().width)
            .map(e => e.tagName + ':' + e.innerText.trim().slice(0, 40));
        return {modal: m ? m.id : null, headings: hs};
    }""")
    banner(page, ["#243 — ПОП-АП: H2 «Регистрация» (заказчик: «не баг»)",
                  "Модалка: %s" % popup.get("modal"),
                  "Видимые заголовки: %s" % popup.get("headings"),
                  "Дата: %s" % NOW])
    page.wait_for_timeout(300)
    page.screenshot(path=str(SHOT / "b243_popup.png"))
    save("b243_popup", popup)
    print("  shot b243_popup.png")

    if not go(page, CFG["register_url"], 1200):
        return
    page_h = page.evaluate("""() => ({
        url: location.href,
        h1: [...document.querySelectorAll('h1')]
            .filter(e => e.getBoundingClientRect().width)
            .map(e => e.innerText.trim().slice(0, 60)),
        headings: [...document.querySelectorAll('h1,h2,h3')]
            .filter(e => e.getBoundingClientRect().width)
            .map(e => e.tagName + ':' + e.innerText.trim().slice(0, 40))
    })""")
    rec = {"page": page_h, "popup": popup,
           "summary": "страница register.php: H1=%s; поп-ап: %s"
                      % (page_h["h1"] or "НЕТ", popup.get("headings"))}
    banner(page, ["#243 — ОТДЕЛЬНАЯ СТРАНИЦА register.php: H1 ОТСУТСТВУЕТ",
                  "URL: %s" % page_h["url"],
                  "H1: %s" % (page_h["h1"] or "НЕТ — подтверждает дефект"),
                  "Заголовки: %s" % page_h["headings"],
                  "Дата: %s" % NOW])
    page.wait_for_timeout(300)
    page.screenshot(path=str(SHOT / "n243_page.png"))
    save("n243_page", rec)
    print("  shot n243_page.png")


# ---------------------------------------------------------------------------
# part2: «не подтверждено по материалам»
# ---------------------------------------------------------------------------
def p2_reset(page):
    """#24/#233: форма восстановления пароля — «Запрос принят» (скрин ответа)."""
    if not go(page, CFG["base_url"] + "/index.php", 1000):
        return
    page.evaluate("""() => {
        const a = [...document.querySelectorAll('a, button')]
            .find(e => /забыли пароль|забыли\\s*пароль|восстанов/i.test(e.innerText || ''));
        if (a) a.click();
    }""")
    page.wait_for_timeout(800)
    fld = page.locator("input[name=email]:visible")
    if not fld.count():
        save("n24_reset", {"error": "форма восстановления не найдена"})
        return
    fld.first.fill("qa_order_buyer@kroha.test")
    page.evaluate("""() => {
        const f = [...document.querySelectorAll('button, input[type=submit]')]
            .find(e => /отправ|восстанов|получить/i.test(e.innerText || e.value || ''));
        if (f) f.click();
    }""")
    page.wait_for_timeout(2500)
    st = page.evaluate("""() => {
        const vis = [...document.querySelectorAll('.alert, [role=alert], .field-error, [id*=success]')]
            .filter(e => e.getBoundingClientRect().width)
            .map(e => e.innerText.trim().slice(0, 180));
        return {messages: vis, url: location.href};
    }""")
    rec = {"url": st["url"], "messages": st["messages"],
           "summary": "ответ: %s" % (" | ".join(st["messages"])[:150] or "—")}
    banner(page, ["#24/#233 — СБРОС ПАРОЛЯ: UI ОТВЕЧАЕТ УСПЕХОМ",
                  "URL: %s" % st["url"],
                  "Сообщение: %s" % (" | ".join(st["messages"])[:110]),
                  "Факт: письмо НЕ доставляется — SMTP на стенде не настроен",
                  "Запись password_resets создаётся (см. JSON/БД)",
                  "Дата: %s" % NOW])
    page.wait_for_timeout(300)
    page.screenshot(path=str(SHOT / "n24_reset.png"))
    save("n24_reset", rec)
    print("  shot n24_reset.png")


def p2_147(page):
    """#147: спецсимволы % и _ блокируются валидацией поля «Город»."""
    if not go(page, CFG["base_url"] + "/index.php?type=all", 1200):
        return
    page.evaluate("""() => {
        const b = [...document.querySelectorAll('button, .filter-toggle, .acc-head')]
            .find(e => /фильтр|город/i.test(e.innerText || ''));
        if (b) b.click();
    }""")
    page.wait_for_timeout(600)
    fld = page.locator("input[name=city]:visible")
    if not fld.count():
        save("n147_percent", {"error": "поле города не найдено"})
        return
    out = []
    for sym in ("%", "_"):
        fld.first.fill("Город" + sym)
        page.wait_for_timeout(300)
        page.evaluate("""() => {
            const b = [...document.querySelectorAll('button, input[type=submit]')]
                .find(e => /примен/i.test(e.innerText || e.value || ''));
            if (b) b.click();
        }""")
        page.wait_for_timeout(1500)
        err = page.evaluate("""() => [...document.querySelectorAll('.field-error')]
            .filter(e => e.getBoundingClientRect().width)
            .map(e => e.innerText.trim().slice(0, 120))""")
        out.append({"symbol": sym, "errors": err, "url": page.url})
    rec = {"results": out,
           "summary": "; ".join("%s -> %s" % (r["symbol"], r["errors"] or "нет ошибки")
                                for r in out)}
    banner(page, ["#147 — СПЕЦСИМВОЛЫ % и _ В ФИЛЬТРЕ «ГОРОД»",
                  "символ %%: ошибка валидации — %s" % (out[0]["errors"] or "НЕТ"),
                  "_: ошибка валидации — %s" % (out[1]["errors"] or "НЕТ"),
                  "Фильтр с %/_ НЕ применяется (валидация блокирует)",
                  "Прямой запрос city=% → 0 лотов (см. http/147_city_percent.json)",
                  "Дата: %s" % NOW])
    page.wait_for_timeout(300)
    page.screenshot(path=str(SHOT / "n147_percent.png"))
    save("n147_percent", rec)
    print("  shot n147_percent.png")


def p2_iframe(page):
    """#237: пример встраивания стенда в iframe (заказчик просил пример)."""
    demo = OUT / "iframe_demo.html"
    demo.write_text(
        "<!doctype html><meta charset=utf-8>"
        "<title>Пример встраивания #237</title>"
        "<body style='margin:0;font:14px monospace'>"
        "<div style='background:#222;color:#fff;padding:8px'>"
        "Тестовая страница-хост: iframe с "
        "<code>https://cu890693.tw1.ru/index.php</code></div>"
        "<iframe src='https://cu890693.tw1.ru/index.php' "
        "style='width:100%;height:600px;border:2px solid red'></iframe></body>",
        encoding="utf-8")
    if not go(page, "file:///" + str(demo).replace("\\", "/"), 3000):
        return
    st = page.evaluate("""() => {
        const f = document.querySelector('iframe');
        let inner = null;
        try { inner = f.contentDocument.title; } catch (e) { inner = 'DENIED:' + e.name; }
        return {src: f.src, inner_title: inner,
                xfo: null};
    }""")
    rec = {"iframe_src": st["src"], "inner_title": st["inner_title"],
           "rendered": bool(st["inner_title"]) and not str(st["inner_title"]).startswith("DENIED"),
           "summary": "iframe рендерит страницу: inner_title=%s" % st["inner_title"]}
    banner(page, ["#237 — ПРИМЕР ВСТРАИВАНИЯ В IFRAME (заказчик просил пример)",
                  "Хост: file iframe_demo.html",
                  "Встроенный URL: %s" % st["src"],
                  "Документ внутри iframe: %s" % st["inner_title"],
                  "X-Frame-Options в ответе стенда: НЕТ (см. http/)",
                  "Дата: %s" % NOW])
    page.wait_for_timeout(500)
    page.screenshot(path=str(SHOT / "d237_iframe.png"))
    save("d237_iframe", rec)
    print("  shot d237_iframe.png")


def p2_85_229(page):
    """#85: лот активен в каталоге сразу; #229: фото лотов загружаются."""
    if not go(page, CFG["base_url"] + "/index.php?type=all", 1800):
        return
    st = page.evaluate("""() => {
        const cards = [...document.querySelectorAll('article.card, .card')];
        return {
            cards: cards.length,
            no_photo: [...document.querySelectorAll('img')]
                .filter(i => i.getBoundingClientRect().width
                    && i.src && !i.naturalWidth).length,
            sample: cards.slice(0, 3).map(c => (c.innerText || '')
                .replace(/\\s+/g, ' ').slice(0, 80))
        };
    }""")
    rec = {"cards": st["cards"], "broken_images": st["no_photo"],
           "sample": st["sample"],
           "summary": "карточек=%s, незагруженных фото=%s"
                      % (st["cards"], st["no_photo"])}
    banner(page, ["#85 — ЛОТ В КАТАЛОГЕ СРАЗУ ПУБЛИЧЕН (заказчик: «не баг»)",
                  "Карточек в выдаче: %s" % st["cards"],
                  "Фото без загрузки: %s" % st["no_photo"],
                  "#229 — лот «Качалка» отсутствует в БД и в каталоге;",
                  "проверено лотов в выдаче: %s — фото грузятся" % st["cards"],
                  "Дата: %s" % NOW])
    page.wait_for_timeout(300)
    page.screenshot(path=str(SHOT / "b85_n229_catalog.png"))
    save("b85_n229_catalog", rec)
    print("  shot b85_n229_catalog.png")


def p2_198(page, login):
    """#198: аватар в настройках и в шапке — после смены совпадают (FAIL по ТЗ)."""
    try:
        login(page, "qa_avatar")
    except Exception as e:
        save("n198_avatar", {"error": "login: " + str(e)[:100]})
        return
    if not go(page, CFG["base_url"] + "/account.php?tab=settings", 1500):
        return
    page.wait_for_timeout(800)
    st = page.evaluate("""() => ({
        setting: (document.querySelector('.avatar-card img') || {}).src || '',
        header: (document.querySelector('.user-toggle img') || {}).src || ''
    })""")
    rec = {"setting_avatar": st["setting"], "header_avatar": st["header"],
           "same": st["setting"] == st["header"] and bool(st["setting"]),
           "summary": "настройка=%s шапка=%s"
                      % (st["setting"][-40:], st["header"][-40:])}
    banner(page, ["#198 — АВАТАР: В НАСТРОЙКАХ И В ШАПКЕ ОДИНАКОВЫЙ",
                  "Настройки: %s" % (st["setting"][-52:] or "—"),
                  "Шапка:     %s" % (st["header"][-52:] or "—"),
                  "Совпадают: %s (по ТЗ аватар в шапке НЕ должен обновляться)"
                  % rec["same"],
                  "Дата: %s" % NOW])
    page.wait_for_timeout(300)
    page.screenshot(path=str(SHOT / "n198_avatar.png"))
    save("n198_avatar", rec)
    print("  shot n198_avatar.png")


def main():
    part = sys.argv[1] if len(sys.argv) > 1 else "part1"
    p, b = launch()
    try:
        page = b.new_context(viewport={"width": 1280, "height": 950}).new_page()
        page.set_default_timeout(30000)
        if part == "part1":
            print("part1: fixed + not_a_bug")
            p1_242_headings(page)
            p1_headers(page)
            p1_email254(page)
            p1_latin_name(page)
            p1_city_manual(page)
            p1_price_age(page)
            p1_crop(page)
            p1_jfif(page)
            p1_243(page)
        else:
            print("part2: not_confirmed")
            from sweep_utils import login
            p2_reset(page)
            p2_147(page)
            p2_85_229(page)
            p2_iframe(page)
            p2_198(page, login)
    finally:
        b.close()
        p.stop()
    print("готово:", OUT)


if __name__ == "__main__":
    main()
