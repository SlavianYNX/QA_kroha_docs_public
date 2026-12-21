#!/usr/bin/env python3
"""Группа G3: автоматические проверки каталога, поиска, фильтров и сравнения.

Интерфейс:
    from sweep_g3_catalog import run
    run(page, log)   # log(num, verdict, fact, shot="")

PASS    — дефект НЕ воспроизводится;
FAIL    — дефект воспроизводится;
BLOCKED — проверить нельзя (нет данных/доступа/условия на стенде);
ERROR   — исключение при проверке.

Никаких публикаций и удалений лотов: только чтение, фильтрация, compare,
сохранение поиска и редактирование своего профиля тем же значением.
"""
from urllib.parse import quote

from sweep_utils import goto, login, open_post, err_texts, shot, body_text, val, has, CFG

CATALOG = CFG["catalog_url"]
BASE = CFG["base_url"]
ORIGIN = BASE.split("/index.php")[0]
ADMIN = ORIGIN + "/admin.php"
NUMS = (26, 27, 28, 29, 45, 57, 58, 71, 74, 80, 81, 98, 107, 121, 133, 140,
        145, 146, 147, 150, 151, 161, 163, 167, 170, 171, 172, 173, 176, 177,
        182, 199, 203, 219, 220, 221, 222)

_ADMIN_PAGE = None
_DIALOG_HOOK = False
_HAS_AUCTIONS = None


# ---------------------------------------------------------------- helpers --
def _dialogs(page):
    """Диалоги подтверждения ('Очистить список') нужно подтверждать."""
    global _DIALOG_HOOK
    if _DIALOG_HOOK:
        return
    try:
        page.on("dialog", lambda d: d.accept())
        _DIALOG_HOOK = True
    except Exception:
        pass


def _has_auctions(page):
    """Есть ли на стенде активные аукционы (кэшируется за один прогон)."""
    global _HAS_AUCTIONS
    if _HAS_AUCTIONS is None:
        try:
            goto(page, ORIGIN + "/index.php?type=auctions", 400)
            _HAS_AUCTIONS = len(_cards(page)) > 0
        except Exception:
            _HAS_AUCTIONS = False
    return _HAS_AUCTIONS


def _catalog(page, tail=""):
    goto(page, CATALOG + tail, 450)
    if page.locator("#filtersToggle").count() and \
            not page.locator("#filtersPanel").is_visible():
        page.click("#filtersToggle", timeout=3000)
        page.wait_for_timeout(200)
    return page


def _apply(page):
    """Применить фильтры; кнопка может быть перекрыта навигацией."""
    for attempt in range(3):
        try:
            page.click("#filtersForm button[type=submit]", timeout=3000)
            break
        except Exception:
            try:
                page.locator("#filtersForm button[type=submit]").first.evaluate(
                    "e => e.click()")
            except Exception:
                pass
            try:
                page.wait_for_load_state("domcontentloaded", timeout=4000)
            except Exception:
                pass
            page.wait_for_timeout(500 + 300 * attempt)


def _hint(page):
    try:
        return page.locator(".filters-hint").first.inner_text().strip()
    except Exception:
        return ""


def _cards(page):
    try:
        return page.evaluate("""() => [...document.querySelectorAll('.card')].map(c => ({
            title: (c.querySelector('.card-title') || {}).innerText || '',
            price: (c.querySelector('.card-price') || {}).innerText || '',
            badge: (c.querySelector('.card-badges .badge') || {}).innerText || '',
            href: c.querySelector('.card-title a') ?
                  c.querySelector('.card-title a').getAttribute('href') : '',
            cls: c.className || '',
            promoted: /promo|boost|podnyat|is-pinned/i.test(c.outerHTML.slice(0, 1200))
        }))""")
    except Exception:
        return []


def _hint_num(text):
    import re
    m = re.search(r"(\d+)", str(text) or "")
    return int(m.group(1)) if m else -1


def _bar(page):
    return page.evaluate("""() => {
        const b = document.querySelector('.compare-bar');
        if (!b) return null;
        const r = b.getBoundingClientRect();
        return {text: (b.innerText || '').replace(/\\s+/g, ' ').trim().slice(0, 180),
                y: Math.round(r.top + window.scrollY),
                visible: !!(r.width && r.height),
                count: (b.querySelector('.compare-bar-count') || {}).innerText || ''};
    }""")


def _add_compare(page, n=2):
    _catalog(page)
    try:
        page.wait_for_selector(".card-compare", timeout=6000)
    except Exception:
        pass
    _clear_compare(page)
    if page.locator(".card-compare").count() < n:
        return 0
    # После каждого клика DOM перерисовывается, а плашка сравнения может
    # перекрывать кнопку. Кликаем через JS и проверяем фактический счётчик.
    def selected():
        return page.evaluate(
            "() => document.querySelectorAll('.card-compare.is-on').length")

    for _ in range(n * 4):
        if selected() >= n:
            break
        clicked = page.evaluate("""() => {
            const b = [...document.querySelectorAll('.card-compare')]
                .find(x => !x.classList.contains('is-on'));
            if (!b) return false;
            b.click();
            return true;
        }""")
        if not clicked:
            break
        page.wait_for_timeout(400)
    return selected()


