#!/usr/bin/env python3
"""Автоматические проверки дефектов личного кабинета / настроек / баллов / заказов.

Интерфейс:
    from sweep_g4_account import run
    run(page, log)

log(num, verdict, fact, shot="")
    PASS    — дефект не воспроизводится;
    FAIL    — дефект воспроизводится;
    BLOCKED — проверить нельзя (нет данных/доступа);
    ERROR   — исключение при проверке.
"""
import os
import tempfile
from pathlib import Path

from PIL import Image

from sweep_utils import goto, login, open_post, err_texts, shot, body_text, val, has, CFG

SETTINGS = CFG["account_url"] + "?tab=settings"
POINTS = CFG["account_url"] + "?tab=points"
OVERVIEW = CFG["account_url"]
PURCHASES = CFG["account_url"] + "?tab=purchases"
HISTORY = CFG["account_url"] + "?tab=history"
POST_FORM = CFG["base_url"].replace("index.php", "post_form.php")
BASE_ORIGIN = CFG["base_url"].split("/index.php")[0]
TMP = os.environ.get("TEMP") or os.environ.get("TMP") or tempfile.gettempdir()
NUMS = (19, 20, 21, 22, 30, 38, 39, 43, 51, 56, 63, 109, 110, 112,
        117, 123, 125, 165, 188, 189, 198, 223, 224)


def _snap(page, num):
    try:
        return shot(page, f"g4_{num:03d}")
    except Exception:
        return ""


def _settings(page):
    goto(page, SETTINGS, 600)
    return page.locator("#pname").count() > 0


def _save_invalid(page, name=None, city=None):
    """Отправить невалидные значения, не меняя сохранённые данные."""
    if not _settings(page):
        return False
    if name is not None:
        page.fill("#pname", name)
    if city is not None:
        page.fill("#pcity", city)
    page.click("form:has(#pname) button[type=submit]")
    page.wait_for_timeout(500)
    return True


def _field_errors(page, needle):
    return page.evaluate("""(needle) => [...document.querySelectorAll('.field-error')]
        .filter(e => e.getBoundingClientRect().width &&
                     (e.textContent || '').includes(needle))
        .map(e => ({
            text: e.textContent.trim().slice(0, 140),
            top: Math.round(e.getBoundingClientRect().top),
            row: e.parentElement ? e.parentElement.className : ''
        }))""", needle)


def _points_state(page):
    goto(page, POINTS, 500)
    return page.evaluate("""() => ({
        balance: parseInt((document.querySelector('.points-balance-num') || {}).textContent || '0', 10),
        text: (document.querySelector('main') || document.body).innerText.replace(/\\s+/g, ' ')
    })""")


def _make_photos(n=3):
    files = []
    for i in range(n):
        p = Path(TMP) / f"g4_account_photo_{i}.jpg"
        try:
            Image.new("RGB", (320, 240), (110 + i * 25, 150, 190)).save(p, "JPEG")
            files.append(str(p))
        except Exception:
            break
    return files


def _publish_full_card(page):
    """Публикация полностью заполненной карточки (для проверки +15 баллов)."""
    before = _points_state(page)
    goto(page, POST_FORM, 700)
    if not has(page, "#title"):
        open_post(page, "Объявление")
    page.fill("#title", "Тест баллов G4 полная карточка")
    page.select_option("#category", index=1)
    page.fill("#price", "350")
    page.select_option("#condition_label", index=1)
    if has(page, "#size"):
        page.fill("#size", "92")
    if has(page, "#season"):
        page.select_option("#season", index=1)
    page.fill("#city", "Москва")
    if has(page, "#gender"):
        page.select_option("#gender", index=1)
    if has(page, "#handover_method"):
        page.select_option("#handover_method", index=1)
    page.fill("#age_min", "2")
    page.fill("#age_max", "5")
    page.fill("#description", "Полностью заполненная карточка для проверки начисления баллов: размер, сезон, три фотографии.")
    photos = _make_photos(3)
    if photos:
        page.set_input_files("#photos", photos)
    page.wait_for_timeout(300)
    page.click("button:has-text('Опубликовать')")
    page.wait_for_timeout(1800)
    after = _points_state(page)
    return before, after


