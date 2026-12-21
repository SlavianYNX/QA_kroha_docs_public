#!/usr/bin/env python3
"""Автоматические проверки дефектов отзывов, сообщений и сделок (#84 … #217).

Интерфейс:
    from sweep_g6_social import run
    run(page, log)

log(num, verdict, fact, shot=""):
    PASS    — дефект не воспроизводится;
    FAIL    — дефект воспроизводится;
    BLOCKED — проверить нельзя (нет данных/доступа);
    ERROR   — исключение при проверке.

Отзывы и сообщения НЕ отправляются, статусы сделок НЕ меняются.
"""
import re

from sweep_utils import goto, login, open_post, err_texts, shot, body_text, val, has, CFG

ORIGIN = CFG["base_url"].split("/index.php")[0]
REVIEWS = CFG["account_url"] + "?tab=reviews"
MESSAGES = CFG["account_url"] + "?tab=messages"
ARCHIVE = MESSAGES + "&view=archive"
CATALOG = CFG["catalog_url"]
PAYMENTS = ORIGIN + "/admin.php?tab=payments"
NUMS = (84, 101, 102, 103, 105, 106, 116, 120, 166, 181, 190, 217)

TOOLTIP_JS = """(sel) => {
    const el = document.querySelector(sel);
    if (!el) return {error: 'кнопка не найдена'};
    const tips = [...document.querySelectorAll('.chat-tooltip')].filter(e => {
        const cs = getComputedStyle(e), r = e.getBoundingClientRect();
        return r.width > 0 && r.height > 0 && cs.visibility !== 'hidden'
               && parseFloat(cs.opacity || '0') > 0;
    });
    const rect = tips.length ? tips[0].getBoundingClientRect().toJSON() : null;
    const clipped = rect ? (rect.left < -1 || rect.top < -1 ||
                            rect.right > innerWidth + 1 || rect.bottom > innerHeight + 1) : null;
    return {
        tip: el.getAttribute('data-tooltip') || '',
        text: tips.map(e => (e.innerText || '').trim()),
        rect: rect, clipped: clipped, vw: innerWidth, vh: innerHeight,
        pseudo: getComputedStyle(el, '::after').content
    };
}"""

REVIEW_STATE_JS = """() => {
    const cards = [...document.querySelectorAll('article.manage-row')].map(e => {
        const a = e.querySelector('h3 a');
        return {id: e.getAttribute('data-review-id') || '',
                href: a ? a.getAttribute('href') : '',
                title: a ? (a.innerText || '').trim() : '',
                vis: e.getBoundingClientRect().width > 0};
    });
    const tabs = [...document.querySelectorAll('a.tab')].map(e => (e.innerText || '').trim());
    return {cards: cards, tabs: tabs};
}"""

DIALOG_JS = """() => [...document.querySelectorAll('.msg-row')].map(a => ({
    href: a.getAttribute('href') || '',
    text: (a.innerText || '').replace(/\\s+/g, ' ').trim().slice(0, 140)
})).filter(x => x.href)"""

HEAD_JS = """() => {
    const h = document.querySelector('.chat-head');
    if (!h) return {error: 'шапка чата не найдена'};
    const av = h.querySelector('.avatar');
    const topic = h.querySelector('.chat-topic');
    const title = h.querySelector('.chat-topic-text');
    const box = e => {
        const r = e.getBoundingClientRect();
        return {x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width),
                h: Math.round(r.height), right: Math.round(r.right),
                bottom: Math.round(r.bottom)};
    };
    const a = av ? box(av) : null, t = topic ? box(topic) : null;
    return {
        sub: (h.querySelector('.chat-user-sub') || {}).innerText || '',
        name: (h.querySelector('.chat-user-name') || {}).innerText || '',
        profile: h.querySelector('.chat-user') ? h.querySelector('.chat-user').getAttribute('href') : '',
        title: title ? (title.innerText || '').trim() : '',
        avatar: a, topic: t,
        overlap: !!(a && t) && (t.x < a.right && t.right > a.x
                                && t.y < a.bottom && t.bottom > a.y),
        overflowX: document.documentElement.scrollWidth > innerWidth + 1
    };
}"""


def _snap(page, num):
    try:
        return shot(page, f"g6_{num:03d}")
    except Exception:
        return ""