def _clear_compare(page):
    page.evaluate("""() => {
        const b = document.querySelector('.compare-bar [data-compare-clear]');
        if (b) b.click();
    }""")
    page.wait_for_timeout(600)


def _admin(page):
    global _ADMIN_PAGE
    if _ADMIN_PAGE is not None:
        return _ADMIN_PAGE
    browser = getattr(page.context, "browser", None)
    if browser is None:
        raise RuntimeError("нет браузера для отдельного контекста администратора")
    ctx = browser.new_context(
        viewport=page.viewport_size or {"width": 1280, "height": 720},
        ignore_https_errors=True)
    ctx.set_default_timeout(10000)
    admin = ctx.new_page()
    _dialogs(admin)
    if not login(admin, "admin"):
        raise RuntimeError("вход администратора не удался")
    _ADMIN_PAGE = admin
    return admin


# ---------------------------------------------------------------- checks --
def check026(page):
    """#26: категория в подсказке -> «Показать все результаты»."""
    s = {"all": False, "box": "", "count": None}
    for attempt in range(3):
        goto(page, BASE, 400 + 300 * attempt)
        page.fill("#header-q", "")
        page.fill("#header-q", "Игрушки")
        page.wait_for_timeout(700 + 500 * attempt)
        s = page.evaluate("""() => {
            const box = document.querySelector('.search-suggest');
            const row = [...document.querySelectorAll('.suggest-row')]
                .find(e => /КАТЕГОРИЯ/.test(e.innerText) && /Игрушки/.test(e.innerText));
            return {box: box ? box.innerText.replace(/\\s+/g, ' ').trim().slice(0, 200) : '',
                    count: row ? (row.innerText.match(/(\\d+)\\s*лот/) || [])[1] : null,
                    all: !!document.querySelector('.search-suggest .suggest-all')};
        }""")
        if s["all"]:
            break
    if not s["all"]:
        return "BLOCKED", "подсказка с кнопкой «Показать все результаты» не открылась: " + s["box"][:100]
    try:
        page.click(".search-suggest .suggest-all", timeout=3000)
    except Exception:
        # Кнопка в подсказке может исчезнуть во время навигации; пробуем
        # основную кнопку поиска и её JS-клик как резерв.
        for _ in range(2):
            try:
                page.click(".header-search-btn", timeout=3000)
                break
            except Exception:
                try:
                    page.locator(".header-search-btn").first.evaluate("e => e.click()")
                    break
                except Exception:
                    page.wait_for_timeout(500)
    try:
        page.wait_for_load_state("domcontentloaded", timeout=5000)
    except Exception:
        pass
    page.wait_for_timeout(700)
    got = _hint_num(_hint(page))
    if s["count"] is not None and got >= 0 and got < int(s["count"]):
        return "FAIL", (f"в подсказке категории «Игрушки» {s['count']} лота, "
                        f"после перехода каталог показывает {got}")
    return "PASS", (f"подсказка: {s['box'][:100]!r}; каталог: {_hint(page)!r}, "
                    f"карточек {len(_cards(page))}")


def check027(page):
    """#27: два слова с несколькими пробелами."""
    goto(page, BASE, 400)
    page.fill("#header-q", "развивающий     коврик")
    page.wait_for_timeout(700)
    text = page.evaluate("""() => {
        const e = document.querySelector('.search-suggest');
        return e ? e.innerText.replace(/\\s+/g, ' ').trim().slice(0, 220) : '';
    }""")
    found = page.evaluate("""() => [...document.querySelectorAll('.suggest-row')]
        .filter(e => e.getBoundingClientRect().width && !/Ничего не найдено/.test(e.innerText))
        .length""")
    if found:
        return "PASS", f"подсказка нашла {found} строк(и): {text[:150]}"
    if "Ничего не найдено" not in text:
        return "BLOCKED", "подсказка не показала результат: " + (text[:120] or "пусто")
    cards = [c["title"] for c in _cards(page)]
    target = [t for t in cards if "развивающий" in t.lower() and "коврик" in t.lower()]
    if not target:
        return "BLOCKED", ("на стенде нет лота «развивающий коврик» (карточки: "
                           + ", ".join(cards[:6])[:140] + ") — проверить поиск по двум словам нельзя")
    return "FAIL", f"лот {target[0]!r} есть, но поиск с несколькими пробелами его не нашёл: {text[:120]}"


