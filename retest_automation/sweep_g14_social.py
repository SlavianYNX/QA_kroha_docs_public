#!/usr/bin/env python3
"""Покрытие дефектов соцсетей/адаптива: #82, #87, #93, #132, #162, #164,
#191, #194.

Вызов: run(page, log), где log(num, verdict, fact, shot="").
"""
import os
import re
import time

from sweep_utils import (CFG, body_text, goto, has, is_logged_in, launch,  # noqa: F401
                         login, shot)
import pma_query  # noqa: E402
import pma_write  # noqa: E402

_CURRENT = {"who": None}
_SHOT = "g14"
ORIGIN = CFG["base_url"].rsplit("/", 1)[0]


# ---------------------------------------------------------------- helpers --
def _db(sql, retries=3):
    import time
    for i in range(retries):
        try:
            _heads, data = pma_query.run(sql)
            return data
        except Exception as e:  # noqa: BLE001
            print(f"[db] {type(e).__name__}: {e}")
            time.sleep(2 * (i + 1))
    return []


def _write(sql, retries=2):
    import time as _t
    for i in range(retries):
        try:
            return pma_write.run_write(sql)
        except Exception as e:  # noqa: BLE001
            print(f"[write] {type(e).__name__}: {e}")
            _t.sleep(2 * (i + 1))
    return None


def _logout(page):
    # рабочий механизм со sweep_g1_auth: сброс куки сессии (ссылки «Выход»
    # в DOM нет — пункт рендерится только в открытом меню/по-другому)
    try:
        page.context.clear_cookies()
    except Exception:  # noqa: BLE001
        pass
    try:
        goto(page, CFG["base_url"], 500)
    except Exception:  # noqa: BLE001
        pass
    _CURRENT["who"] = None


def _as(page, who):
    if _CURRENT["who"] == who and is_logged_in(page):
        return True
    # login() ложно возвращает True при уже активной сессии —
    # выходим до чистого состояния (до 3 попыток)
    for _ in range(3):
        if not is_logged_in(page):
            break
        _logout(page)
    ok = bool(login(page, who)) and is_logged_in(page)
    _CURRENT["who"] = who if ok else None
    return ok


def _digits(rows):
    out = []
    for r in rows:
        for x in r:
            if isinstance(x, str) and x.isdigit():
                out.append(x)
                break
            if isinstance(x, int):
                out.append(str(x))
                break
    return out


def _tab(page, key, wait=900):
    """Перейти на вкладку кабинета по подстроке tab=<key> (runtime-поиск)."""
    goto(page, CFG["account_url"], 700)
    href = page.evaluate("""(key) => {
        const a = [...document.querySelectorAll('a[href*="tab="]')]
            .find(x => (x.getAttribute('href')||'').includes('tab='+key));
        return a ? a.getAttribute('href') : ''; }""", key)
    if not href:
        return False
    goto(page, href if href.startswith("http") else CFG["account_url"].split("?")[0] + "?" + href.split("?")[-1],
         wait)
    return True


