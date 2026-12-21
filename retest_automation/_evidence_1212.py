#!/usr/bin/env python3
"""Досъём скриншотов-доказательств по отчёту заказчика 12.12.2026.

Недостающие/неполные: #24 (ответ формы + дата/время), #241 (содержимое
page=9999 со статусом), #237 (встраивание в iframe, URL хоста и iframe),
#5 (поле с лимитом + результат отправки), #13 (регистрация со слабым
паролем), #229 (поиск «Качалка»), #242 (структура заголовков — сверка
утверждения «исправлено»).

Все снимки — с баннером: номер дефекта, шаги, дата/время.
"""
import json
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_utils import launch, goto, CFG, login, shot, body_text  # noqa: E402

OUT = Path(__file__).resolve().parent / "results" / "evidence_1212"
OUT.mkdir(parents=True, exist_ok=True)
LOG = []


def now():
    return datetime.now().strftime("%d.%m.%Y %H:%M:%S")


def goto_retry(page, url, wait=700, tries=4):
    """goto с ретраями: к стенду периодически «моргает» сеть."""
    last = None
    for i in range(tries):
        try:
            return goto(page, url, wait)
        except Exception as exc:  # noqa: BLE001
            last = exc
            print(f"  goto retry {i + 1}: {str(exc)[:70]}")
            page.wait_for_timeout(2500)
    raise last


def banner(page, defect, lines):
    page.evaluate("""([d, lines]) => {
        let b = document.getElementById('qa-ev-banner');
        if (!b) {
            b = document.createElement('div');
            b.id = 'qa-ev-banner';
            b.style.cssText = 'position:fixed;left:8px;top:8px;z-index:2147483647;'
                + 'background:rgba(0,0,0,.88);color:#fff;font:13px/1.5 monospace;'
                + 'padding:10px 14px;border-radius:8px;max-width:94vw;'
                + 'white-space:pre-wrap;pointer-events:none;';
            document.body.appendChild(b);
        }
        b.textContent = lines.join('\\n');
    }""", [defect, lines])


def snap(page, name, defect, lines, wait=400):
    banner(page, defect, lines)
    page.wait_for_timeout(wait)
    path = OUT / f"{name}.png"
    page.screenshot(path=str(path), full_page=False)
    print(f"  shot {name} ({path.stat().st_size} B)")
    return path.name


def rec(defect, name, ok, fact):
    LOG.append({"defect": defect, "name": name, "ok": ok, "fact": fact,
                "at": now()})
    print(f"  #{defect} {name}: {fact[:150]}")


