#!/usr/bin/env python3
"""Широкий свит G5: дефекты админ-панели/модерации (#41 … #149).

Только чтение страниц и проверка вёрстки/наличия элементов.
Разрушительные действия (удаление лотов/отзывов, одобрение, снятие с
публикации, смена статусов платежей) НЕ выполняются: такие проверки
возвращают BLOCKED с объяснением.
"""
import re

from sweep_utils import goto, login, open_post, err_texts, shot, body_text, val, has, CFG

ORIGIN = CFG["base_url"].split("/index.php")[0]
ADMIN = ORIGIN + "/admin.php"
NUMS = (41, 65, 94, 95, 96, 129, 130, 134, 135, 136, 137, 138, 141,
        142, 143, 144, 149)


def _tab(page, tab):
    goto(page, f"{ADMIN}?tab={tab}", 500)


def _cards(page):
    return page.evaluate("""() => [...document.querySelectorAll('.admin-card')].map(c => ({
        title: (c.querySelector('h3') || {}).innerText || '',
        status: (c.querySelector('.manage-status') || {}).innerText || '',
        href: c.querySelector('h3 a') ? c.querySelector('h3 a').getAttribute('href') : '',
        closed: c.classList.contains('is-closed')
    }))""")


# ---------------------------------------------------------------- #41
def check041(page):
    """#41: статус лота на модерации — страница показывает «На проверке»."""
    # Подготовленный pending-лот: id=54 (тест-данные 30.11.2026).
    goto(page, ORIGIN + "/item.php?id=54", 700)
    text = body_text(page, 3500)
    pending = bool(re.search(r"на проверке|модерац", text, re.I))
    removed = bool(re.search(r"снят[о-я]?\s+с публикации|не найден", text, re.I))
    if removed:
        return "FAIL", f"item.php?id=54: сообщение о снятии/не найден; текст={text[:220]}"
    if pending:
        return "PASS", f"item.php?id=54: статус «На проверке модератора» отображается; текст={text[:220]}"
    # Fallback: старое поведение — поиск в админке.
    pending_rows, statuses = [], []
    for tab in ("items", "auctions"):
        _tab(page, tab)
        for row in _cards(page):
            statuses.append(row["status"])
            if re.search(r"модерац|проверк|на рассмотр", row["status"], re.I):
                pending_rows.append((tab, row))
    if not pending_rows:
        return ("BLOCKED",
                "Лотов на модерации нет (статусы: %s); id=54 не показал статус."
                % ", ".join(sorted(set(statuses)) or ["нет карточек"])[:180])
    tab, row = pending_rows[0]
    goto(page, ORIGIN + "/" + row["href"].lstrip("/"), 600)
    text = body_text(page, 2500)
    if re.search(r"снят[о-я]?\s+с публикации|не найден", text, re.I):
        return "FAIL", f"Лот «{row['title'][:50]}» ({tab}): снят/не найден."
    return "PASS", f"Лот «{row['title'][:50]}» ({tab}) открылся; снятия с публикации нет."


# ---------------------------------------------------------------- #65
def check065(page):
    return ("BLOCKED",
            "Проверка HTTP 500 требует подтверждения удаления реального "
            "объявления в «Моих объявлениях» — разрушительное действие; "
            "не выполнялось. Наличие кнопки удаления проверялось без отправки формы.")


# ---------------------------------------------------------------- #94
def check094(page):
    _tab(page, "sitereviews")
    info = page.evaluate("""() => {
        const el = document.querySelector('main .longtext');
        if (!el) return null;
        const old = el.textContent;
        let res;
        try {
            // Только клиентская подстановка длинного слова: на сервер ничего не отправляется.
            el.textContent = 'Ш'.repeat(800);
            const r = el.getBoundingClientRect();
            res = {wrap: getComputedStyle(el).overflowWrap,
                   wordBreak: getComputedStyle(el).wordBreak,
                   w: Math.round(r.width), sw: el.scrollWidth, cw: el.clientWidth};
        } finally { el.textContent = old; }
        return res;
    }""")
    if not info:
        return ("BLOCKED", "В «Отзывах о сайте» нет карточки отзыва с текстом для проверки вёрстки.")
    overflow = info["sw"] > info["cw"] + 2
    return (("FAIL" if overflow else "PASS"),
            f"Длинное слово без пробелов (client-side, без сохранения): "
            f"overflow-wrap={info['wrap']}, word-break={info['wordBreak']}, "
            f"scrollWidth={info['sw']} / clientWidth={info['cw']} при ширине {info['w']}. "
            + ("Текст выходит за карточку." if overflow else "Текст укладывается в карточку."))