# ---------------------------------------------------------------- checks --
def check_82(page, log):
    """Кнопки 👍/👎, ответа и жалобы на отзыв о себе."""
    # кому из наших аккаунтов оставлены отзывы? (reviews.user_id = предмет)
    rows = _db("SELECT id, user_id, author_id, item_id FROM reviews LIMIT 20")
    print("[82] reviews rows:", rows)
    who = None
    for cand, uid in (("authorized", 6), ("seller", 7), ("masha", 21),
                      ("anna", 22)):
        hit = [x for x in _digits(_db(
            f"SELECT id FROM reviews WHERE user_id={uid} LIMIT 5"))]
        if hit:
            who = cand
            break
    if not who:
        log(82, "BLOCKED",
            f"нет отзыва о нашем аккаунте (reviews: {rows[:4]}) — предусловие "
            f"«оставлен минимум 1 отзыв» не выполнено")
        return
    if not _as(page, who):
        log(82, "BLOCKED", f"нет входа под {who}")
        return
    if not _tab(page, "reviews"):
        # попробовать «Отзывы» по тексту (JS-клик: ссылка в меню плохо кликается)
        goto(page, CFG["account_url"], 700)
        ok = page.evaluate("""() => {
            const a = [...document.querySelectorAll('a')]
                .find(e => /Отзывы/i.test((e.innerText||'').trim()) &&
                     e.offsetParent !== null);
            if (a) { a.click(); return true; }
            return false; }""")
        if not ok:
            log(82, "BLOCKED", "нет раздела «Отзывы» в кабинете")
            return
        page.wait_for_timeout(1200)
    # вкладка «Обо мне»: надёжнее открыть напрямую (клик по вкладке
    # перехватывается/не всегда срабатывает) — проба 26: ?sub=about
    goto(page, CFG["account_url"] + "?tab=reviews&sub=about", 1400)
    info = page.evaluate("""() => {
        // инструменты владельца отзыва: .review-owner-tools (проба 26)
        const tools = [...document.querySelectorAll('.review-owner-tools')];
        const all = [...document.querySelectorAll('a,button,summary')]
            .filter(e => e.offsetParent !== null &&
                /Нравится|Не нравится|Ответить|Пожаловаться/i.test(
                    (e.innerText||'').trim()));
        const cards = [...document.querySelectorAll(
            '[class*=review-card], article')].filter(
                e => (e.innerText||'').length > 40);
        return {
            url: location.href,
            tools: tools.map(t => (t.innerText||'').replace(/\\n+/g, ' | ')
                .slice(0, 150)),
            all: [...new Set(all.map(b => (b.innerText||'').trim()
                .slice(0, 30)))].slice(0, 12),
            cards: cards.slice(0, 3).map(c => ({
                text: (c.innerText||'').slice(0, 60).replace(/\\n/g,' '),
                btns: [...c.querySelectorAll('button,a')].map(b =>
                    (b.innerText||'').trim().slice(0,20) ||
                    (b.className||'').slice(0,25) ||
                    (b.getAttribute('aria-label')||''))
            }))
        }; }""")
    shot(page, _SHOT + "_82")
    card_btns = [b for c in info.get("cards", []) for b in c.get("btns", [])]
    joined = " ".join((info.get("tools") or []) + (info.get("all") or []) +
                      card_btns).lower()
    if not joined.strip():
        log(82, "BLOCKED",
            f"карточки/кнопки отзывов не найдены (URL={info.get('url')})")
        return
    has_like = bool(re.search(r"👍|👎|нравится|лайк|like", joined))
    has_reply = bool(re.search(r"ответ|reply", joined))
    has_complain = bool(re.search(r"жалоб|пожалов|report", joined))
    if has_like and has_reply and has_complain:
        log(82, "PASS",
            f"кнопки 👍/👎, ответа и жалобы есть на карточках «Обо мне»: "
            f"{(info.get('tools') or info.get('all'))[:1]} "
            f"(все: {info.get('all')})",
            shot(page, _SHOT + "_82"))
    else:
        log(82, "FAIL",
            f"на карточках отзывов нет полного набора: like={has_like}, "
            f"reply={has_reply}, complain={has_complain}; "
            f"tools={info.get('tools')}, cards={info.get('cards')[:2]}",
            shot(page, _SHOT + "_82"))