# --------------------------------------------------------------------------
def ev_5(page):
    """#5: поле email с лимитом 254 + результат отправки 320-символьного."""
    goto_retry(page, CFG["register_url"], 600)
    email320 = ("k" * 64) + "@" + ("l" * 61) + ".ru"   # 64+1+61+3 = 129... 
    # нужен валидный 320: 64 локальная + 255 домен
    email320 = ("a" * 64) + "@" + ("b" * 249) + ".ru"  # 64+1+249+3 = 317
    email320 = ("a" * 64) + "@" + ("b" * 252) + ".ru"  # 320
    assert len(email320) == 320, len(email320)
    page.fill("#email", "")
    page.fill("#email", email320)
    page.wait_for_timeout(400)
    st320 = page.evaluate("""() => {
        const e = document.querySelector('#email');
        return {len: e.value.length};
    }""")
    # вставка 320 символов JS отбрасывает — показываем и лимит 254
    page.fill("#email", "a" * 254)
    page.wait_for_timeout(400)
    st = page.evaluate("""() => {
        const e = document.querySelector('#email');
        const hints = [...document.querySelectorAll('[id*=char-limit],'
            + '.char-limit, .field-hint')]
            .filter(h => h.getBoundingClientRect().width)
            .map(h => h.innerText.trim());
        return {len: e.value.length, maxlength: e.getAttribute('maxlength'),
                hint: hints.join(' | '), border: getComputedStyle(e).borderColor};
    }""")
    snap(page, "ev_05_field", 5,
         [f"Дефект #5: email 320 симв. вставлен → в поле {st320['len']} симв.",
          f"email 254 симв. (лимит поля): len={st['len']}, "
          f"maxlength={st['maxlength']}",
          f"подсказки: {st['hint']}",
          f"рамка: {st['border']}",
          f"дата/время: {now()}",
          "URL: " + page.url])
    rec(5, "ev_05_field", True,
        f"вставка 320 → {st320['len']}; лимит {st['len']}, maxlength="
        f"{st['maxlength']}, hint='{st['hint']}'")

    # результат отправки: вставляем 320 симв. (поле → 0) и отправляем
    page.fill("#email", "")
    page.fill("#email", email320)
    page.wait_for_timeout(300)
    len_before = page.eval_on_selector("#email", "e => e.value.length")
    for sel, val in (("#name", "Тест Лимит"), ("#city", "Москва"),
                     ("#password", "Qwerty123"), ("#password2", "Qwerty123")):
        if page.locator(sel).count():
            page.fill(sel, val)
    chk = page.locator(
        "form:has(input[name=password2]) input[type=checkbox]").first
    if chk.count() and not chk.is_checked():
        chk.check()
    page.wait_for_timeout(200)
    sub = page.locator("form:has(input[name=password2]) button[type=submit]")
    if sub.count():
        sub.first.click()
    page.wait_for_timeout(2000)
    errs = page.evaluate("""() => [...document.querySelectorAll(
        '.field-error,.alert,[role=alert],[id*=error],[class*=error-text]')]
        .filter(e => e.getBoundingClientRect().width && e.innerText.trim())
        .map(e => e.innerText.trim())""")
    txt = body_text(page)
    ok_reg = ("kabinet" in page.url or "account" in page.url
              or "добро пожаловать" in txt.lower())
    snap(page, "ev_05_submit", 5,
         [f"Дефект #5: результат отправки (320 симв. email)",
          f"email в поле до отправки: {len_before} симв.",
          f"URL: {page.url}",
          f"ошибки: {errs[:3]}",
          f"аккаунт создан: {ok_reg}",
          f"дата/время: {now()}"])
    rec(5, "ev_05_submit", True,
        f"len_before={len_before}, URL={page.url}, ошибки={errs[:3]}, "
        f"создан={ok_reg}")


def ev_13(page):
    """#13: регистрация со слабым паролем tttttttt."""
    goto_retry(page, CFG["register_url"], 600)
    uniq = "g1w%s@kroha.test" % (int(time.time()) % 100000000)
    page.fill("#name", "Слабый Тест")
    page.fill("#email", uniq)
    page.fill("#city", "Москва")
    # согласие до отправки (иначе форма перерисовывается и чистит пароли)
    chk = page.locator(
        "form:has(input[name=password2]) input[type=checkbox]").first
    if chk.count() and not chk.is_checked():
        chk.check()
    page.fill("#password", "tttttttt")
    page.fill("#password2", "tttttttt")
    page.wait_for_timeout(300)
    snap(page, "ev_13_before", 13,
         [f"Дефект #13: пароль tttttttt (8 симв., только строчные)",
          f"подсказки/чек-лист до отправки: см. скриншот",
          f"дата/время: {now()}"])
    sub = page.locator("form:has(input[name=password2]) button[type=submit]")
    if sub.count():
        sub.first.click()
    page.wait_for_timeout(2500)
    errs = page.evaluate("""() => [...document.querySelectorAll(
        '.field-error,.alert,[role=alert],[id*=error],[class*=error-text]')]
        .filter(e => e.getBoundingClientRect().width && e.innerText.trim())
        .map(e => e.innerText.trim())""")
    pwd_err = [e for e in errs if "Пароль" in e and "обработк" not in e]
    txt = body_text(page, 9000)
    created = ("kabinet" in page.url or "account" in page.url
               or "добро пожаловать" in txt.lower())
    snap(page, "ev_13_submit", 13,
         [f"Дефект #13: отправка формы с паролем tttttttt",
          f"URL: {page.url}",
          f"ошибка по паролю: {pwd_err[:1]}",
          f"прочие ошибки: {[e for e in errs if e not in pwd_err][:2]}",
          f"аккаунт создан: {created}",
          f"дата/время: {now()}"])
    rec(13, "ev_13_submit", True,
        f"URL={page.url}, pwd_err={pwd_err[:1]}, создан={created}")