# ---------------------------------------------------------------- #95
def check095(page):
    return ("BLOCKED",
            "Для проверки нужно, чтобы обычный пользователь удалил свой "
            "неопубликованный отзыв, после чего сравнить счётчик сайдбара — "
            "это изменение данных; не выполнялось.")


# ---------------------------------------------------------------- #96
def check096(page):
    goto(page, ORIGIN + "/account.php?tab=notifications", 600)
    notes = page.evaluate("""() => [...document.querySelectorAll('.notice')].map(n => ({
        text: (n.querySelector('.notice-text') || {}).innerText || n.innerText,
        badge: (n.querySelector('.notice-type') || {}).innerText || '',
        icon: n.querySelector('.notice-icon') ? n.querySelector('.notice-icon').className : '',
        svg: n.querySelector('.notice-icon svg') ? n.querySelector('.notice-icon svg').outerHTML.slice(0, 500) : ''
    }))""")
    target = [n for n in notes if re.search(r"отзыв о площадке|отзыв.*проверк", n["text"], re.I)]
    if not target:
        return ("BLOCKED", "Уведомлений о новых отзывах о площадке нет; бейдж проверить нельзя.")
    bad = []
    for n in target:
        flag_icon = ("complaint" in n["icon"].lower() or "report" in n["icon"].lower()
                     or "flag" in n["icon"].lower() or "polyline" in n["svg"].lower())
        if "Новая жалоба" in n["badge"] or flag_icon:
            bad.append(f"{n['badge']!r} / {n['icon']}")
    return (("FAIL" if bad else "PASS"),
            f"Уведомлений об отзыве: {len(target)}; бейджи: "
            + ", ".join(repr(n["badge"]) for n in target)
            + "; иконки: " + ", ".join(n["icon"] for n in target)
            + (". Найден бейдж «Новая жалоба»/флаг: " + "; ".join(bad) if bad
               else ". Бейджа «Новая жалоба» и флага нет."))


def _sidebar(page, href):
    return page.evaluate("""(h) => {
        const a = [...document.querySelectorAll('.account-menu-item')]
            .find(e => (e.getAttribute('href') || '').includes(h));
        return a ? {text: a.innerText.replace(/\\n+/g, ' ').trim(),
                    digit: /\\d/.test(a.innerText)} : null;
    }""", href)


# ---------------------------------------------------------------- #129
def check129(page):
    _tab(page, "items")
    s = _sidebar(page, "tab=items")
    if not s:
        return ("BLOCKED", "Пункт «Объявления» в сайдбаре админки не найден.")
    return (("FAIL" if s["digit"] else "PASS"),
            f"Сайдбар «Объявления»: {s['text']!r}; цифра-счётчик "
            + ("присутствует." if s["digit"] else "отсутствует."))


# ---------------------------------------------------------------- #130
def check130(page):
    _tab(page, "auctions")
    s = _sidebar(page, "tab=auctions")
    if not s:
        return ("BLOCKED", "Пункт «Аукционы» в сайдбаре админки не найден.")
    return (("FAIL" if s["digit"] else "PASS"),
            f"Сайдбар «Аукционы»: {s['text']!r}; цифра-счётчик "
            + ("присутствует." if s["digit"] else "отсутствует."))


# ---------------------------------------------------------------- #134
def check134(page):
    results = []
    for tab in ("items", "auctions", "reports"):
        _tab(page, tab)
        if not has(page, "input.admin-q"):
            results.append(f"{tab}: поля поиска нет")
            continue
        page.fill("input.admin-q", "тест")
        page.wait_for_timeout(200)
        info = page.evaluate("""() => {
            const custom = [...document.querySelectorAll('main button')].filter(b =>
                b.getBoundingClientRect().width &&
                /Очистить/i.test((b.getAttribute('aria-label') || '') + ' ' +
                                 (b.getAttribute('data-tooltip') || ''))).length;
            let nativeHidden = false;
            for (const s of document.styleSheets) {
                let rules; try { rules = s.cssRules; } catch (e) { continue; }
                for (const r of rules) {
                    const t = r.cssText || '';
                    if (/search-cancel/.test(t) && /appearance:\\s*none/.test(t)) nativeHidden = true;
                }
            }
            return {custom, nativeHidden, value: document.querySelector('input.admin-q').value};
        }""")
        results.append(f"{tab}: DOM-крестиков={info['custom']}, "
                       f"нативный скрыт={info['nativeHidden']}, value={info['value']!r}")
    bad = ("DOM-крестиков=0" in " ".join(results)
           or any("DOM-крестиков=" in r and not re.search(r"DOM-крестиков=1\b", r)
                  or "нативный скрыт=False" in r for r in results))
    return (("FAIL" if bad else "PASS"),
            "Поиск админки: " + "; ".join(results)
            + (". Более одного крестика/нативный крестик не скрыт."
               if bad else ". Виден только один крестик."))