def check_87(page, log):
    """Подсказка «Пустое поле удалит ответ»: стиль vs другие подсказки."""
    rows = _db("SELECT id, user_id, author_id FROM reviews LIMIT 20")
    seller_cand = None
    for cand, uid in (("masha", 21), ("seller", 7), ("authorized", 6)):
        hit = _digits(_db(f"SELECT id FROM reviews WHERE user_id={uid} LIMIT 5"))
        if hit:
            seller_cand = cand
            break
    if not seller_cand:
        log(87, "BLOCKED",
            f"нет отзыва о продавце для ответа (reviews: {rows[:4]}) — предусловие "
            f"«у продавца есть хотя бы один отзыв» не выполнено")
        return
    if not _as(page, seller_cand):
        log(87, "BLOCKED", f"нет входа под {seller_cand}")
        return
    # вкладка «Обо мне» открывается через ?sub=about (пробы 26/скриншот);
    # кнопки карточки — summary/a («+ Ответить», «+ Пожаловаться на отзыв»)
    goto(page, CFG["account_url"] + "?tab=reviews&sub=about", 1400)
    ans = page.locator(
        ".review-owner-tools summary:has-text('Ответить'), "
        ".review-owner-tools a:has-text('Ответить'), "
        ".review-owner-tools button:has-text('Ответить'), "
        "summary:has-text('Ответить'), a:has-text('Ответить'), "
        "button:has-text('Ответить')").first
    if not ans.count():
        # фолбэк: ищем через JS (summary/span/div с делегированным кликом)
        found = page.evaluate("""() => {
            const el = [...document.querySelectorAll(
                '.review-owner-tools *')].find(e =>
                e.children.length <= 2 &&
                /^\\s*\\+?\\s*Ответить\\s*$/i.test(e.innerText||''));
            if (!el) return false;
            el.click();
            return true; }""")
        if not found:
            log(87, "BLOCKED", "нет кнопки «Ответить» на отзыв",
                shot(page, _SHOT + "_87_nobtn"))
            return
    else:
        ans.click()
    page.wait_for_timeout(700)
    info = page.evaluate("""() => {
        const els = [...document.querySelectorAll('*')].filter(e =>
            e.offsetParent !== null && e.children.length === 0 &&
            /пустое поле удалит ответ/i.test(e.textContent||''));
        if (!els.length) return {hint: null};
        const h = els[0];
        const s = getComputedStyle(h);
        // соседние подсказки для сравнения
        const others = [...document.querySelectorAll(
            '[class*=hint],[class*=help],[class*=tip],small,.form-text')]
            .filter(e => e !== h && e.offsetParent !== null && e.innerText.trim())
            .slice(0, 3).map(e => {
                const t = getComputedStyle(e);
                return {cls: (e.className||'').slice(0,30),
                        font: t.fontSize + ' ' + t.fontFamily.slice(0,30),
                        color: t.color, style: t.fontStyle};
            });
        return {
            hint: {cls: (h.className||'') + '|' + h.tagName,
                   font: s.fontSize + ' ' + s.fontFamily.slice(0,30),
                   color: s.color, style: s.fontStyle, display: s.display},
            others
        }; }""")
    shot(page, _SHOT + "_87")
    if not info.get("hint"):
        log(87, "BLOCKED", "подсказка «Пустое поле удалит ответ» не отображается "
                           "после «Ответить»")
        return
    h = info["hint"]
    others = info["others"]
    # эталон подсказок дизайн-системы (проба 28, post_form.php):
    # span.hint — 13px normal Nunito, color rgb(90, 103, 87)
    ref_size, ref_style, ref_font = "13px", "normal", "nunito"
    ref_color = "rgb(90, 103, 87)"
    if not others:
        # на странице отзывов других подсказок нет — сравниваем с эталоном
        # подсказок сайта (span.hint на форме публикации лота, проба 28):
        # 13px normal Nunito, color rgb(90, 103, 87)
        parts = h["font"].split()
        size = parts[0] if parts else ""
        font_ok = ref_font in h["font"].lower()
        style_ok = (size == ref_size and h["color"] == ref_color
                    and font_ok and h["cls"].lower().startswith("hint"))
        if style_ok:
            log(87, "PASS",
                f"подсказка {h['cls']!r} оформлена в стиле подсказок сайта: "
                f"font={h['font']}, color={h['color']} — совпадает с эталоном "
                f"span.hint ({ref_size} {ref_style} {ref_font}, {ref_color}) "
                f"на форме публикации; дефект не воспроизводится")
        else:
            log(87, "FAIL",
                f"стиль подсказки отличается от эталона дизайн-системы: "
                f"hint={h}; эталон span.hint: {ref_size} {ref_style} {ref_font}, "
                f"color={ref_color}")
        return
    diffs = [o for o in others
             if o["font"].split()[0] != h["font"].split()[0]
             or o["color"] != h["color"]]
    if diffs:
        log(87, "FAIL",
            f"стиль подсказки отличается: hint={h}; соседние={diffs[:2]}")
    else:
        log(87, "PASS", f"стиль подсказки совпадает с соседними: hint={h}, "
                        f"others={others[:2]}")