def run(page, log):
    """Прогнать проверки #19–#224. Ни пароль, ни данные не удаляются."""
    try:
        ok = login(page, "authorized")
    except Exception as e:
        ok = False
        log(0, "ERROR", f"не удалось выполнить login(page, 'authorized'): {str(e)[:120]}")
    if not ok:
        for n in NUMS:
            log(n, "BLOCKED", "авторизация аккаунта authorized не удалась")
        return

    bctx = None
    bp = None

    def _buyer():
        """Отдельный контекст покупателя (основная страница остаётся authorized)."""
        nonlocal bctx, bp
        if bp is not None:
            return bp
        browser = getattr(page.context, "browser", None)
        if browser is None:
            return None
        # Стенд иногда отдаёт самоподписанный сертификат — не срывать проверку из-за TLS.
        bctx = browser.new_context(
            viewport=page.viewport_size or {"width": 1280, "height": 720},
            ignore_https_errors=True)
        bp = bctx.new_page()
        bp.set_default_timeout(8000)
        login(bp, "buyer")
        return bp

    def _buyer_orders(p):
        goto(p, PURCHASES, 600)
        hrefs = p.evaluate("""() => [...document.querySelectorAll('a.order-row')]
            .map(a => a.getAttribute('href')).filter(Boolean)""")
        out = []
        for h in hrefs[:8]:
            out.append(h if h.startswith("http") else BASE_ORIGIN + "/" + h.lstrip("/"))
        return out

    try:
        # ---------- #19: дубли ошибки валидации Имени ----------
        try:
            if _save_invalid(page, name="123456"):
                errs = _field_errors(page, "Имя")
                inp_bottom = page.evaluate("""() => Math.round(
                    document.querySelector('#pname').getBoundingClientRect().bottom)""")
                duplicate = len(errs) > 1 or any(e["top"] < inp_bottom - 2 for e in errs)
                good = len(errs) == 1 and not duplicate
                log(19, "FAIL" if duplicate or len(errs) == 0 else "PASS",
                    f"ошибки под полем Имя: {len(errs)}; " +
                    "; ".join(e["text"] for e in errs[:3]),
                    _snap(page, 19))
            else:
                log(19, "BLOCKED", "страница настроек недоступна", _snap(page, 19))
        except Exception as e:
            log(19, "ERROR", str(e)[:160], _snap(page, 19))

        # ---------- #20: множественные пробелы ----------
        try:
            if _save_invalid(page, "Анна          Мария", "Большой     Камень"):
                texts = [t for t in err_texts(page) if "несколько пробелов" in t.lower()]
                log(20, "PASS" if len(texts) >= 2 else "FAIL",
                    f"ошибки о нескольких пробелах: {len(texts)}; {texts[:2]}",
                    _snap(page, 20))
            else:
                log(20, "BLOCKED", "страница настроек недоступна", _snap(page, 20))
        except Exception as e:
            log(20, "ERROR", str(e)[:160], _snap(page, 20))

        # ---------- #21: множественные дефисы ----------
        try:
            if _save_invalid(page, "Анна ---------Мария", "Гусь----Хрустальный"):
                texts = [t for t in err_texts(page) if "дефисов" in t.lower()]
                log(21, "PASS" if len(texts) >= 2 else "FAIL",
                    f"ошибки о нескольких дефисах: {len(texts)}; {texts[:2]}",
                    _snap(page, 21))
            else:
                log(21, "BLOCKED", "страница настроек недоступна", _snap(page, 21))
        except Exception as e:
            log(21, "ERROR", str(e)[:160], _snap(page, 21))

        # ---------- #22: дефис/апостроф на конце Имени ----------
        try:
            if _save_invalid(page, name="Анна-"):
                errs = _field_errors(page, "Имя")
                specific = any("начинаться или заканчиваться" in e["text"].lower() for e in errs)
                log(22, "PASS" if specific else "FAIL",
                    f"сообщение об Имени: {[e['text'] for e in errs[:2]]}",
                    _snap(page, 22))
            else:
                log(22, "BLOCKED", "страница настроек недоступна", _snap(page, 22))
        except Exception as e:
            log(22, "ERROR", str(e)[:160], _snap(page, 22))

        # ---------- #30: дефис на конце Города ----------
        try:
            if _save_invalid(page, city="Находка-"):
                errs = _field_errors(page, "Город")
                specific = any("начинаться или заканчиваться" in e["text"].lower() for e in errs)
                log(30, "PASS" if specific else "FAIL",
                    f"сообщение о Городе: {[e['text'] for e in errs[:2]]}",
                    _snap(page, 30))
            else:
                log(30, "BLOCKED", "страница настроек недоступна", _snap(page, 30))
        except Exception as e:
            log(30, "ERROR", str(e)[:160], _snap(page, 30))

        # ---------- #38: дубли ошибки загрузки аватара ----------
        try:
            if _settings(page):
                # Уникальное имя: повторная установка того же файла может не
                # вызвать change-событие и дать ложный FAIL.
                fake = Path(TMP) / f"g4_account_fake_{os.getpid()}.png"
                fake.write_text("not an image", encoding="utf-8")
                page.set_input_files("input[name='avatar[]']", str(fake))
                page.click("form.avatar-card button[type=submit]")
                page.wait_for_timeout(600)
                errs = page.evaluate("""() => [...document.querySelectorAll(
                    'form.avatar-card .field-error, form.avatar-card [role=alert]')]
                    .filter(e => e.getBoundingClientRect().width)
                    .map(e => e.textContent.trim().slice(0, 140))""")
                bad = [e for e in errs if "не картинка" in e.lower()]
                log(38, "PASS" if len(bad) == 1 else "FAIL",
                    f"сообщений об ошибке формата аватара: {len(bad)}; {bad[:3]}",
                    _snap(page, 38))
            else:
                log(38, "BLOCKED", "форма аватара недоступна", _snap(page, 38))
        except Exception as e:
            log(38, "ERROR", str(e)[:160], _snap(page, 38))

        # ---------- #39: телефон без +7 ----------
        try:
            if _settings(page):
                # 07.12.2026: карточка телефона на стенде рендерится
                # hidden/inert у всех аккаунтов, видимого триггера «Изменить
                # номер» нет — пробуем раскрыть, иначе сценарий недоступен.
                inp = page.locator(
                    ".phone-verify-card input[name=phone]:visible, "
                    "#pphone2:visible, #pphone:visible")
                if not inp.count():
                    trig = page.locator(
                        "summary:has-text('Изменить номер'):visible, "
                        "button:has-text('Изменить номер'):visible")
                    if trig.count():
                        try:
                            trig.first.click(timeout=3000)
                            page.wait_for_timeout(400)
                        except Exception:
                            pass
                    inp = page.locator(
                        ".phone-verify-card input[name=phone]:visible, "
                        "#pphone2:visible, #pphone:visible")
                if not inp.count():
                    log(39, "BLOCKED",
                        "поле телефона недоступно: .phone-verify-card рендерится "
                        "hidden/inert, видимого триггера «Изменить номер» нет "
                        "(07.12.2026, проверено у authorized/buyer/masha на 1280 и 375); "
                        "30.11 поле #pphone было в форме",
                        _snap(page, 39))
                else:
                    inp.first.fill("9644335338")
                    page.click("form:has(input[name=phone]:visible) button[type=submit]")
                    page.wait_for_timeout(500)
                    errs = [t for t in err_texts(page) if "телефона" in t.lower() and "+7" in t]
                    log(39, "PASS" if errs else "FAIL",
                        f"ошибка валидации телефона: {errs[:2] or 'отсутствует'}",
                        _snap(page, 39))
            else:
                log(39, "BLOCKED", "форма телефона недоступна", _snap(page, 39))
        except Exception as e:
            log(39, "ERROR", str(e)[:160], _snap(page, 39))

        # ---------- #43: повторное подтверждение того же номера ----------
        try:
            if _settings(page):
                card = page.locator(".phone-verify-card")
                card_text = card.inner_text() if card.count() else ""
                # В карточке есть описательный текст «Подтверждённый телефон…» —
                # он не означает, что номер уже подтверждён. Ищем реальное действие.
                if "Изменить номер" in card_text:
                    btn = page.locator("button:has-text('Изменить номер')")
                    if btn.count():
                        btn.first.click()
                        page.wait_for_timeout(300)
                    page.click("form:has(#pphone) button[type=submit]")
                    page.wait_for_timeout(500)
                    repeated = [t for t in err_texts(page) if "уже подтвержден" in t.lower()]
                    log(43, "PASS" if repeated else "FAIL",
                        f"повторное подтверждение: {repeated[:2] or 'блокировки нет'}",
                        _snap(page, 43))
                else:
                    log(43, "BLOCKED",
                        "у аккаунта нет подтверждённого номера; для проверки нужен SMS-код",
                        _snap(page, 43))
            else:
                log(43, "BLOCKED", "форма телефона недоступна", _snap(page, 43))
        except Exception as e:
            log(43, "ERROR", str(e)[:160], _snap(page, 43))

        # ---------- #51 / #63: вёрстка «Баллов» ----------
        layout = None
        try:
            goto(page, POINTS, 600)
            layout = page.evaluate("""() => {
                const card = document.querySelector('.points-balance-card');
                if (!card) return null;
                const cr = card.getBoundingClientRect();
                const texts = [...card.querySelectorAll('*')]
                    .filter(e => e.children.length === 0 && (e.textContent || '').trim());
                const minDelta = texts.length
                    ? Math.min(...texts.map(e => Math.round(e.getBoundingClientRect().left - cr.left)))
                    : 0;
                const rows = [...document.querySelectorAll('.manage-info')].map(e => {
                    const host = e.closest('.catalog-block') || card;
                    return Math.round(e.getBoundingClientRect().left - host.getBoundingClientRect().left);
                });
                return {
                    pad: parseFloat(getComputedStyle(card).paddingLeft) || 0,
                    minDelta: minDelta,
                    rows: rows
                };
            }""")
        except Exception as e:
            layout = None
            log(51, "ERROR", str(e)[:160], _snap(page, 51))
            log(63, "ERROR", str(e)[:160], _snap(page, 63))

        if layout is not None:
            ok_layout = (layout["pad"] >= 8 and layout["minDelta"] >= 8 and
                         bool(layout["rows"]) and min(layout["rows"]) >= 8)
            fact = (f"padding={layout['pad']}px, отступ текста={layout['minDelta']}px, "
                    f"строки={layout['rows']}")
            log(51, "PASS" if ok_layout else "FAIL", fact, _snap(page, 51))
            log(63, "PASS" if ok_layout else "FAIL", fact, _snap(page, 63))

        # ---------- #56: быстрое действие «Разместить объявление» ----------
        try:
            goto(page, OVERVIEW, 600)
            page.click("a.quick-action.is-primary")
            page.wait_for_timeout(600)
            modal = page.evaluate("""() => [...document.querySelectorAll(
                '.post-modal, [role=dialog], .modal')]
                .filter(e => !/cookie/i.test(e.className || '') &&
                             e.getBoundingClientRect().width &&
                             getComputedStyle(e).visibility !== 'hidden')
                .map(e => e.innerText.replace(/\\s+/g, ' ').slice(0, 100))""")
            navigated = "post_form.php" in page.url or "post.php" in page.url
            log(56, "PASS" if navigated and not modal else "FAIL",
                f"URL={page.url}; модальных окон: {len(modal)}; {modal[:1]}",
                _snap(page, 56))
            close = page.locator(".post-modal-close")
            if close.count():
                try:
                    close.first.click(timeout=1500)
                except Exception:
                    pass
        except Exception as e:
            log(56, "ERROR", str(e)[:160], _snap(page, 56))

        # ---------- #109: баллы за полностью заполненную карточку ----------
        try:
            state = _points_state(page)
            if "Полностью заполненная карточка" in state["text"]:
                log(109, "PASS",
                    f"в истории баллов есть начисление; баланс={state['balance']}",
                    _snap(page, 109))
            else:
                before, after = _publish_full_card(page)
                awarded = after["balance"] - before["balance"]
                log(109, "PASS" if awarded >= 15 else "FAIL",
                    f"баланс {before['balance']} → {after['balance']} (+{awarded}); "
                    f"история: {after['text'][-200:]}",
                    _snap(page, 109))
        except Exception as e:
            log(109, "ERROR", str(e)[:160], _snap(page, 109))

        # ---------- #110: баллы за первое размещение ----------
        try:
            state = _points_state(page)
            first = "Первое размещение" in state["text"] and "+30" in state["text"]
            if first:
                log(110, "PASS", "в истории баллов есть «Первое размещение» +30", _snap(page, 110))
            else:
                log(110, "BLOCKED",
                    "нет записи о первом размещении; для проверки нужен новый пользователь",
                    _snap(page, 110))
        except Exception as e:
            log(110, "ERROR", str(e)[:160], _snap(page, 110))

        # ---------- #112: баллы за отданный даром лот ----------
        try:
            state = _points_state(page)
            giveaway = ("+10" in state["text"] and
                        ("Завершённая сделка" in state["text"] or "даром" in state["text"].lower()))
            if giveaway:
                log(112, "PASS", "в истории баллов есть начисление +10", _snap(page, 112))
            else:
                log(112, "BLOCKED",
                    "нет начисления +10; нужна сделка по лоту «Отдам даром»",
                    _snap(page, 112))
        except Exception as e:
            log(112, "ERROR", str(e)[:160], _snap(page, 112))

        # ---------- #123: сводка «Продано / Покупки» ----------
        try:
            goto(page, OVERVIEW, 600)
            cards = page.evaluate("""() => [...document.querySelectorAll('.stat-card')]
                .map(e => e.innerText.replace(/\\s+/g, ' ').trim())""")
            sold = any("ПРОДАНО" in c.upper() for c in cards)
            bought = any("ПОКУПКИ" in c.upper() for c in cards)
            log(123, "PASS" if sold and bought else "FAIL",
                f"карточки сводки: {cards[:8]}", _snap(page, 123))
        except Exception as e:
            log(123, "ERROR", str(e)[:160], _snap(page, 123))

        # ---------- #125: кнопка «Вперед» в Истории ----------
        try:
            goto(page, HISTORY, 600)
            heading = body_text(page, 400).replace("\n", " ")
            fwd = page.locator("main button:has-text('Вперед'), main a:has-text('Вперед')")
            if fwd.count():
                before_url = page.url
                fwd.first.click()
                page.wait_for_timeout(500)
                stayed = page.url == before_url or "account.php?tab=history" in page.url
                log(125, "PASS" if stayed else "FAIL",
                    f"после «Вперед» URL={page.url}", _snap(page, 125))
            else:
                log(125, "BLOCKED",
                    f"кнопки «Вперед» нет (истории меньше 10 записей: {heading[-90:]})",
                    _snap(page, 125))
        except Exception as e:
            log(125, "ERROR", str(e)[:160], _snap(page, 125))

        # ---------- #165: системное окно повторной отправки формы ----------
        try:
            if _settings(page):
                name = val(page, "#pname")
                city = val(page, "#pcity")
                page.fill("#pname", name)
                page.fill("#pcity", city)
                page.click("form:has(#pname) button[type=submit]")
                page.wait_for_timeout(600)
                dialogs = []

                def _on_dialog(d):
                    dialogs.append(d.message[:120])
                    try:
                        d.dismiss()
                    except Exception:
                        pass

                page.on("dialog", _on_dialog)
                try:
                    page.reload(wait_until="domcontentloaded", timeout=15000)
                    page.wait_for_timeout(600)
                finally:
                    try:
                        page.remove_listener("dialog", _on_dialog)
                    except Exception:
                        pass
                log(165, "FAIL" if dialogs else "PASS",
                    f"системные диалоги после перезагрузки: {dialogs or 'нет'}",
                    _snap(page, 165))
            else:
                log(165, "BLOCKED", "форма настроек недоступна", _snap(page, 165))
        except Exception as e:
            log(165, "ERROR", str(e)[:160], _snap(page, 165))

        # ---------- #188 / #189: лимит 100 символов и счётчик ----------
        for num, selector, word in ((188, "#pname", "Имя"), (189, "#pcity", "Город")):
            try:
                if _settings(page):
                    page.fill(selector, "А" * 150 if num == 188 else "Б" * 150)
                    page.wait_for_timeout(200)
                    length = len(page.locator(selector).input_value())
                    counters = page.locator("#char-limit-1, #char-limit-2").all_inner_texts()
                    negative = any("-" in c for c in counters)
                    log(num, "PASS" if length <= 100 and not negative else "FAIL",
                        f"{word}: длина={length}, счётчики={counters}", _snap(page, num))
                else:
                    log(num, "BLOCKED", "форма настроек недоступна", _snap(page, num))
            except Exception as e:
                log(num, "ERROR", str(e)[:160], _snap(page, num))

        # ---------- #198: смена аватара ----------
        try:
            if _settings(page):
                before = page.evaluate("""() => {
                    const o = {
                        setting: document.querySelector('.avatar-card img')?.getAttribute('src') || '',
                        header: document.querySelector('.user-toggle img')?.getAttribute('src') || '',
                        nav: document.querySelector('.user-toggle picture source')?.getAttribute('srcset') || ''
                    };
                    return o;
                }""")
                image = Path(TMP) / "g4_account_new_avatar.jpg"
                Image.new("RGB", (200, 200), (220, 80, 90)).save(image, "JPEG")
                page.set_input_files("input[name='avatar[]']", str(image))
                page.click("form.avatar-card button[type=submit]")
                page.wait_for_timeout(900)
                after = page.evaluate("""() => ({
                    setting: document.querySelector('.avatar-card img')?.getAttribute('src') || '',
                    header: document.querySelector('.user-toggle img')?.getAttribute('src') || '',
                    nav: document.querySelector('.user-toggle picture source')?.getAttribute('srcset') || ''
                })""")
                setting_changed = before["setting"] != after["setting"]
                header_changed = before["header"] != after["header"] or before["nav"] != after["nav"]
                # DEFFECT #198: аватар меняется везде, хотя должен только в настройках
                log(198, "FAIL" if setting_changed and header_changed else "PASS",
                    f"в настройках: {before['setting']} → {after['setting']}; "
                    f"в шапке: {before['header']} → {after['header']}",
                    _snap(page, 198))
            else:
                log(198, "BLOCKED", "форма аватара недоступна", _snap(page, 198))
        except Exception as e:
            log(198, "ERROR", str(e)[:160], _snap(page, 198))

        # ---------- заказы покупателя: #117, #223, #224 ----------
        order_urls = []
        try:
            p = _buyer()
            if p is not None:
                order_urls = _buyer_orders(p)
        except Exception as e:
            log(117, "ERROR", f"не удалось открыть заказы покупателя: {str(e)[:140]}")

        def _find_return_form(p, urls):
            for url in urls:
                goto(p, url, 400)
                # 07.12.2026: в DOM есть скрытый textarea[name=comment]
                # (Playwright находит его раньше видимого) — ищем только видимый.
                if p.locator("textarea[name=comment]:visible").count():
                    return url
                btn = p.locator("text=Вернуть деньги")
                if btn.count():
                    try:
                        btn.first.click(timeout=2000)
                        p.wait_for_timeout(350)
                    except Exception:
                        pass
                    if p.locator("textarea[name=comment]:visible").count():
                        return url
            return None

        return_url = None
        if bp is not None and order_urls:
            try:
                return_url = _find_return_form(bp, order_urls)
            except Exception:
                return_url = None

        # ---------- #223: лимит 400 и повторный ввод ----------
        try:
            if bp is None:
                log(223, "BLOCKED", "нет доступа к заказам покупателя", _snap(page, 223))
            elif not return_url:
                log(223, "BLOCKED",
                    "нет заказа с доступной формой «Вернуть деньги» (ранее проверялось: лимит 400)",
                    _snap(page, 223))
            else:
                goto(bp, return_url, 400)
                btn = bp.locator("text=Вернуть деньги")
                if btn.count() and not bp.locator("textarea[name=comment]:visible").count():
                    btn.first.click()
                    bp.wait_for_timeout(300)
                if not bp.locator("textarea[name=comment]:visible").count():
                    log(223, "BLOCKED",
                        f"форма возврата не открылась: на {return_url} нет видимого "
                        f"textarea[name=comment] (проверено 07.12.2026)",
                        shot(bp, "g4_223"))
                else:
                    ta = bp.locator("textarea[name=comment]:visible").first
                    ta.wait_for(state="visible", timeout=5000)
                    ta.click()
                    ta.type("q" * 400, delay=0)
                    bp.wait_for_timeout(150)
                    n400 = len(ta.input_value())
                    ta.press("z")
                    bp.wait_for_timeout(150)
                    n401 = len(ta.input_value())
                    selection = bp.evaluate("() => (window.getSelection() || {}).toString ? window.getSelection().toString() : ''")
                    log(223, "PASS" if n400 == 400 and n401 == 400 and not selection else "FAIL",
                        f"символов после 400: {n400} → {n401}; выделение: {selection[:30]!r}",
                        shot(bp, "g4_223"))
        except Exception as e:
            log(223, "ERROR", str(e)[:160], _snap(page, 223))

        # ---------- #224: счётчик под полем, а не под кнопкой ----------
        try:
            if bp is None:
                log(224, "BLOCKED", "нет доступа к заказам покупателя", _snap(page, 224))
            elif not return_url:
                log(224, "BLOCKED",
                    "нет заказа с доступной формой «Вернуть деньги» (ранее проверялось: счётчик под полем)",
                    _snap(page, 224))
            else:
                goto(bp, return_url, 400)
                btn = bp.locator("text=Вернуть деньги")
                if btn.count() and not bp.locator("textarea[name=comment]:visible").count():
                    btn.first.click()
                    bp.wait_for_timeout(300)
                if not bp.locator("textarea[name=comment]:visible").count():
                    log(224, "BLOCKED",
                        f"форма возврата не открылась: на {return_url} нет видимого "
                        f"textarea[name=comment] (проверено 07.12.2026)",
                        shot(bp, "g4_224"))
                else:
                    ta = bp.locator("textarea[name=comment]:visible").first
                    ta.wait_for(state="visible", timeout=5000)
                    ta.click()
                    ta.type("x" * 300, delay=0)
                    bp.wait_for_timeout(150)
                    info = bp.evaluate("""() => {
                    const t = document.querySelector('textarea[name=comment]');
                    const c = document.getElementById('char-limit-1');
                    const submit = [...document.querySelectorAll('button')]
                        .find(b => /Запросить возврат/.test(b.innerText));
                    if (!t || !c || !submit) return null;
                    const afterField = !!(c.compareDocumentPosition(t) & Node.DOCUMENT_POSITION_PRECEDING);
                    return {
                        text: c.textContent.trim().slice(0, 80),
                        yCounter: Math.round(c.getBoundingClientRect().top),
                        yButton: Math.round(submit.getBoundingClientRect().top),
                        yFieldBottom: Math.round(t.getBoundingClientRect().bottom),
                        afterField: afterField
                    };
                }""")
                    if not info:
                        log(224, "BLOCKED", "счётчик или кнопка возврата не найдены", shot(bp, "g4_224"))
                    else:
                        # Суть дефекта — ПОЗИЦИЯ счётчика (под полем, а не под
                        # кнопкой). Текст бывает «Осталось: N из 400» без слова
                        # «символов» — не требуем его.
                        is_counter = bool(info["text"].strip())
                        good = (is_counter and info["afterField"]
                                and info["yCounter"] >= info["yFieldBottom"] - 2
                                and info["yCounter"] < info["yButton"])
                        log(224, "PASS" if good else "FAIL",
                            f"счётчик: '{info['text']}', под полем={info['afterField']}, "
                            f"y: поле {info['yFieldBottom']} / счётчик {info['yCounter']} / кнопка {info['yButton']}",
                            shot(bp, "g4_224"))
        except Exception as e:
            log(224, "ERROR", str(e)[:160], _snap(page, 224))

        # ---------- #117: длинный текст возврата выходит за блок ----------
        try:
            checked = False
            if bp is not None:
                for url in order_urls:
                    goto(bp, url, 400)
                    note = bp.locator(".order-refund-note")
                    if note.count() and len(note.first.inner_text().strip()) > 200:
                        m = note.first.evaluate("""e => ({
                            len: e.innerText.trim().length,
                            scroll: e.scrollWidth,
                            client: e.clientWidth,
                            wrap: getComputedStyle(e).overflowWrap,
                            text: e.innerText.trim().slice(0, 60)
                        })""")
                        overflow = m["scroll"] > m["client"] + 2
                        log(117, "FAIL" if overflow else "PASS",
                            f"длина={m['len']}, scrollWidth={m['scroll']}, clientWidth={m['client']}, wrap={m['wrap']}",
                            shot(bp, "g4_117"))
                        checked = True
                        break
            if not checked:
                log(117, "BLOCKED",
                    "нет заказа с длинным текстом запроса возврата (или форма возврата недоступна)",
                    _snap(page, 117))
        except Exception as e:
            log(117, "ERROR", str(e)[:160], _snap(page, 117))

    finally:
        try:
            if bctx is not None:
                bctx.close()
        except Exception:
            pass