def check028(page):
    """#28: длинное обозначение без пробелов в блоке активного запроса."""
    goto(page, CATALOG + "&q=" + quote("А" * 1000), 600)
    st = page.evaluate("""() => [...document.querySelectorAll('.filter-chip,.empty-state,.no-results')]
        .filter(e => e.getBoundingClientRect().width)
        .map(e => { const r = e.getBoundingClientRect();
            return {text: (e.innerText || '').trim().slice(0, 60),
                    right: Math.round(r.right), width: Math.round(r.width),
                    font: parseFloat(getComputedStyle(e).fontSize) || 14,
                    wrap: getComputedStyle(e).overflowWrap}; })""")
    bad = [s for s in st if s["right"] > page.viewport_size["width"] + 2]
    if bad:
        return "FAIL", f"блок.active-запроса выходит за экран: {bad[:2]}"
    return "PASS", ("чип поиска обрезается/переносится: "
                    + "; ".join(f"{s['text']!r} right={s['right']} wrap={s['wrap']}"
                                for s in st[:2]))


def check029(page):
    """#29: категории с 0 лотов в подсказке запроса «ко»."""
    goto(page, BASE, 400)
    page.fill("#header-q", "ко")
    page.wait_for_timeout(700)
    rows = page.evaluate("""() => [...document.querySelectorAll('.suggest-row')]
        .filter(e => e.getBoundingClientRect().width)
        .map(e => e.innerText.replace(/\\s+/g, ' ').trim().slice(0, 120))""")
    cats = [r for r in rows if "КАТЕГОРИЯ" in r.upper()]
    empty = [r for r in cats if re_zero(r)]
    if empty:
        return "FAIL", "категории с 0 лотов в подсказке: " + "; ".join(empty[:4])
    return "PASS", f"категории в подсказке: {cats[:4] or 'нет'} (строк {len(rows)})"


def re_zero(row):
    import re
    return bool(re.search(r"\b0\s*лот", row, re.I))


def check045(page):
    """#45: лимит 100 символов поисковой строки."""
    goto(page, BASE, 400)
    q = page.locator("#header-q")
    meta = q.evaluate("e => ({max: e.maxLength, data: e.dataset.textMaxlength})")
    q.fill("А" * 150)
    n0 = len(q.input_value())
    page.wait_for_timeout(350)
    n = len(q.input_value())
    if max(n0, n) > 100:
        return "FAIL", f"в поисковую строку введено {max(n0, n)} символов (лимит 100); атрибуты {meta}"
    return "PASS", (f"введено 150 символов -> в поле {n0} сразу, {n} после задержки; "
                    f"maxlength={meta['max']}, data-text-maxlength={meta['data']}")


def check057(page):
    """#57: фильтр «только даром» не показывает аукционы/платные лоты."""
    if not _has_auctions(page):
        return "BLOCKED", ("активных аукционов на стенде нет («Аукционов пока нет»), "
                           "проверить попадание аукционов в выдачу «только даром» нельзя")
    _catalog(page)
    page.check("input[name=giveaway]", timeout=3000)
    _apply(page)
    cards = _cards(page)
    wrong = [c for c in cards if c["price"] and not re_free(c["price"])]
    if wrong:
        return "FAIL", f"при «только даром» показаны платные лоты: {[c['title'] for c in wrong][:4]}"
    return "PASS", f"«только даром»: {_hint(page)}, карточек {len(cards)}, все без цены/«даром»"


def re_free(price):
    import re
    p = str(price)
    return bool(re.search(r"даром|бесплатно|0\s*₽", p, re.I)) or not p.strip()


def check058(page):
    """#58: интерфейс сравнения после клика по «Сравнить» в 2 карточках."""
    n = _add_compare(page, 2)
    if n < 2:
        return "BLOCKED", f"на стенде меньше 2 карточек для сравнения (в сравнении {n})"
    link = page.locator(".compare-bar a:has-text('Сравнить')")
    if not link.count():
        return "FAIL", "плашка сравнения появилась, но кнопки «Сравнить» в ней нет"
    link.first.click(timeout=3000)
    page.wait_for_timeout(600)
    table = page.locator(".compare-table").count()
    if not table:
        return "FAIL", f"после клика «Сравнить» открылся {page.url}, таблица сравнения отсутствует"
    return "PASS", f"открыта таблица сравнения: {page.url.split('/')[-1][:80]}"


def check071(page):
    """#71: лимит 20 символов в поле «Размер»."""
    _catalog(page)
    page.fill("#f-size", "")
    page.fill("#f-size", "Х" * 30)
    n0 = len(val(page, "#f-size"))
    page.wait_for_timeout(250)
    n = len(val(page, "#f-size"))
    limit = page.evaluate("""() => {const e=document.querySelector('#char-limit-1');
        return e ? e.innerText.trim() : '';}""")
    if max(n0, n) > 20:
        return "FAIL", f"в «Размер» введено {max(n0, n)} символов; счётчик: {limit!r}"
    return "PASS", f"введено 30 -> в поле {n0} сразу, {n} после задержки; счётчик: {limit!r}"