def check_93(page, log):
    """«Развернуть список» перегораживается границой формы (свернутые переписки)."""
    if not _as(page, "authorized"):
        log(93, "BLOCKED", "нет входа")
        return
    if not _tab(page, "messages", 1100):
        log(93, "BLOCKED", "нет вкладки «Сообщения»")
        return
    # сворачиваем список диалогов, затем показываем тултип «Развернуть список»
    clicked = page.evaluate("""() => {
        const b = document.querySelector('.chat-collapse');
        if (!b) return false;
        b.click();
        return true;
    }""")
    if not clicked:
        log(93, "BLOCKED", "нет иконки свёрнутого списка (.chat-collapse)",
            shot(page, _SHOT + "_93_noicon"))
        return
    page.wait_for_timeout(600)
    info = page.evaluate("""() => {
        const b = document.querySelector('.chat-collapse');
        if (!b) return {err: 'кнопка пропала после клика'};
        const tipBefore = b.getAttribute('data-tooltip');
        b.focus();
        const t = document.getElementById('chatTooltip');
        if (!t || t.hidden) return {err: 'тултип не показался', tipBefore};
        const r = t.getBoundingClientRect();
        const s = getComputedStyle(t);
        const side = document.querySelector('.chat-side');
        const sr = side ? side.getBoundingClientRect() : null;
        // обрезка контейнерами с overflow (суть дефекта #93);
        // elementFromPoint неприменим: у тултипа pointer-events:none
        const clipped = [];
        let e = t.parentElement;
        while (e && e !== document.body) {
            const cs = getComputedStyle(e);
            if (cs.overflow !== 'visible' || cs.overflowX !== 'visible' ||
                cs.overflowY !== 'visible') {
                const er = e.getBoundingClientRect();
                clipped.push({cls: (e.className||'').toString().slice(0,40),
                              ov: cs.overflow,
                              clips: r.left < er.left || r.right > er.right ||
                                     r.top < er.top || r.bottom > er.bottom});
            }
            e = e.parentElement;
        }
        return {
            text: (t.innerText||'').slice(0,40), tipBefore,
            rect: [Math.round(r.top), Math.round(r.left),
                   Math.round(r.width), Math.round(r.height)],
            pos: s.position, z: s.zIndex, pe: s.pointerEvents,
            parent: t.parentElement.tagName,
            inViewport: r.top >= 0 && r.left >= 0 &&
                r.right <= window.innerWidth && r.bottom <= window.innerHeight,
            clipped,
            sideRect: sr ? [Math.round(sr.top), Math.round(sr.left),
                            Math.round(sr.width), Math.round(sr.height)] : null
        };
    }""")
    shot(page, _SHOT + "_93")
    if info.get("err"):
        log(93, "BLOCKED", f"не удалось показать тултип: {info}")
        return
    # дефект: надпись обрезается границей .chat-side (overflow:hidden).
    # Исправление: chat-tooltips.js портирует тултип в body (position:fixed).
    text_ok = "развернуть" in info.get("text", "").lower()
    clipped = [c for c in info.get("clipped", []) if c.get("clips")]
    if not info["inViewport"] or info.get("parent") != "BODY" or clipped:
        log(93, "FAIL",
            f"надпись {info['text']!r} не видна целиком: rect={info['rect']}, "
            f"inViewport={info['inViewport']}, parent={info.get('parent')}, "
            f"обрезающие контейнеры={clipped}, "
            f"data-tooltip={info.get('tipBefore')!r}")
    elif not text_ok:
        log(93, "BLOCKED",
            f"тултип показан, но текст не «Развернуть список»: {info['text']!r} "
            f"(data-tooltip={info.get('tipBefore')!r})")
    else:
        log(93, "PASS",
            f"тултип {info['text']!r} портирован в body (position={info['pos']}, "
            f"z={info['z']}, pointer-events={info.get('pe')}), rect="
            f"{info['rect']} целиком в viewport, обрезающих контейнеров нет "
            f"(clipped={info.get('clipped')}), вне .chat-side "
            f"{info.get('sideRect')} — не обрезается границей формы",
            shot(page, _SHOT + "_93"))