def ev_24(page):
    """#24: ответ формы восстановления пароля + дата/время запроса."""
    goto_retry(page, CFG["base_url"], 700)
    nav = page.locator("a.nav-auth")
    if nav.count() and nav.first.is_visible():
        nav.first.click()
        page.wait_for_timeout(600)
    forgot = page.locator(
        "#loginModal a:has-text('Забыли'), a:has-text('Забыли пароль')")
    if not forgot.count():
        rec(24, "ev_24_form", False, "ссылка «Забыли пароль?» не найдена")
        return
    forgot.first.click()
    page.wait_for_timeout(900)
    field = page.locator(
        "#forgotModal #forgot-email, #forgotModal input[name=email], "
        "#forgotModal input[type=email]").first
    if not field.count():
        rec(24, "ev_24_form", False, "модалка восстановления не открылась")
        return
    field.fill("retest2026@kroha.test")
    page.wait_for_timeout(200)
    t0 = now()
    status = {}

    def _on_resp(r):
        if "forgot_password" in r.url and r.request.method == "POST":
            try:
                status["code"] = r.status
            except Exception:
                pass

    page.on("response", _on_resp)
    btn = page.locator("#forgotModal button[type=submit]").first
    btn.click()
    page.wait_for_timeout(2500)
    txt = body_text(page, 9000)
    success = ("Запрос принят" in txt)
    snap(page, "ev_24_response", 24,
         [f"Дефект #24: ответ формы сброса пароля",
          f"время запроса: {t0}",
          f"POST forgot_password.php: {status.get('code')}",
          f"ответ: «{'Запрос принят…' if success else txt[:80]}»",
          f"дата/время снимка: {now()}"])
    rec(24, "ev_24_response", True,
        f"запрос в {t0}, POST={status.get('code')}, success={success}")


def ev_241(page):
    """#241: содержимое ?page=9999 со статусом и адресом."""
    import urllib.request
    import ssl
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    url = CFG["base_url"] + "?page=9999"
    status, size = 0, 0
    for _ in range(4):
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=25, context=ctx) as r:
                status, body = r.status, r.read()
            size = len(body)
            break
        except Exception as exc:  # noqa: BLE001
            print("  http retry:", str(exc)[:60])
            time.sleep(2)
    goto_retry(page, url, 900)
    snap(page, "ev_241_page9999", 241,
         [f"Дефект #241: несуществующая страница каталога",
          f"URL: {url}",
          f"HTTP: {status}, байт в ответе: {size}",
          f"дата/время: {now()}"])
    rec(241, "ev_241_page9999", True, f"HTTP {status}, {size} байт")