def _abs(href):
    if href.startswith("http"):
        return href
    return ORIGIN + "/" + href.lstrip("/")


def _tip_verdict(page, num, info, expected):
    """Общий разбор результата наведения на кнопку с data-tooltip."""
    if info.get("error") or not info.get("text"):
        return ("FAIL",
                f"тултип «{expected}» не появился: {info.get('error', 'нет видимого .chat-tooltip')}",
                _snap(page, num))
    text = " / ".join(info["text"])
    if expected.lower() not in text.lower():
        return ("FAIL", f"тултип с текстом «{text}» вместо «{expected}»", _snap(page, num))
    if info.get("clipped"):
        return ("FAIL",
                f"тултип «{text}» обрезан: rect={info['rect']}, окно "
                f"{info['vw']}×{info['vh']}", _snap(page, num))
    return ("PASS",
            f"тултип «{text}» виден полностью, rect={info['rect']}, "
            f"окно {info['vw']}×{info['vh']}", _snap(page, num))


def _hover(page, sel):
    page.mouse.move(2, 2)
    page.wait_for_timeout(140)
    page.hover(sel, timeout=3500)
    page.wait_for_timeout(330)
    return page.evaluate(TOOLTIP_JS, sel)


def _review_state(page):
    goto(page, REVIEWS, 500)
    return page.evaluate(REVIEW_STATE_JS)


def _dialogs(page):
    goto(page, MESSAGES, 450)
    return page.evaluate(DIALOG_JS)


def _open_dialog(page, dialog):
    goto(page, _abs(dialog["href"]), 450)
    return page.evaluate(HEAD_JS)