def check_132(page, log):
    """Имя/город модератора вместо «Модерация» в диалоге по спору отзыва.

    Сценарий пройден вживую (проба 21): admin → review_dispute.php?review=2 →
    textarea#msg-21 → «Отправить»; получатель (masha) видит диалог
    account.php?tab=messages&id=13. Заголовок открытого диалога (.chat-head)
    должен быть «Кроха · Модерация», а не «Админитсратор | Москва».
    """
    marker = f"QA Кроха #132 {int(time.time())}"
    # убираем возможные остатки прошлых прогонов
    old = _db("SELECT id FROM messages WHERE text LIKE '%QA Кроха #132%'")
    old_ids = [x for r in old for x in r if isinstance(x, str) and x.isdigit()]
    if old_ids:
        _write(f"DELETE FROM messages WHERE id IN ({','.join(old_ids)})")
    # 1) админ отправляет сообщение в диалог спора отзыва
    if not _as(page, "admin"):
        log(132, "BLOCKED", "нет входа под admin")
        return
    goto(page, ORIGIN + "/review_dispute.php?review=2", 1500)
    body = body_text(page, 2500)
    if re.search(r"не найден|нет доступа|404", body, re.I):
        log(132, "BLOCKED",
            f"форма разбора спора отзыва недоступна (review=2): "
            f"{body[:120]!r} — нет данных")
        return
    ta = page.locator("textarea#msg-21, textarea[name=msg], "
                      "textarea[placeholder*='модерац']").first
    if not ta.count():
        log(132, "BLOCKED", "нет поля ввода сообщения в форме разбора спора")
        return
    ta.fill(marker)
    page.locator("button:has-text('Отправить'), input[value='Отправить']").first \
        .click(timeout=6000)
    page.wait_for_timeout(1800)
    sent = _db(f"SELECT id, conversation_id FROM messages "
               f"WHERE text LIKE '%{marker}%'")
    conv = None
    for r in sent:
        nums = [x for x in r if isinstance(x, str) and x.isdigit()]
        if len(nums) >= 2:
            conv = nums[1]
            break
    if not conv:
        log(132, "BLOCKED",
            f"сообщение модерации не создалось (marker={marker!r}) — "
            f"сценарий не наступил")
        return
    # 2) получатель: masha (conv 13 — admin↔masha по спору отзыва)
    who = None
    for cand, uid in (("masha", 21), ("anna", 22), ("authorized", 6),
                      ("seller", 7)):
        hit = _db(f"SELECT id FROM conversations WHERE id={conv} AND "
                  f"(buyer_id={uid} OR seller_id={uid})")
        if len(hit) > 1:
            who = cand
            break
    if not who:
        log(132, "BLOCKED",
            f"диалог {conv} не с нашим аккаунтом — просмотреть нельзя")
        return
    if not _as(page, who):
        log(132, "BLOCKED", f"нет входа под {who}")
        return
    goto(page, CFG["account_url"] + "?tab=messages", 1600)
    # открываем диалог (строка со спором)
    page.evaluate("""() => {
        const el = [...document.querySelectorAll('*')].filter(e =>
            e.children.length && /Разбор спора/.test(e.innerText||'') &&
            e.innerText.length < 300);
        if (el.length) el[el.length-1].click();
    }""")
    page.wait_for_timeout(2500)
    try:
        page.wait_for_load_state("networkidle", timeout=8000)
    except Exception:  # noqa: BLE001
        pass
    page.wait_for_timeout(800)
    head = page.evaluate("""() => {
        const h = document.querySelector('[class*=chat-head]');
        return {url: location.href,
                head: h ? (h.innerText||'').replace(/\\n+/g,' | ').slice(0,250)
                        : '',
                list: [...document.querySelectorAll('[class*=chat-item],'
                      + '[class*=dialog-item],li')]
                    .filter(e => /Разбор спора/.test(e.innerText||''))
                    .map(e => (e.innerText||'').replace(/\\n+/g,' | ')
                        .slice(0,150))};
    }""")
    shot(page, _SHOT + "_132")
    # 3) уборка тестовых сообщений
    cleanup = _db("SELECT id FROM messages WHERE text LIKE '%QA Кроха #132%'")
    cids = [x for r in cleanup for x in r if isinstance(x, str) and x.isdigit()]
    if cids:
        _write(f"DELETE FROM messages WHERE id IN ({','.join(cids)})")
    title = head.get("head") or ""
    if not title:
        log(132, "BLOCKED",
            f"диалог не открылся (URL={head.get('url','')[:70]}) — "
            f"не удалось прочитать заголовок; убрано сообщений: {len(cids)}")
        return
    # ожидаемое: «Кроха · Модерация»; дефект: имя/город отправителя-админа
    sender_name, sender_city = "Админитсратор", "Москва"
    if sender_name in title or sender_city in title:
        log(132, "FAIL",
            f"в заголовке диалога показаны имя/город модератора "
            f"({title!r}) вместо общего «Кроха · Модерация» "
            f"(диалог {conv}, получатель {who}); убрано сообщений: {len(cids)}",
            shot(page, _SHOT + "_132"))
    elif "Модерация" in title:
        log(132, "PASS",
            f"диалог подписан общей «Кроха · Модерация» ({title!r}), "
            f"имя/город модератора не показываются (диалог {conv}, "
            f"получатель {who}); убрано сообщений: {len(cids)}",
            shot(page, _SHOT + "_132"))
    else:
        log(132, "BLOCKED",
            f"неожиданный заголовок диалога: {title!r} (диалог {conv}); "
            f"убрано сообщений: {len(cids)}")