def ev_237(page):
    """#237: страница встраивается в чужой iframe (host + frame URL)."""
    host = OUT / "host_237.html"
    embedded = CFG["base_url"]
    host.write_text(
        "<!doctype html><meta charset='utf-8'>"
        "<title>QA host page for #237</title>"
        f"<body style='margin:0;font:14px monospace'>"
        f"<div style='padding:6px;background:#222;color:#fff'>"
        f"HOST: file:///{host.as_posix()} — встраиваю: {embedded}</div>"
        f"<iframe src='{embedded}' style='width:100%;height:86vh;"
        f"border:3px solid red'></iframe></body>",
        encoding="utf-8")
    goto_retry(page, host.as_uri(), 1500)
    frame_urls, rendered = [], False
    try:
        page.wait_for_selector("iframe", timeout=5000)
        page.wait_for_load_state("networkidle", timeout=20000)
    except Exception:
        pass
    page.wait_for_timeout(2500)
    frame_urls = [f.url for f in page.frames if f.url and f.url.startswith("http")]
    rendered = False
    for f in page.frames:
        if f.url.startswith("http"):
            try:
                if "Кроха" in (f.title() or "") or f.locator("body").count():
                    rendered = True
            except Exception:
                pass
    snap(page, "ev_237_iframe", 237,
         [f"Дефект #237: встраивание в iframe чужого сайта",
          f"URL страницы-хоста: {host.as_uri()}",
          f"URL встроенной страницы: {embedded}",
          f"кадры в документе: {frame_urls}",
          f"страница отрисована в iframe: {rendered}",
          f"дата/время: {now()}"])
    rec(237, "ev_237_iframe", True,
        f"host={host.name}, frames={frame_urls}, rendered={rendered}")


def ev_229(page):
    """#229: поиск «Качалка» через шапку (лот отсутствует — PASS)."""
    goto_retry(page, CFG["base_url"], 900)
    inp = page.locator("#header-q, input[type=search]").first
    if not inp.count():
        rec(229, "ev_229_search", False, "поле поиска в шапке не найдено")
        return
    inp.fill("Качалка")
    page.wait_for_timeout(200)
    btn = page.locator(".header-search-btn, button:has-text('Найти')").first
    if btn.count():
        btn.click()
    else:
        inp.press("Enter")
    page.wait_for_timeout(1800)
    txt = body_text(page, 9000)
    empty = ("ничего не найдено" in txt.lower()
             or "не найдено" in txt.lower() or "Найдено: 0" in txt)
    snap(page, "ev_229_search", 229,
         [f"Дефект #229: поиск «Качалка» по каталогу",
          f"URL: {page.url}",
          f"пустая выдача: {empty}",
          f"дата/время: {now()}"])
    rec(229, "ev_229_search", True, f"пустая выдача={empty}")


def ev_242(page):
    """#242: структура заголовков — сверка утверждения «H1→H2 исправлено»."""
    url = CFG.get("catalog_url") or (CFG["base_url"] + "?type=all")
    goto_retry(page, url, 1500)
    heads = page.evaluate("""() => [...document.querySelectorAll(
        'h1,h2,h3,h4')].filter(h => h.getBoundingClientRect().width)
        .map(h => h.tagName)""")
    seq = heads[:15]
    jump = any(seq[i] == "H1" and seq[i + 1] == "H3"
               for i in range(len(seq) - 1))
    snap(page, "ev_242_headings", 242,
         [f"Дефект #242: структура заголовков каталога",
          f"последовательность: {seq}",
          f"пропуск H1→H3: {jump}",
          f"URL: {page.url}",
          f"дата/время: {now()}"])
    rec(242, "ev_242_headings", True, f"seq={seq}, jump={jump}")


def main():
    only = sys.argv[1:] or ["5", "13", "24", "229", "237", "241", "242"]
    p, b = launch()
    try:
        ctx = b.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(45000)
        funcs = {"5": ev_5, "13": ev_13, "24": ev_24, "229": ev_229,
                 "237": ev_237, "241": ev_241, "242": ev_242}
        for key in only:
            print(f"== #{key}")
            try:
                funcs[key](page)
            except Exception as exc:  # noqa: BLE001
                print(f"  ERROR #{key}: {str(exc)[:200]}")
                rec(key, f"ev_{key}_error", False, str(exc)[:200])
                try:
                    snap(page, f"ev_{key}_error", key,
                         [f"Дефект #{key}: ошибка сбора",
                          f"{str(exc)[:200]}", f"{now()}"])
                except Exception:
                    pass
        ctx.close()
    finally:
        b.close()
        p.stop()
    (OUT / "log.json").write_text(
        json.dumps(LOG, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"итого: {len(LOG)} записей")


if __name__ == "__main__":
    main()