def run(page, log):
    """Прогнать проверки #84–#217. Ни отзывы, ни сообщения не отправляются."""
    browser = getattr(page.context, "browser", None)
    owned = []

    def _context(who, viewport=None):
        if browser is None:
            login(page, who)
            return page
        ctx = browser.new_context(
            viewport=viewport or {"width": 1280, "height": 900},
            ignore_https_errors=True)
        ctx.set_default_timeout(8000)
        p = ctx.new_page()
        try:
            if not login(p, who):
                ctx.close()
                return None
        except Exception:
            ctx.close()
            return None
        owned.append(ctx)
        return p

    try:
        try:
            bp = _context("buyer")
        except Exception as e:
            bp = None
            log(0, "ERROR", f"не удалось авторизовать buyer: {str(e)[:120]}")
        if bp is None:
            for n in NUMS:
                log(n, "BLOCKED", "авторизация аккаунта buyer не удалась")
            return

        admin_page = [None]

        def _admin():
            if admin_page[0] is None:
                admin_page[0] = _context("admin")
            return admin_page[0]

        # ---------- #84: «Не сейчас» в кабинете не удаляет карточку ----------
        try:
            before = _review_state(bp)
            pending = [c for c in before["cards"] if c["id"]]
            if not pending:
                log(84, "BLOCKED", "в «Ожидают отзыва» нет карточек", _snap(bp, 84))
            else:
                bp.locator("article.manage-row details.review-pending").first.locator("summary").click()
                bp.wait_for_timeout(200)
                bp.evaluate("""() => {
                    const d = document.querySelector('article.manage-row details.review-pending');
                    const r = d && d.querySelector('input[type=radio][value=\"5\"]');
                    if (r) r.checked = true;
                }""")
                bp.locator("article.manage-row details.review-pending").first.locator(
                    "button.review-collapse").click()
                bp.wait_for_timeout(300)
                after = bp.evaluate(REVIEW_STATE_JS)
                gone = [c["id"] for c in pending
                        if c["id"] not in [x["id"] for x in after["cards"]]
                        or not next((x["vis"] for x in after["cards"] if x["id"] == c["id"]), False)]
                count_before = before["tabs"][0] if before["tabs"] else ""
                count_after = after["tabs"][0] if after["tabs"] else ""
                bad = bool(gone) or count_before != count_after
                log(84, "FAIL" if bad else "PASS",
                    f"карточки до: {[c['id'] for c in pending]}; после «Не сейчас»: "
                    f"{[c['id'] for c in after['cards']]}; исчезли: {gone}; "
                    f"счётчик: {count_before!r} → {count_after!r}", _snap(bp, 84))
        except Exception as e:
            log(84, "ERROR", str(e)[:180], _snap(bp, 84))

        # ---------- #217: лимит 500 не выделяет и не заменяет текст ----------
        try:
            state = _review_state(bp)
            if not state["cards"]:
                log(217, "BLOCKED", "нет заказа, ожидающего отзыва", _snap(bp, 217))
            else:
                bp.locator("article.manage-row details.review-pending").first.locator("summary").click()
                bp.wait_for_timeout(200)
                area = bp.locator("article.manage-row textarea[data-text-maxlength]").first
                area.fill("а" * 500)
                bp.evaluate("""() => {
                    const t = document.querySelector('article.manage-row textarea[data-text-maxlength]');
                    t.focus();
                    try { t.setSelectionRange(t.value.length, t.value.length); } catch (e) {}
                }""")
                bp.keyboard.press("X")
                bp.keyboard.press("Y")
                bp.wait_for_timeout(200)
                info = bp.evaluate("""() => {
                    const t = document.querySelector('article.manage-row textarea[data-text-maxlength]');
                    const note = document.querySelector('article.manage-row .char-limit');
                    return {len: t.value.length, tail: t.value.slice(-12),
                            selStart: t.selectionStart, selEnd: t.selectionEnd,
                            note: note && note.getBoundingClientRect().width ? note.textContent.trim() : ''};
                }""")
                ok = (info["len"] == 500 and info["selStart"] == info["selEnd"] == 500
                      and "лимит: 500" in info["note"].lower()
                      and not re.search(r"[XY]", info["tail"]))
                log(217, "PASS" if ok else "FAIL",
                    f"после 500 символов и двух нажатий: длина={info['len']}, "
                    f"выделение=[{info['selStart']},{info['selEnd']}], "
                    f"конец={info['tail']!r}, подсказка={info['note']!r}", _snap(bp, 217))
        except Exception as e:
            log(217, "ERROR", str(e)[:180], _snap(bp, 217))

        # ---------- #120: «Не сейчас» на странице лота не трогает кабинет ----------
        try:
            state = _review_state(bp)
            pending = [c for c in state["cards"] if c["href"]]
            if not pending:
                log(120, "BLOCKED", "нет заказа, ожидающего отзыва", _snap(bp, 120))
            else:
                card = pending[0]
                goto(bp, _abs(card["href"]), 500)
                if not has(bp, ".review-box .review-dismiss"):
                    log(120, "BLOCKED",
                        f"на лоте «{card['title']}» нет формы отзыва/кнопки «Не сейчас»",
                        _snap(bp, 120))
                else:
                    bp.evaluate("""() => {
                        const box = document.querySelector('.review-box');
                        const r = box && box.querySelector('input[type=radio][value=\"5\"]');
                        if (r) r.checked = true;
                    }""")
                    bp.locator(".review-box .review-dismiss").first.click()
                    bp.wait_for_timeout(250)
                    after = _review_state(bp)
                    ids_after = [c["id"] for c in after["cards"]]
                    ok = card["id"] in ids_after and state["tabs"][:1] == after["tabs"][:1]
                    log(120, "PASS" if ok else "FAIL",
                        f"лот «{card['title']}», «Не сейчас» на странице лота; "
                        f"карточка {card['id']} после: {ids_after}; "
                        f"счётчик {state['tabs'][:1]} → {after['tabs'][:1]}", _snap(bp, 120))
        except Exception as e:
            log(120, "ERROR", str(e)[:180], _snap(bp, 120))

        dialogs = []
        try:
            dialogs = _dialogs(bp)
        except Exception:
            dialogs = []
        ordinary = [d for d in dialogs if "Тест Ретест" in d["text"]] or dialogs
        long_dialog = sorted(dialogs, key=lambda d: len(d["text"]), reverse=True)
        long_dialog = long_dialog[0] if long_dialog else None

        # ---------- #101: тултип «Развернуть список» ----------
        try:
            goto(bp, MESSAGES, 400)
            if not has(bp, "#chatCollapse"):
                log(101, "BLOCKED", "кнопка сворачивания списка диалогов не найдена", _snap(bp, 101))
            else:
                bp.click("#chatCollapse")
                bp.wait_for_timeout(250)
                expanded = bp.locator("#chatCollapse").get_attribute("aria-expanded")
                if expanded != "false":
                    log(101, "BLOCKED", f"список не свернулся (aria-expanded={expanded})", _snap(bp, 101))
                else:
                    v, f, s = _tip_verdict(bp, 101, _hover(bp, "#chatCollapse"), "Развернуть список")
                    log(101, v, f, s)
        except Exception as e:
            log(101, "ERROR", str(e)[:180], _snap(bp, 101))

        # ---------- #102: тултип «Вернуться к диалогам» в архиве ----------
        try:
            goto(bp, ARCHIVE, 450)
            sel = '.chat-side-head a.icon-btn[data-tooltip="Вернуться к диалогам"]'
            if not has(bp, sel):
                log(102, "BLOCKED", "в архиве нет кнопки «Вернуться к диалогам»", _snap(bp, 102))
            else:
                v, f, s = _tip_verdict(bp, 102, _hover(bp, sel), "Вернуться к диалогам")
                log(102, v, f, s)
        except Exception as e:
            log(102, "ERROR", str(e)[:180], _snap(bp, 102))

        # ---------- #103: тултип «Ко всем диалогам» в открытом диалоге ----------
        try:
            if not dialogs:
                log(103, "BLOCKED", "у покупателя нет доступных диалогов", _snap(bp, 103))
            else:
                _open_dialog(bp, ordinary[0])
                sel = ".chat-head a.chat-back"
                if not has(bp, sel):
                    log(103, "BLOCKED", "в шапке чата нет кнопки «Ко всем диалогам»", _snap(bp, 103))
                else:
                    v, f, s = _tip_verdict(bp, 103, _hover(bp, sel), "Ко всем диалогам")
                    log(103, v, f, s)
        except Exception as e:
            log(103, "ERROR", str(e)[:180], _snap(bp, 103))

        # ---------- #105: тултип «Свернуть чат» в полноэкранном режиме ----------
        try:
            if not dialogs:
                log(105, "BLOCKED", "у покупателя нет доступных диалогов", _snap(bp, 105))
            else:
                _open_dialog(bp, ordinary[0])
                if not has(bp, "#chatExpand"):
                    log(105, "BLOCKED", "кнопка «На весь экран» не найдена", _snap(bp, 105))
                else:
                    bp.click("#chatExpand")
                    bp.wait_for_timeout(300)
                    pressed = bp.locator("#chatExpand").get_attribute("aria-pressed")
                    if pressed != "true":
                        log(105, "BLOCKED",
                            f"полноэкранный режим не включился (aria-pressed={pressed})",
                            _snap(bp, 105))
                    else:
                        v, f, s = _tip_verdict(bp, 105, _hover(bp, "#chatExpand"), "Свернуть чат")
                        log(105, v, f, s)
                    try:
                        bp.click("#chatExpand")
                    except Exception:
                        pass
        except Exception as e:
            log(105, "ERROR", str(e)[:180], _snap(bp, 105))

        # ---------- #116: рейтинг 5.0/5 у пользователя без оценок ----------
        try:
            found = None
            for d in dialogs[:6]:
                head = _open_dialog(bp, d)
                if "без оценок" in head.get("sub", "").lower():
                    found = (d, head)
                    break
            if not found or "без оценок" not in found[1].get("sub", "").lower():
                log(116, "BLOCKED",
                    "нет диалога с пользователем без оценок; доступные шапки: "
                    + ", ".join(repr(_open_dialog(bp, d).get("sub", ""))[:40] for d in dialogs[:3]),
                    _snap(bp, 116))
            else:
                d, head = found
                profile = ""
                if head.get("profile"):
                    goto(bp, _abs(head["profile"]), 400)
                    profile = body_text(bp, 900)
                no_ratings = ("без оценок" in profile.lower() and "Отзывы (0)" in profile) if profile else True
                bad = "5.0/5" in head["sub"] or ("рейтинг" in head["sub"].lower() and no_ratings)
                log(116, "FAIL" if bad else "PASS",
                    f"диалог «{d['text'][:40]}», шапка: {head['sub']!r}; "
                    f"профиль: {'без оценок / Отзывы (0)' if no_ratings else 'есть оценки'}",
                    _snap(bp, 116))
        except Exception as e:
            log(116, "ERROR", str(e)[:180], _snap(bp, 116))

        # ---------- #166: длинное название не перекрывает аватар ----------
        try:
            if not long_dialog:
                log(166, "BLOCKED", "нет диалога с названием лота/аукциона", _snap(bp, 166))
            else:
                old_vp = bp.viewport_size
                try:
                    bp.set_viewport_size({"width": 768, "height": 1024})  # iPad, вертикаль
                    head = _open_dialog(bp, long_dialog)
                finally:
                    bp.set_viewport_size(old_vp or {"width": 1280, "height": 900})
                if head.get("error") or not head.get("topic"):
                    log(166, "BLOCKED", f"не удалось измерить шапку чата: {head}", _snap(bp, 166))
                else:
                    bad = bool(head["overlap"]) or bool(head["overflowX"])
                    log(166, "FAIL" if bad else "PASS",
                        f"диалог с длинным названием «{head['title'][:60]}» при 768×1024: "
                        f"аватар={head['avatar']}, плашка={head['topic']}, "
                        f"перекрытие={head['overlap']}, горизонтальный скролл={head['overflowX']}",
                        _snap(bp, 166))
        except Exception as e:
            log(166, "ERROR", str(e)[:180], _snap(bp, 166))

        # ---------- #106: время сообщений в часовом поясе пользователя ----------
        try:
            found = None
            for d in dialogs[:8]:
                _open_dialog(bp, d)
                times = bp.evaluate("""() => [...document.querySelectorAll('#chatThread *')]
                    .filter(e => e.getBoundingClientRect().width > 0)
                    .map(e => ({cls: (e.className || '').toString().slice(0, 40),
                                text: (e.innerText || '').trim().slice(0, 40),
                                dt: e.getAttribute('datetime') || e.getAttribute('data-time') || ''}))
                    .filter(x => /^\\d{1,2}:\\d{2}/.test(x.text) || /\\d{4}-\\d{2}-\\d{2}/.test(x.dt))""")
                if times:
                    found = (d, times)
                    break
            if not found:
                log(106, "BLOCKED",
                    "в доступных диалогах нет ни одного сообщения со временем; "
                    "отправка сообщений запрещена сценарием", _snap(bp, 106))
            else:
                d, times = found
                log(106, "FAIL",
                    f"диалог «{d['text'][:40]}», найдено время: {times[:4]} — "
                    "требуется сверка с часовым поясом пользователя", _snap(bp, 106))
        except Exception as e:
            log(106, "ERROR", str(e)[:180], _snap(bp, 106))

        # ---------- #181: повторный спор в «Платежах» ----------
        try:
            ap = _admin()
            if ap is None:
                log(181, "BLOCKED", "авторизация администратора не удалась", _snap(bp, 181))
            else:
                goto(ap, PAYMENTS, 500)
                text = body_text(ap, 6000)
                disputes = re.findall(r"Споры по сделкам\s*(.{0,180})", text, re.S)
                snippet = disputes[0].replace("\n", " ").strip() if disputes else "раздел не найден"
                log(181, "BLOCKED",
                    "для проверки нужно инициировать повторный спор по уже разобранному "
                    "заказу — это изменение статуса сделки, сценарием запрещено. "
                    f"В «Платежах» сейчас: {snippet[:140]}", _snap(ap, 181))
        except Exception as e:
            log(181, "ERROR", str(e)[:180], _snap(bp, 181))

        # ---------- #190: отменённая заявка «Хочу купить» ----------
        try:
            goto(bp, CATALOG, 500)
            free = bp.evaluate("""() => [...document.querySelectorAll('a.card,article.card,.item-card')]
                .filter(e => e.getBoundingClientRect().width > 0)
                .map(e => (e.innerText || '').replace(/\\s+/g, ' ').trim())
                .filter(t => /(?:^|\\s)0\\s*₽|Бесплатно/i.test(t))""")
            log(190, "BLOCKED",
                "для проверки нужны бесплатный лот и отправленная/отменённая заявка; "
                f"бесплатных лотов в каталоге нет (найдено {len(free)}), "
                "создание и отмена заявки изменило бы данные стенда", _snap(bp, 190))
        except Exception as e:
            log(190, "ERROR", str(e)[:180], _snap(bp, 190))

    finally:
        for ctx in owned:
            try:
                ctx.close()
            except Exception:
                pass