def check_162(page, log):
    """Окно подтверждения удаления поиска под иконкой корзины соседней карточки."""
    if not _as(page, "masha"):
        log(162, "BLOCKED", "нет входа под masha (8 сохранённых поисков)")
        return
    if not _tab(page, "searches", 1100):
        # «Поиски» может быть tab=saved / tab=search
        goto(page, CFG["account_url"], 700)
        link = page.locator("a:has-text('Поиски')").first
        if not link.count():
            log(162, "BLOCKED", "нет раздела «Поиски»")
            return
        link.click()
        page.wait_for_timeout(1000)
    # карточки: <article ss-card> с <details><summary class="icon-btn is-danger">
    info = page.evaluate("""() => {
        const cards = [...document.querySelectorAll('article.ss-card')];
        const sums = cards.map(c => c.querySelector('summary')).filter(Boolean);
        return {cards: cards.length, summaries: sums.length};
    }""")
    if info["summaries"] < 2:
        log(162, "BLOCKED",
            f"предусловие не выполнено: карточек {info['cards']}, иконок удаления "
            f"(summary) {info['summaries']} — нужно минимум 2")
        return
    # открываем подтверждение у первой карточки (без удаления!)
    res = page.evaluate("""() => {
        const cards = [...document.querySelectorAll('article.ss-card')];
        const s0 = cards[0].querySelector('summary');
        s0.click();
        const d0 = s0.parentElement;
        const form = d0.querySelector('form');
        if (!form || !d0.open) return {open: d0.open, form: null};
        const fr = form.getBoundingClientRect();
        // иконка корзины соседней (2-й) карточки
        const s1 = cards[1].querySelector('summary');
        const sr = s1.getBoundingClientRect();
        const cx = sr.left + sr.width/2, cy = sr.top + sr.height/2;
        const top = document.elementFromPoint(cx, cy);
        const inForm = form.contains(top) || top === form;
        const ts = getComputedStyle(top);
        const fs = getComputedStyle(form.closest('details') || form);
        return {
            open: d0.open,
            form: [Math.round(fr.top), Math.round(fr.left),
                   Math.round(fr.width), Math.round(fr.height)],
            neighbor: [Math.round(sr.top), Math.round(sr.left),
                       Math.round(sr.width), Math.round(sr.height)],
            overlap: fr.left < sr.right && sr.left < fr.right &&
                     fr.top < sr.bottom && sr.top < fr.bottom,
            topEl: top.tagName + '.' + (top.className||'').toString().slice(0,40),
            topIsFormPart: inForm,
            topZ: ts.zIndex, formZ: fs.zIndex
        };
    }""")
    shot(page, _SHOT + "_162")
    # закрываем details, ничего не удаляя
    page.evaluate("""() => {
        document.querySelectorAll('article.ss-card details[open]')
            .forEach(d => d.open = false);
    }""")
    if not res or not res.get("form"):
        log(162, "BLOCKED",
            f"не удалось открыть подтверждение удаления: {res}")
        return
    if not res.get("overlap"):
        log(162, "BLOCKED",
            f"форма подтверждения не пересекается с иконкой соседней карточки: "
            f"form={res['form']}, neighbor={res['neighbor']} — проверка "
            f"перекрытия нерелевантна")
        return
    if res.get("topIsFormPart"):
        log(162, "PASS",
            f"окно подтверждения отрисовано поверх иконки корзины соседней "
            f"карточки: elementFromPoint({res['neighbor']})={res['topEl']} "
            f"(z={res['topZ']} vs {res['formZ']}), form={res['form']} — "
            f"ожидаемый порядок")
    else:
        log(162, "FAIL",
            f"иконка корзины соседней карточки отрисована поверх окна "
            f"подтверждения: elementFromPoint({res['neighbor']})={res['topEl']} "
            f"(z={res['topZ']} vs form z={res['formZ']}), form={res['form']}, "
            f"neighbor={res['neighbor']}")