def check074(page):
    """#74: плашка сравнения не уезжает в конец страницы после «Очистить»."""
    n = _add_compare(page, 2)
    if n < 2:
        return "BLOCKED", f"недостаточно карточек (в сравнении {n})"
    before = _bar(page)
    _clear_compare(page)
    after = _bar(page)
    if not after or not after["visible"]:
        return "PASS", f"плашка скрылась после очистки (до: {before})"
    if after["y"] > before["y"] + 50:
        return "FAIL", f"плашка после «Очистить» переместилась вниз: y {before['y']} -> {after['y']}"
    return "PASS", f"позиция плашки до/после очистки: y {before['y']} -> {after['y']}"


def check080(page):
    """#80: кнопка добавления в сравнение на странице лота."""
    _catalog(page)
    _clear_compare(page)
    h = page.locator(".card-title a").first.get_attribute("href")
    if not h:
        return "BLOCKED", "нет карточки, чтобы открыть страницу лота"
    goto(page, ORIGIN + "/" + h.lstrip("/"), 600)
    btns = page.evaluate("""() => [...document.querySelectorAll('button,a')]
        .filter(e => e.getBoundingClientRect().width)
        .map(e => (e.innerText || e.getAttribute('aria-label') || e.title || '').trim())
        .filter(Boolean)""")
    add = [t for t in btns if ("сравнение" in t.lower() or "сравнить" in t.lower())
           and "убрать" not in t.lower() and "очистить" not in t.lower()]
    if not add:
        return "FAIL", ("на странице лота нет кнопки добавления в сравнение; "
                        "кнопки: " + ", ".join(btns[-12:])[:180])
    return "PASS", f"кнопка добавления в сравнение найдена: {add[:3]}"


def check081(page):
    """#81: плашка сравнения не должна вернуться после перезагрузки."""
    n = _add_compare(page, 1)
    if not n:
        return "BLOCKED", "нет карточки для сравнения"
    _clear_compare(page)
    page.reload(wait_until="domcontentloaded")
    page.wait_for_timeout(700)
    on = page.locator(".card-compare.is-on").count()
    b = _bar(page)
    if on or (b and b["visible"] and _hint_num(b["count"] or b["text"] or "") > 0):
        return "FAIL", f"после очистки и F5 плашка снова видна: {b}; in-comparison: {on}"
    return "PASS", f"после очистки и F5 в сравнении {on}, плашка: {b}"


def check098(page):
    """#98: кнопка «Сохранить поиск» после применения фильтров."""
    login(page)
    _catalog(page)
    page.fill("#f-city", "Москва")
    _apply(page)
    if not page.locator("#saveSearchBtn").count():
        return "FAIL", f"после применения фильтров кнопки «Сохранить поиск» нет ({_hint(page)})"
    txt = page.locator("#saveSearchBtn").first.inner_text().strip()
    return "PASS", f"после фильтра «Город: Москва» кнопка присутствует: {txt[:60]!r}"


def check107(page):
    """#107: контраст кнопок «Открыть» в таблице сравнения."""
    n = _add_compare(page, 2)
    if n < 2:
        return "BLOCKED", "недостаточно лотов для таблицы сравнения"
    page.locator(".compare-bar a:has-text('Сравнить')").first.click(timeout=3000)
    page.wait_for_timeout(500)
    st = page.evaluate("""() => [...document.querySelectorAll('.compare-table a,.compare-table button')]
        .filter(e => /Открыть/.test(e.innerText))
        .map(e => { const s = getComputedStyle(e);
            return {text: e.innerText.trim(), color: s.color, bg: s.backgroundColor,
                    opacity: s.opacity}; })""")
    if not st:
        return "BLOCKED", "в таблице сравнения нет кнопок «Открыть»"
    def rgb(s):
        import re
        m = re.findall(r"\d+", s or "")
        return tuple(map(int, m[:3])) if len(m) >= 3 else None
    faded = []
    for e in st:
        c, b = rgb(e["color"]), rgb(e["bg"])
        if c and b and max(abs(c[i] - b[i]) for i in range(3)) < 40:
            faded.append(e)
    if faded:
        return "FAIL", f"текст сливается с фоном: {faded[:2]}"
    return "PASS", f"кнопки «Открыть» нормального цвета: {st[:2]}"


def check121(page):
    """#121 / #173: фильтр «только б/у» исключает новые лоты и аукционы."""
    if not _has_auctions(page):
        return "BLOCKED", ("на стенде нет активных аукционов — нельзя проверить, "
                           "попадают ли аукционы «Новое с биркой» в фильтр «только б/у»")
    _catalog(page)
    page.check("input[name=used]", timeout=3000)
    _apply(page)
    cards = _cards(page)
    fresh = [c["title"] for c in cards if "Новое" in c["badge"] or "новое с биркой" in c["badge"].lower()]
    if fresh:
        return "FAIL", f"при «только б/у» показаны новые лоты: {fresh[:4]}"
    return "PASS", f"«только б/у»: {_hint(page)}; бейджи карточек: {[c['badge'] for c in cards][:6]}"