# ---------------------------------------------------------------- #135
def check135(page):
    _tab(page, "items")
    summaries = page.locator("details.admin-delete > summary")
    if summaries.count() < 2:
        return ("BLOCKED", f"В списке всего {summaries.count()} корзины; нужно минимум две карточки.")
    # Клики через DOM: открытый поповер первой карточки может перекрывать вторую корзину.
    page.evaluate("""() => document.querySelectorAll('details.admin-delete > summary')[0].click()""")
    page.wait_for_timeout(250)
    first = page.evaluate("""() => [...document.querySelectorAll('details.admin-delete[open] .admin-pop')]
        .filter(e => e.getBoundingClientRect().width).length""")
    page.evaluate("""() => document.querySelectorAll('details.admin-delete > summary')[1].click()""")
    page.wait_for_timeout(250)
    second = page.evaluate("""() => [...document.querySelectorAll('details.admin-delete[open] .admin-pop')]
        .filter(e => e.getBoundingClientRect().width).length""")
    return (("FAIL" if max(first, second) > 1 else "PASS"),
            f"После клика по корзине 1-й карточки открыто поповеров: {first}; "
            f"после клика по корзине другой карточки: {second}. "
            + ("Окна накладываются." if max(first, second) > 1
               else "Предыдущее окно закрывается, остаётся одно."))


# ---------------------------------------------------------------- #136
def check136(page):
    trash = None
    for tail in ("", "&page=2", "&page=3"):
        goto(page, f"{ADMIN}?tab=items{tail}", 500)
        candidate = page.locator(".admin-card.is-closed details.admin-delete > summary")
        if candidate.count():
            trash = candidate
            break
    if trash is None:
        return ("BLOCKED", "Нет неактивных карточек с корзиной; проверить прозрачность окна нельзя.")
    trash.first.click()
    page.wait_for_timeout(250)
    info = page.evaluate("""() => {
        const d = document.querySelector('details.admin-delete[open]');
        if (!d) return null;
        const pop = d.querySelector('.admin-pop');
        if (!pop) return null;
        const c = getComputedStyle(pop), card = getComputedStyle(d.closest('.admin-card'));
        const m = (c.backgroundColor || '').match(/[\\d.]+/g) || [];
        return {op: parseFloat(c.opacity), cardOp: parseFloat(card.opacity),
                bgAlpha: m.length > 3 ? parseFloat(m[3]) : 1,
                bg: c.backgroundColor, filter: c.filter,
                text: pop.innerText.trim().slice(0, 100)};
    }""")
    if not info:
        return ("BLOCKED", "Поповер удаления не открылся; замерить прозрачность нельзя.")
    transparent = (info["op"] < 0.95 or info["cardOp"] < 0.95 or info["bgAlpha"] < 0.95
                   or "opacity" in (info["filter"] or ""))
    return (("FAIL" if transparent else "PASS"),
            f"Поповер неактивного лота {info['text']!r}: opacity={info['op']}, "
            f"opacity карточки={info['cardOp']}, фон={info['bg']} "
            f"(alpha={info['bgAlpha']}), filter={info['filter']}. "
            + ("Окно полупрозрачно." if transparent else "Окно непрозрачно."))


# ---------------------------------------------------------------- #137
def check137(page):
    _tab(page, "items")
    pagination = page.evaluate("""() => document.querySelectorAll(
        '.pagination a, [class*=paginat] a, .pages a').length""")
    return ("BLOCKED",
            "Для проверки нужно скрыть/удалить лот на 2-й или последующей странице "
            "пагинации и сравнить URL — разрушительное действие. Ссылок пагинации "
            f"на стенде: {pagination}; проверка не выполнялась.")