def _banner_overlap(page, log, num, label):
    info = page.evaluate("""() => {
        const h1 = [...document.querySelectorAll('h1,h2,[class*=title]')].find(e =>
            /детские вещи снова нужны/i.test(e.innerText||'') && e.offsetParent !== null);
        const btn = [...document.querySelectorAll('a,button')].find(e =>
            /разместить объявление|найти вещь/i.test((e.innerText||'').trim()) &&
            e.offsetParent !== null);
        const ill = [...document.querySelectorAll(
            '[class*=banner] img, [class*=banner] svg, [class*=hero] img, ' +
            '[class*=hero] svg, [class*=illus] img, [class*=illus] svg, ' +
            '[class*=banner] [class*=draw], [class*=hero] [class*=draw]')]
            .find(e => e.offsetParent !== null) ||
            [...document.querySelectorAll('main img, .hero img')].find(e =>
                e.offsetParent !== null);
        const rect = e => { if (!e) return null; const r = e.getBoundingClientRect();
            return {t: Math.round(r.top), l: Math.round(r.left),
                    w: Math.round(r.width), h: Math.round(r.height)}; };
        const inter = (a, b) => a && b && a.l < b.l + b.w && b.l < a.l + a.w &&
            a.t < b.t + b.h && b.t < a.t + a.h;
        const hr = rect(h1), br = rect(btn), ir = rect(ill);
        return {h1: hr, btn: br, ill: ir,
                h1_over: inter(hr, ir), btn_over: inter(br, ir),
                free_right: (ir && br) ? (br.l + br.w) - (ir.l + ir.w) : null,
                bannerW: document.querySelector('[class*=banner],[class*=hero]') ?
                    Math.round(document.querySelector('[class*=banner],[class*=hero]')
                        .getBoundingClientRect().width) : null}; }""")
    shot(page, _SHOT + f"_{num}")
    if not info.get("h1") and not info.get("btn"):
        log(num, "BLOCKED", f"баннер/заголовок не найдены ({label})")
        return
    if info.get("h1_over") or info.get("btn_over"):
        log(num, "FAIL",
            f"{label}: наложение на иллюстрацию — h1_over={info['h1_over']}, "
            f"btn_over={info['btn_over']}; h1={info['h1']}, btn={info['btn']}, "
            f"ill={info['ill']}")
    else:
        log(num, "PASS",
            f"{label}: пересечений нет — h1={info['h1']}, btn={info['btn']}, "
            f"ill={info['ill']}")