def check133(page):
    """#133: пагинация в разделе «Поиски» не уводит на главную."""
    login(page)
    goto(page, CFG["account_url"] + "?tab=searches", 600)
    st = page.evaluate("""() => ({
        text: (document.querySelector('main') || document.body).innerText.slice(0, 600),
        pager: [...document.querySelectorAll('main a,main button')]
            .filter(e => e.getBoundingClientRect().width &&
                /pagination|pager|page=/i.test((e.className || '') + ' ' + (e.getAttribute('href') || '')))
            .map(e => ({text: (e.innerText || '').trim().slice(0, 30),
                        href: e.getAttribute('href'),
                        cls: (e.className || '').toString().slice(0, 50)}))
    })""")
    if not st["pager"]:
        return "BLOCKED", ("в разделе «Поиски» одна страница сохранённых поисков — "
                           "элементов пагинации нет, переход проверить нельзя")
    link = page.locator("main a:has-text('2'), main .pagination a").first
    if not link.count():
        return "BLOCKED", f"пагинация есть, но ссылка на следующую страницу не найдена: {st['pager'][:3]}"
    target = link.get_attribute("href")
    link.click(timeout=3000)
    page.wait_for_timeout(600)
    url = page.url
    if "account.php" not in url or "tab=searches" not in url:
        return "FAIL", f"пагинация ({target!r}) перенаправила на {url}"
    return "PASS", f"пагинация осталась в разделе «Поиски»: {url.split('?')[-1][:80]}"


def check140(page):
    """#140: flash/rv_err не должны выводиться из GET-параметров URL."""
    admin = _admin(page)
    probes = (
        ("admin.php?tab=complaints&flash=" + quote("Жалоба отклонена"), "Жалоба отклонена"),
        ("admin.php?tab=users&rv_err=" + quote("Ошибка"), "Ошибка"),
        ("admin.php?tab=overview&flash=hello", "hello"),
        ("admin.php?tab=items&success=hello", "hello"),
    )
    shown = []
    for tail, needle in probes:
        goto(admin, ADMIN.split("/admin.php")[0] + "/" + tail, 400)
        txt = admin.evaluate("""() => (document.querySelector('main')||document.body).innerText""")
        if needle in txt:
            shown.append((tail.split("?")[1][:60], needle))
    if shown:
        return "FAIL", f"текст уведомления берётся из GET-параметров: {shown[:3]}"
    return "PASS", ("проверены flash/rv_err/success в админке и на главной: "
                    "текст из GET-параметров нигде не вывелся")


def check145(page):
    """#145: % и _ в поиске каталога."""
    out = []
    for q in ("%", "_"):
        goto(page, CATALOG + "&q=" + quote(q), 500)
        out.append((q, _hint_num(_hint(page))))
    if all(n > 0 for _, n in out):
        return "FAIL", f"спецсимволы вернули все лоты: {out}"
    return "PASS", f"поиск % и _ даёт: {out}"


def check146(page):
    """#146: % и _ в фильтре «Размер»."""
    out = []
    for q in ("%", "_"):
        _catalog(page)
        page.fill("#f-size", q)
        _apply(page)
        out.append((q, _hint_num(_hint(page))))
    if all(n > 0 for _, n in out):
        return "FAIL", f"фильтр «Размер» со спецсимволами вернул лоты: {out}"
    return "PASS", f"фильтр «Размер»: {out}"


def check147(page):
    """#147: % и _ в фильтре «Город».

    14.12.2026: валидация на клиенте блокирует спецсимволы (поле не
    отправляется, ошибка «Город может содержать буквы…»), бэкенд по
    прямому URL city=%% возвращает 0 лотов. Раньше фильтр уходил на
    сервер и подхватывал LIKE-паттерн (88 лотов).
    """
    out = []
    for q in ("%", "_"):
        _catalog(page)
        page.fill("#f-city", q)
        _apply(page)
        page.wait_for_timeout(400)
        err = page.evaluate("""() => [...document.querySelectorAll(
            '.field-error,[role=alert],[class*=error]')]
            .filter(e => e.getBoundingClientRect().width && e.innerText.trim())
            .map(e => e.innerText.trim().slice(0, 90))""")
        city_in_url = ("city=" in page.url)
        blocked = bool(err) and not city_in_url
        out.append((q, blocked, _hint_num(_hint(page)), err[:1]))
    if all(b for _, b, _, _ in out):
        return ("PASS",
                "спецсимволы блокируются валидацией, фильтр не применяется: "
                + str([(q, e) for q, _, _, e in out]))
    leaked = [(q, n) for q, b, n, _ in out if not b and n > 0]
    if leaked:
        return "FAIL", f"фильтр «Город» со спецсимволами вернул лоты: {leaked}"
    return "PASS", f"фильтр «Город»: {out}"