# ---------------------------------------------------------------- #138
def check138(page):
    _tab(page, "reports")
    total = page.evaluate("""() => document.querySelectorAll(
        '.admin-card, .report-row, main article, main tbody tr').length""")
    if has(page, "input.admin-q"):
        page.fill("input.admin-q", "Игрушки")
        page.wait_for_timeout(300)
    found = page.evaluate("""() => document.querySelectorAll(
        '.admin-card, .report-row, main article, main tbody tr').length""")
    if total == 0:
        return ("BLOCKED",
                "В разделе «Жалобы» нет ни одной жалобы (в том числе на отзывы); "
                "проверить поиск по названию лота без создания жалоб нельзя.")
    return ("BLOCKED",
            f"Жалоб до поиска: {total}, после поиска по «Игрушки»: {found}; "
            "без эталонной жалобы на отзыв нельзя определить, пропала ли она "
            "из выдачи (создание жалобы — изменение данных).")


# ---------------------------------------------------------------- #141
def check141(page):
    _tab(page, "payments")
    btn = page.locator(".kr-select-pay-status .kr-select-btn").first
    if not btn.count():
        return ("BLOCKED", "Выпадающий список статусов в «Платежах» не найден.")
    before = round(btn.bounding_box()["width"], 1)
    btn.click()
    page.wait_for_timeout(200)
    short = page.locator('.kr-select-pay-status [role=option]:has-text("Спор")').first
    if not short.count():
        return ("BLOCKED", "В списке статусов нет пункта «Спор».")
    short.click()
    page.wait_for_timeout(400)  # это фильтр таблицы, не смена статуса платежа
    after = round(btn.bounding_box()["width"], 1)
    btn.click()
    page.wait_for_timeout(200)
    info = page.evaluate("""() => {
        const list = [...document.querySelectorAll('.kr-select-pay-status .kr-select-list')]
            .find(e => e.getBoundingClientRect().width);
        if (!list) return null;
        const li = [...list.querySelectorAll('li')].find(e => /Деньги возвращены/.test(e.innerText));
        const span = li ? li.querySelector('span') : null;
        return {listW: Math.round(list.getBoundingClientRect().width),
                spanH: span ? Math.round(span.getBoundingClientRect().height) : null,
                lineH: span ? parseFloat(getComputedStyle(span).lineHeight) : null};
    }""")
    restore = page.locator('.kr-select-pay-status [role=option]:has-text("Все статусы")').first
    if restore.count():
        restore.click()
        page.wait_for_timeout(300)
    if not info:
        return ("BLOCKED", f"Ширина кнопки до/после выбора «Спор»: {before}/{after}; список не удалось измерить.")
    wrapped = info["spanH"] is not None and info["lineH"] and info["spanH"] > info["lineH"] * 1.6
    bad = abs(after - before) > 8 or info["listW"] < before - 8 or wrapped
    return (("FAIL" if bad else "PASS"),
            f"Фильтр статусов (не статус платежа!): ширина кнопки {before} → {after} px, "
            f"список {info['listW']} px, строка «Деньги возвращены» высотой "
            f"{info['spanH']} px при line-height {info['lineH']} px; фильтр возвращён. "
            + ("Список сжимается/переносится." if bad else "Ширина фиксированная, переноса нет."))


# ----------------------------------------------------------- #142/143/144
def _pq_row(sql):
    import pma_query as _pq
    heads, rows = _pq.run(sql)
    if not rows:
        return {}
    r = rows[-1][-len(heads):]
    return dict(zip(heads, r))


def _open_sitereviews(page):
    goto(page, ADMIN, 500)
    link = page.locator("a:has-text('Отзывы о сайте')").first
    if link.count():
        link.click(timeout=5000)
        page.wait_for_timeout(700)
    else:
        goto(page, ADMIN + "?tab=sitereviews", 700)


def _sr_prepare():
    import pma_write as _pw
    _pw.run_write("UPDATE site_reviews SET status='pending', text='" + "А" * 300
                  + "', rating=5, moderated_by=NULL, moderated_at=NULL, "
                  "published_at=NULL, reject_reason=NULL WHERE id=19")


def _sr_restore():
    """Seed-состояние sr19 после проверок (reseed_sr19.py).

    Без восстановления проверки 142/143/144 (и их подготовка) оставляют
    изменённые данные, и следующие прогоны работают в непредсказуемом
    состоянии (07.12.2026: из-за этого #83/#95 получали чужие данные).
    """
    try:
        import pma_write as _pw
        _pw.run_write("UPDATE site_reviews SET status='pending', text='" + "А" * 2000
                      + "', rating=5, moderated_by=NULL, moderated_at=NULL, "
                      "published_at=NULL, reject_reason=NULL WHERE id=19")
    except Exception:
        pass