def check_164(page, log):
    """Планшет вертикально 768×1024: заголовок баннера на иллюстрации."""
    page.set_viewport_size({"width": 768, "height": 1024})
    try:
        goto(page, CFG["base_url"], 1200)
        _banner_overlap(page, log, 164, "768×1024 (планшет вертикально)")
    finally:
        page.set_viewport_size({"width": 1280, "height": 720})


def check_191(page, log):
    """Смартфон горизонтально ~812×375: текст/кнопка на иллюстрации баннера."""
    page.set_viewport_size({"width": 812, "height": 375})
    try:
        goto(page, CFG["base_url"], 1200)
        _banner_overlap(page, log, 191, "812×375 (смартфон горизонтально)")
    finally:
        page.set_viewport_size({"width": 1280, "height": 720})


def check_194(page, log):
    """Планшет вертикально: текст «Найти вещь» съезжает вверх в кнопке."""
    page.set_viewport_size({"width": 768, "height": 1024})
    try:
        goto(page, CFG["base_url"], 1200)
        info = page.evaluate("""() => {
            const btn = [...document.querySelectorAll('a,button')].find(e =>
                /^найти вещь$/i.test((e.innerText||'').trim()) &&
                e.offsetParent !== null);
            if (!btn) return null;
            const br = btn.getBoundingClientRect();
            const rng = document.createRange();
            rng.selectNodeContents(btn);
            const tr = rng.getBoundingClientRect();
            const s = getComputedStyle(btn);
            return {
                btn: [Math.round(br.top), Math.round(br.bottom),
                      Math.round(br.left), Math.round(br.right)],
                text: [Math.round(tr.top), Math.round(tr.bottom),
                       Math.round(tr.left), Math.round(tr.right)],
                pad: s.paddingTop + '/' + s.paddingBottom,
                lh: s.lineHeight, fs: s.fontSize,
                display: s.display, align: s.alignItems
            }; }""")
        shot(page, _SHOT + "_194")
        if not info:
            log(194, "BLOCKED", "кнопка «Найти вещь» не найдена на 768×1024")
        else:
            bt, bb = info["btn"][0], info["btn"][1]
            tt, tb = info["text"][0], info["text"][1]
            top_gap = tt - bt
            bot_gap = bb - tb
            if abs(top_gap - bot_gap) > 3:
                log(194, "FAIL",
                    f"текст не отцентрирован: верхний отступ {top_gap}px vs нижний "
                    f"{bot_gap}px (btn={info['btn']}, text={info['text']}, "
                    f"pad={info['pad']}, lh={info['lh']})")
            else:
                log(194, "PASS",
                    f"текст отцентрирован: верх {top_gap}px = низ {bot_gap}px "
                    f"(pad={info['pad']}, lh={info['lh']})")
    finally:
        page.set_viewport_size({"width": 1280, "height": 720})


CHECKS = {
    82: check_82,
    87: check_87,
    93: check_93,
    132: check_132,
    162: check_162,
    164: check_164,
    191: check_191,
    194: check_194,
}


def run(page, log):
    only = os.environ.get("KROHA_ONLY")
    ids = [int(x) for x in only.split(",")] if only else sorted(CHECKS)
    for n in ids:
        if n in CHECKS:
            try:
                CHECKS[n](page, log)
            except Exception as e:  # noqa: BLE001
                log(n, "ERROR", f"{type(e).__name__}: {e}"[:400])