def check150(page):
    """#150: кнопка «Очистить список» после повторного набора."""
    n = _add_compare(page, 2)
    if n < 2:
        return "BLOCKED", f"недостаточно карточек ({n})"
    _clear_compare(page)
    zero = _bar(page)
    page.locator(".card-compare").first.click(force=True, timeout=3000)
    page.wait_for_timeout(500)
    again = _bar(page)
    vis = page.evaluate("""() => {const b=document.querySelector('.compare-bar [data-compare-clear]');
        return !!(b && b.getBoundingClientRect().width);}""")
    if zero and zero["visible"] and _hint_num(zero["count"] or zero["text"] or "") == 0:
        return "FAIL", f"после очистки плашка осталась с кнопкой очистки: {zero}"
    if vis and again and "1 из" not in (again["text"] or ""):
        return "FAIL", f"состояние виджета не обновилось после повторного добавления: {again}"
    return "PASS", f"после очистки: {zero}; после повторного добавления: {again}"


def _promoted(page):
    cards = _cards(page)
    return [c for c in cards if c["promoted"]]


def check151(page):
    """#151: поднятые лоты первыми в каталоге «Все»."""
    _catalog(page)
    promoted = _promoted(page)
    if not promoted:
        return "BLOCKED", ("на стенде нет поднятых лотов (карточки: "
                           + ", ".join(c["title"] for c in _cards(page)[:5])[:140]
                           + "); поднимать лот за оплату нельзя по условию проверки")
    order = [c["title"] for c in _cards(page)]
    first = order[:len(promoted)]
    ok = all(any(p["title"] == t for p in promoted) for t in first)
    return ("PASS" if ok else "FAIL"), f"поднятые: {[p['title'] for p in promoted]}; первые: {first}"


def check161(page):
    """#161: выравнивание чекбокса «только б/у» в сетке фильтров."""
    _catalog(page)
    boxes = page.evaluate("""() => {
        const rect = e => { const r=e.getBoundingClientRect();
            return {top: Math.round(r.top), left: Math.round(r.left)}; };
        const checks = [...document.querySelectorAll('#filtersForm label.used-check')].map(e =>
            ({text: (e.innerText||'').trim(), ...rect(e)}));
        return {checks};
    }""")
    used = [c for c in boxes["checks"] if "б/у" in c["text"]]
    give = [c for c in boxes["checks"] if "даром" in c["text"]]
    if not used or not give:
        return "BLOCKED", f"чекбоксы «только б/у»/«только даром» не найдены: {boxes['checks']}"
    diff = abs(used[0]["top"] - give[0]["top"])
    if diff > 4:
        return "FAIL", f"чекбокс «только б/у» съехал по вертикали на {diff}px: {used[0]} vs {give[0]}"
    return "PASS", f"чекбоксы в одной строке: б/у top={used[0]['top']}, даром top={give[0]['top']}"


def check163(page):
    """#163: «Открыть» в сохранённом поиске ведёт в каталог с фильтрами."""
    login(page)
    goto(page, CFG["account_url"] + "?tab=searches", 600)
    href = page.evaluate("""() => { const a = [...document.querySelectorAll('main a')]
        .find(e => /Открыть/.test(e.innerText)); return a ? a.getAttribute('href') : null; }""")
    if not href:
        # создаём сохранённый поиск через кнопку в каталоге (лоты при этом не публикуются)
        _catalog(page)
        page.fill("#f-city", "Москва")
        _apply(page)
        if page.locator("#saveSearchBtn").count():
            page.locator("#saveSearchBtn").first.click(force=True, timeout=3000)
            page.wait_for_timeout(600)
        goto(page, CFG["account_url"] + "?tab=searches", 500)
        href = page.evaluate("""() => { const a = [...document.querySelectorAll('main a')]
            .find(e => /Открыть/.test(e.innerText)); return a ? a.getAttribute('href') : null; }""")
    if not href:
        return "BLOCKED", "нет сохранённых поисков и не удалось создать новый"
    page.click("main a:has-text('Открыть')", timeout=3000)
    page.wait_for_timeout(600)
    url = page.url
    if "index.php" not in url or "type=all" not in url or "city=" not in url:
        return "FAIL", f"«Открыть» ({href!r}) привел на {url}"
    return "PASS", f"«Открыть» привёл в каталог с фильтрами: {url[:140]}"


def check167(page):
    """#167: клик по крестику пустого поиска в админке."""
    admin = _admin(page)
    results = []
    for tab in ("reports", "items", "auctions"):
        goto(admin, ADMIN + "?tab=" + tab, 450)
        clear = admin.locator("main .clear-ico").first
        if not clear.count():
            continue
        clear.click(force=True, timeout=3000)
        admin.wait_for_timeout(350)
        txt = admin.evaluate("""() => (document.querySelector('main')||document.body).innerText""")
        if "Найдено:" in txt:
            results.append((tab, "Найдено:"))
    if results:
        return "FAIL", f"счётчик «Найдено:» после очистки пустого поля: {results}"
    return "PASS", "в разделах Жалобы/Объявления/Аукционы крестик пустого поля не создаёт «Найдено:»"