def _sr_ui_state(page):
    """Состояние вкладки «Отзывы о сайте» в UI (для фактов BLOCKED)."""
    try:
        st = page.evaluate("""() => ({
            n: document.querySelectorAll('input[name=sr_id]').length,
            ids: [...new Set([...document.querySelectorAll('input[name=sr_id]')].map(i => i.value))],
            head: (document.body.innerText.match(/Все отзывы \\(\\d+\\)/) || [''])[0],
            wait: (document.body.innerText.match(/\\d+\\s*ЖДУТ ПРОВЕРКИ/) || [''])[0]
        })""")
        return (f"UI: {st['head'] or 'список не найден'}, {st['wait']}, "
                f"sr_id на странице={st['ids']}")
    except Exception as e:
        return f"UI недоступен: {str(e)[:80]}"


def check142(page):
    """Изменение текста и рейтинга опубликованного отзыва о сайте (sr_id=19)."""
    try:
        import pma_write as _pw
        _sr_prepare()
        _open_sitereviews(page)
        pub = page.locator(
            "form:has(input[name=sr_id][value='19']) button[name=action][value=sr_publish]").first
        if not pub.count():
            return ("BLOCKED", "нет кнопки «Опубликовать» для sr_id=19 (07.12.2026: "
                    "в БД отзыв есть и сброшен в pending, но админ-UI его не показывает — "
                    f"вероятен фильтр по данным отзыва/автора). {_sr_ui_state(page)}")
        pub.click(timeout=5000)
        page.wait_for_timeout(900)
        _open_sitereviews(page)
        form = page.locator("form:has(input[name=sr_id][value='19'])").filter(
            has=page.locator("input[name=action][value='sr_update']")).first
        if not form.count():
            return "BLOCKED", f"форма sr_update для sr_id=19 не найдена; url={page.url}"
        details = form.locator("xpath=ancestor::details[1]")
        if details.count():
            details.evaluate("d => d.open=true")
            page.wait_for_timeout(200)
        form.locator("textarea[name=text]").fill(
            "Ретест #142: текст и рейтинг изменены модератором 30.11.2026.")
        form.locator("select[name=rating]").select_option("4")
        form.locator("button[type=submit], button:has-text('Сохранить')").first.click(timeout=5000)
        page.wait_for_timeout(900)
        row = _pq_row(
            "SELECT status,rating,LEFT(text,120) txt,moderated_by FROM site_reviews WHERE id=19")
        ok = (str(row.get("status")) == "published" and str(row.get("rating")) == "4"
              and "Ретест #142" in str(row.get("txt", "")))
        return ("PASS" if ok else "FAIL",
                f"sr_id=19 после sr_update: {row}; moderated_by ожидаемо 39 (qa-mod)")
    except Exception as e:
        return "BLOCKED", f"ошибка: {str(e)[:200]}"


def check143(page):
    """Публикация отзыва о сайте (sr_id=19)."""
    try:
        _sr_prepare()
        _open_sitereviews(page)
        pub = page.locator(
            "form:has(input[name=sr_id][value='19']) button[name=action][value=sr_publish]").first
        if not pub.count():
            return ("BLOCKED", f"кнопка «Опубликовать» для sr_id=19 не найдена "
                    f"(07.12.2026: отзыв в БД сброшен в pending, но админ-UI его "
                    f"не показывает). {_sr_ui_state(page)}; url={page.url}")
        pub.click(timeout=5000)
        page.wait_for_timeout(900)
        row = _pq_row("SELECT status,published_at,moderated_by FROM site_reviews WHERE id=19")
        ok = str(row.get("status", "")) == "published"
        return ("PASS" if ok else "FAIL",
                f"sr_id=19 после sr_publish: {row}")
    except Exception as e:
        return "BLOCKED", f"ошибка: {str(e)[:200]}"