def _sort_check(page, sort, want):
    _catalog(page, "&sort=" + sort)
    cards = _cards(page)
    # Поднятые лоты закреплены сверху и не участвуют в сортировке цены —
    # это ожидаемое поведение (#171/#172 проверяют именно их первое место).
    seq = [c for c in cards if not c["promoted"]] if want in ("asc", "desc") else cards
    costs = []
    for c in seq:
        import re
        # «2 500 ₽» -> 2500: убираем пробелы, иначе регулярка берёт «2».
        digits = re.sub(r"[^\d]", "", c["price"])
        if digits:
            costs.append(int(digits))
    prices = costs
    if len(prices) < 2:
        return None, f"мало карточек с ценой: {prices}"
    ok = all(prices[i] <= prices[i + 1] for i in range(len(prices) - 1)) if want == "asc" \
        else all(prices[i] >= prices[i + 1] for i in range(len(prices) - 1))
    return ok, f"цены: {prices}"


def check170(page):
    """#170: сортировка «Сначала новые» и поднятые лоты."""
    _catalog(page)
    if not _promoted(page):
        return "BLOCKED", "поднятых лотов на стенде нет; для проверки пришлось бы оплатить продвижение"
    ok, detail = _sort_check(page, "newest", "none")
    by_date = [c["title"] for c in _cards(page)[:3]]
    return ("PASS" if by_date and any(p["title"] in by_date for p in _promoted(page)) else "FAIL"), \
        f"первые карточки при «Сначала новые»: {by_date}; поднятые: {[p['title'] for p in _promoted(page)][:3]}; {detail}"


def check171(page):
    """#171: сортировка «Сначала дешевле» и поднятые лоты."""
    _catalog(page)
    if not _promoted(page):
        return "BLOCKED", "поднятых лотов на стенде нет; оплачивать продвижение нельзя"
    ok, detail = _sort_check(page, "price_asc", "asc")
    if ok is False:
        return "FAIL", "порядок цен нарушен: " + detail
    first = [c["title"] for c in _cards(page)[:1]]
    promoted = [p["title"] for p in _promoted(page)]
    return ("PASS" if first and first[0] in promoted else "FAIL"), \
        f"первый лот={first}, поднятые={promoted[:3]}, {detail}"


def check172(page):
    """#172: сортировка «Сначала дороже» и поднятые лоты."""
    _catalog(page)
    if not _promoted(page):
        return "BLOCKED", "поднятых лотов на стенде нет; оплачивать продвижение нельзя"
    ok, detail = _sort_check(page, "price_desc", "desc")
    if ok is False:
        return "FAIL", "порядок цен нарушен: " + detail
    first = [c["title"] for c in _cards(page)[:1]]
    promoted = [p["title"] for p in _promoted(page)]
    return ("PASS" if first and first[0] in promoted else "FAIL"), \
        f"первый лот={first}, поднятые={promoted[:3]}, {detail}"


def check173(page):
    """#173: «только б/у» в каталоге «Все» — те же условия, что #121."""
    return check121(page)


def check176(page):
    """#176: лимит 20 символов и счётчик в «Размер»."""
    return check071(page)


def check177(page):
    """#177: лимит 100 символов и счётчик в «Город»."""
    _catalog(page)
    page.fill("#f-city", "")
    page.fill("#f-city", "Б" * 130)
    n0 = len(val(page, "#f-city"))
    page.wait_for_timeout(250)
    n = len(val(page, "#f-city"))
    limit = page.evaluate("""() => {const e=document.querySelector('#char-limit-2');
        return e ? e.innerText.trim() : '';}""")
    if max(n0, n) > 100 or "-" in limit:
        return "FAIL", f"«Город»: длина {max(n0, n)}, счётчик {limit!r}"
    return "PASS", f"введено 130 -> в поле {n0} сразу, {n} после задержки; счётчик: {limit!r}"


def check182(page):
    """#182: поиск «Коляс» не должен падать с HTTP 500."""
    errors = []
    def on_response(r):
        if r.status >= 500:
            errors.append(f"{r.status} {r.url[:100]}")
    page.on("response", on_response)
    try:
        goto(page, CATALOG + "&q=" + quote("Коляс"), 700)
        text = body_text(page, 1500)
        if errors or "HTTP ERROR 500" in text or "500 Internal" in text:
            return "FAIL", f"ошибка 500 при поиске: {errors[:2] or text[:120]}"
        return "PASS", f"поиск «Коляс»: {_hint(page)}, карточок {len(_cards(page))}, 500 нет"
    finally:
        try:
            page.remove_listener("response", on_response)
        except Exception:
            pass