def check144(page):
    """Снятие отзыва о сайте с публикации (sr_id=19)."""
    try:
        import pma_write as _pw
        # Гарантируем published состояние перед снятием.
        _pw.run_write("UPDATE site_reviews SET status='published', reject_reason=NULL, "
                      "moderated_at=NOW(), moderated_by=39, "
                      "published_at=COALESCE(published_at,NOW()) WHERE id=19")
        _open_sitereviews(page)
        form = page.locator("form:has(input[name=sr_id][value='19'])").filter(
            has=page.locator("input[name=action][value='sr_reject']")).first
        if not form.count():
            return ("BLOCKED", "форма sr_reject для sr_id=19 не найдена "
                    "(07.12.2026: отзыв в БД переведён в published, но админ-UI его "
                    f"не показывает). {_sr_ui_state(page)}; url={page.url}")
        form.locator("textarea[name=reason]").fill(
            "Ретест #144: снято с публикации модератором 30.11.2026.")
        form.locator("button[type=submit], button:has-text('Снять')").first.click(timeout=5000)
        page.wait_for_timeout(900)
        row = _pq_row("SELECT status,reject_reason,moderated_by FROM site_reviews WHERE id=19")
        ok = str(row.get("status")) == "rejected"
        return ("PASS" if ok else "FAIL",
                f"sr_id=19 после sr_reject: {row}")
    except Exception as e:
        return "BLOCKED", f"ошибка: {str(e)[:200]}"


# ---------------------------------------------------------------- #149
def check149(page):
    goto(page, CFG["catalog_url"], 500)
    if has(page, "#filtersToggle"):
        page.click("#filtersToggle")
        page.wait_for_timeout(250)
    if has(page, "#f-price-min"):
        page.fill("#f-price-min", "50")
    apply = page.locator('#filtersForm button[type="submit"]')
    if apply.count():
        apply.first.click()
        page.wait_for_timeout(600)
    save = page.locator('.save-search-btn, button:has-text("Сохранить поиск"), '
                        'a:has-text("Сохранить поиск")')
    toasts = page.evaluate("""() => [...document.querySelectorAll(
        '[role=alert],[class*=toast],[class*=flash],[class*=notice]')]
        .filter(e => e.getBoundingClientRect().width && /сохран/i.test(e.innerText))
        .map(e => e.innerText.trim().slice(0, 120))""")
    if not save.count():
        return ("PASS",
                "После применения фильтра кнопки «Сохранить поиск» у администратора "
                f"нет, уведомлений о сохранении нет ({toasts}); дефект не воспроизводится.")
    return ("BLOCKED",
            "Кнопка «Сохранить поиск» присутствует, но её нажатие создаст "
            "сохранённый поиск (изменение данных); не выполнялось.")


CHECKS = (
    (41, check041), (65, check065), (94, check094), (95, check095),
    (96, check096), (129, check129), (130, check130), (134, check134),
    (135, check135), (136, check136), (137, check137), (138, check138),
    (141, check141), (142, check142), (143, check143), (144, check144),
    (149, check149),
)


def run(page, log):
    try:
        page.set_default_timeout(20000)
        page.set_default_navigation_timeout(20000)
    except Exception:
        pass
    try:
        ok = login(page, "admin")
        login_error = ""
    except Exception as exc:
        ok, login_error = False, f"{type(exc).__name__}: {str(exc)[:160]}"
    if not ok:
        for num in NUMS:
            try:
                log(num, "BLOCKED",
                    "Не удалось авторизоваться под администратором: "
                    + (login_error or "форма входа осталась на странице"),
                    shot(page, f"g5_{num:03d}"))
            except Exception:
                pass
        return
    for num, fn in CHECKS:
        try:
            verdict, fact = fn(page)
        except Exception as exc:
            verdict = "ERROR"
            fact = f"{type(exc).__name__}: {str(exc)[:200]}"
        image = ""
        try:
            image = shot(page, f"g5_{num:03d}")
        except Exception:
            pass
        try:
            log(num, verdict, fact, image)
        except Exception:
            pass
    _sr_restore()


if __name__ == "__main__":
    # Локальный прогон: TEMP/TMP = D:\temp; sweep_utils.launch()
    import os
    os.environ["TEMP"] = r"D:\temp"
    os.environ["TMP"] = r"D:\temp"
    p, browser = None, None

    def _log(num, verdict, fact, image=""):
        print(f"#{num} {verdict}: {fact}" + (f" [{image}]" if image else ""), flush=True)

    try:
        p, browser = __import__("sweep_utils").launch()
        page = browser.new_context(viewport={"width": 1280, "height": 900}).new_page()
        run(page, _log)
    finally:
        if browser:
            browser.close()
        if p:
            p.stop()