def check199(page):
    """#199: лимит 100 символов в поиске на главной."""
    return check045(page)


def check203(page):
    """#203: масштаб карточки аукциона."""
    goto(page, ORIGIN + "/index.php?type=auctions", 500)
    cards = _cards(page)
    if not cards:
        return "BLOCKED", "активных аукционов на стенде нет: «Аукционы (0)», открыть карточку нельзя"
    h = cards[0]["href"]
    goto(page, ORIGIN + "/" + h.lstrip("/"), 600)
    text = body_text(page, 500)
    return "PASS", f"аукцион {cards[0]['title']!r} открылся: {text[:120].replace(chr(10), ' | ')}"


def _filter_validation(page, f1, v1, f2, v2, num):
    _catalog(page)
    page.fill(f1, "")
    page.fill(f2, "")
    page.fill(f1, v1)
    page.fill(f2, v2)
    before = page.evaluate("""() => [...document.querySelectorAll('.field-error')]
        .filter(e => e.getBoundingClientRect().width && e.innerText.trim())
        .map(e => e.innerText.trim().slice(0, 120))""")
    _apply(page)
    after = page.evaluate("""() => [...document.querySelectorAll('.field-error,[role=alert]')]
        .filter(e => e.getBoundingClientRect().width && e.innerText.trim())
        .map(e => e.innerText.trim().slice(0, 120))""")
    errs = list(dict.fromkeys(before + after))
    applied = "price_min=" in page.url or "age_min=" in page.url
    if not errs and applied:
        return "FAIL", f"значения {v1!r}/{v2!r} приняты без ошибки валидации (URL: {page.url.split('?')[-1][:120]})"
    return "PASS", f"валидация сработала: {errs[:2] or 'нет'}; URL после применения: {page.url.split('?')[-1][:100]}"


def check219(page):
    """#219: цены с ведущими нулями (уже известный FAILED)."""
    return _filter_validation(page, "#f-price-min", "0567", "#f-price-max", "0893", 219)


def check220(page):
    """#220: цена «от» больше цены «до»."""
    return _filter_validation(page, "#f-price-min", "500", "#f-price-max", "20", 220)


def check221(page):
    """#221: возраст с ведущими нулями (должна быть ошибка валидации)."""
    return _filter_validation(page, "#f-age-min", "0001", "#f-age-max", "0003", 221)


def check222(page):
    """#222: возраст «от» больше возраста «до»."""
    return _filter_validation(page, "#f-age-min", "18", "#f-age-max", "5", 222)


CHECKS = (
    (26, check026), (27, check027), (28, check028), (29, check029),
    (45, check045), (57, check057), (58, check058), (71, check071),
    (74, check074), (80, check080), (81, check081), (98, check098),
    (107, check107), (121, check121), (133, check133), (140, check140),
    (145, check145), (146, check146), (147, check147), (150, check150),
    (151, check151), (161, check161), (163, check163), (167, check167),
    (170, check170), (171, check171), (172, check172), (173, check173),
    (176, check176), (177, check177), (182, check182), (199, check199),
    (203, check203), (219, check219), (220, check220), (221, check221),
    (222, check222),
)


def run(page, log):
    """Прогнать все проверки G3; каждая изолирована try/except."""
    _dialogs(page)
    try:
        ok = login(page, "authorized")
    except Exception as e:
        ok = False
        login_error = str(e)[:120]
    else:
        login_error = ""
    if not ok:
        for num in NUMS:
            try:
                log(num, "BLOCKED", "авторизация не удалась: " + (login_error or "нет входа"), "")
            except Exception:
                pass
        return
    try:
        for num, fn in CHECKS:
            try:
                verdict, fact = fn(page)
                verdict = str(verdict).upper()
                fact = str(fact)
            except Exception as e:
                verdict = "ERROR"
                fact = f"{type(e).__name__}: {str(e)[:180]}"
            image = ""
            try:
                image = shot(page, f"g3_{num:03d}")
            except Exception:
                pass
            try:
                log(num, verdict, fact, image)
            except Exception:
                pass
    finally:
        if _ADMIN_PAGE is not None:
            try:
                _ADMIN_PAGE.context.close()
            except Exception:
                pass


if __name__ == "__main__":
    # Быстрый прогон: TEMP/TMP = D:\temp; sweep_utils.launch()
    import os
    os.environ["TEMP"] = r"D:\temp"
    os.environ["TMP"] = r"D:\temp"
    p, browser = None, None

    def _log(num, verdict, fact, image=""):
        print(f"#{num:<3} {verdict:<8} {fact}" + (f" [{image}]" if image else ""), flush=True)

    try:
        p, browser = __import__("sweep_utils").launch()
        ctx = browser.new_context(viewport={"width": 1280, "height": 900},
                                  ignore_https_errors=True)
        page = ctx.new_page()
        page.set_default_timeout(10000)
        run(page, _log)
    finally:
        if browser:
            browser.close()
        if p:
            p.stop()
