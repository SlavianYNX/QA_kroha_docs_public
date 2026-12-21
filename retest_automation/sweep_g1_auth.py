#!/usr/bin/env python3
"""Группа 1: автоматические проверки дефектов регистрации/входа.

Вердикты:
  PASS    — дефект НЕ воспроизводится, поведение корректно;
  FAIL    — дефект воспроизводится;
  BLOCKED — проверить автоматически нельзя (нет нужного состояния/элемента);
  ERROR   — проверка упала по исключению.

Каждая проверка изолирована: исключение в одной не прерывает остальные.
Регистрация используется только с уникальными throwaway-адресами.
"""
import random
import re
import time

from sweep_utils import goto, login, open_post, err_texts, shot, body_text, val, has, CFG

FORM = "form:has(input[name=password2])"
TRANSPARENT = ("rgba(0, 0, 0, 0)", "transparent")
_RATE_LIMITED = False


# ---------------------------------------------------------------------------
# мелкие помощники
# ---------------------------------------------------------------------------
def _uniq(prefix):
    """Уникальный одноразовый адрес для регистрации."""
    return "g1%s%d%d@kroha.test" % (prefix, int(time.time() * 1000) % 100000000,
                                    random.randint(10, 99))


def _report(page, log, num, verdict, fact, snap=False):
    s = shot(page, "g1_%03d" % num) if snap else ""
    log(num, verdict, fact, s)


def _safe(num, func, page, log):
    try:
        func(page, log)
    except Exception as exc:
        _report(page, log, num, "ERROR",
                "Исключение %s: %s" % (type(exc).__name__, str(exc)[:180]), True)


def _visible_field_error(page, name):
    """Текст ошибки под конкретным полем формы регистрации."""
    return page.evaluate("""(name) => {
        const i = document.querySelector('input[name="' + name + '"]');
        if (!i) return '';
        const row = i.closest('.form-row') || i.parentElement || i;
        const e = row.querySelector('.field-error, .error, [role=alert]');
        if (!e) return '';
        const r = e.getBoundingClientRect();
        return (r.width && r.height) ? e.innerText.trim().slice(0, 200) : '';
    }""", name)


def _char_counters(page):
    return page.evaluate("""() => [...document.querySelectorAll('.char-limit')]
        .filter(e => e.getBoundingClientRect().width)
        .map(e => e.innerText.trim())""")


def _has_negative(counters):
    return any(re.search(r"-\s*\d", c) for c in counters)


def _ensure_register(page):
    """Открыть анонимную форму регистрации (сбросить сессию при автологине)."""
    goto(page, CFG["register_url"], 400)
    if page.locator("%s:visible" % FORM).count() == 0:
        try:
            page.context.clear_cookies()
        except Exception:
            pass
        goto(page, CFG["register_url"], 400)
    return page.locator("%s:visible" % FORM).count() > 0


def _logout(page):
    try:
        page.context.clear_cookies()
    except Exception:
        pass


def _fill_registration(page, name, email, city, password):
    page.fill("%s input[name=name]" % FORM, name)
    page.fill("%s input[name=email]" % FORM, email)
    page.fill("%s input[name=city]" % FORM, city)
    page.fill("%s input[name=password]" % FORM, password)
    page.fill("%s input[name=password2]" % FORM, password)
    agree = page.locator("%s input[name=agree]:visible" % FORM)
    if agree.count():
        agree.first.check()


def _submit_register(page):
    page.click("%s button[type=submit]" % FORM)
    page.wait_for_timeout(1200)


def _is_rate_limited(page):
    """Индикатор квоты регистрации — только по ВИДИМОМУ тексту.

    В HTML страницы есть скрытые блоки с текстом «Слишком много
    регистраций» (модалка), их нельзя путать с реальной квотой.
    """
    try:
        return page.evaluate("""() => {
            const sels = ['.field-error', '.alert', '.error', '[role=alert]'];
            for (const s of sels) {
                for (const e of document.querySelectorAll(s)) {
                    const r = e.getBoundingClientRect();
                    if (!r.width || !r.height) continue;
                    const t = e.innerText || '';
                    if (t.includes('Слишком много регистраций')
                        || t.includes('Слишком много попыток')) return true;
                }
            }
            return false;
        }""")
    except Exception:
        return "Слишком много регистраций" in body_text(page, 1500)


def _keep_confirmed_verdict(num):
    """Если по дефекту уже есть подтверждённый вердикт (PASS/FAIL),
    не перезаписывать его из-за квоты регистрации на стенде."""
    try:
        import json
        from pathlib import Path
        p = Path(__file__).resolve().parent / "results" / "sweep_results.json"
        rec = json.loads(p.read_text(encoding="utf-8")).get(str(num)) or {}
        return rec.get("verdict") in ("PASS", "FAIL"), rec.get("verdict", "")
    except Exception:
        return False, ""


def _submit_validation(page, field):
    """Отправить форму; вернуть (ошибка поля, форма видна, лимит регистраций).

    Ошибка валидации приходит с серверным редиректом (POST -> 303 -> register.php),
    на моргающей сети это дольше прежних 1200 мс — опрашиваем до 6 с.
    """
    global _RATE_LIMITED
    if _RATE_LIMITED:
        return "", page.locator("%s:visible" % FORM).count() > 0, True
    _submit_register(page)
    limited = _is_rate_limited(page)
    err = _visible_field_error(page, field)
    deadline = time.time() + 6.0
    while not err and not limited and time.time() < deadline:
        page.wait_for_timeout(500)
        try:
            limited = _is_rate_limited(page)
            err = _visible_field_error(page, field)
        except Exception:
            # идёт навигация (POST -> redirect) — контекст пересоздаётся
            pass
    if limited:
        _RATE_LIMITED = True
    still = page.locator("%s:visible" % FORM).count() > 0
    return err, still, limited


def _open_login_modal(page):
    """Открыть модалку входа с главной (десктопный вариант)."""
    page.set_viewport_size({"width": 1280, "height": 900})
    goto(page, CFG["base_url"], 500)
    trigger = page.locator('a.nav-auth:visible, .bottom-nav-item:has-text("Войти"):visible')
    if trigger.count() == 0:
        return False
    trigger.first.click(timeout=5000)
    page.wait_for_timeout(500)
    modal = page.locator("#loginModal")
    return bool(modal.count() and modal.first.is_visible())


def _eye_geometry(page, pw_selector):
    """Координаты конца видимого пароля и иконки «Глаз»."""
    return page.evaluate("""(sel) => {
        const inp = document.querySelector(sel);
        const eye = document.querySelector('.pass-toggle');
        if (!inp || !eye) return null;
        const ir = inp.getBoundingClientRect(), er = eye.getBoundingClientRect();
        if (!ir.width || !er.width) return null;
        const cs = getComputedStyle(inp);
        const ctx = document.createElement('canvas').getContext('2d');
        ctx.font = cs.font;
        const width = ctx.measureText('\\u2022'.repeat(inp.value.length)).width;
        const caret = Math.max(0, width - inp.scrollLeft);
        const lastRight = ir.left + parseFloat(cs.borderLeftWidth || 0)
                        + parseFloat(cs.paddingLeft || 0) + caret;
        return {
            len: inp.value.length,
            caret_right: Math.round(lastRight),
            eye_left: Math.round(er.left),
            input_right: Math.round(ir.right),
            pad_right: cs.paddingRight,
            overlap: lastRight > er.left
        };
    }""", pw_selector)


# ---------------------------------------------------------------------------
# проверки валидации с отправкой формы (только throwaway-адреса)
# ---------------------------------------------------------------------------
def check_001(page, log):
    num = 1
    if not _ensure_register(page):
        _report(page, log, num, "BLOCKED", "Форма регистрации недоступна")
        return
    _fill_registration(page, "№;%;%:??*?***(((", _uniq("spec"), "Москва", "Retest123!")
    err, still, limited = _submit_validation(page, "name")
    _logout(page)
    if limited:
        _report(page, log, num, "BLOCKED", "Стенд ограничил регистрации с этого адреса")
        return
    ok = bool(err) and still
    _report(page, log, num, "PASS" if ok else "FAIL",
            "Спецсимволы в «Имени»: ошибка=%r, форма осталась=%s" % (err, still), not ok)


def check_003(page, log):
    num = 3
    if not _ensure_register(page):
        _report(page, log, num, "BLOCKED", "Форма регистрации недоступна")
        return
    _fill_registration(page, "126789906436", _uniq("digits"), "Москва", "Retest123!")
    err, still, limited = _submit_validation(page, "name")
    _logout(page)
    if limited:
        _report(page, log, num, "BLOCKED", "Стенд ограничил регистрации с этого адреса")
        return
    ok = bool(err) and still
    _report(page, log, num, "PASS" if ok else "FAIL",
            "Цифры в «Имени»: ошибка=%r, форма осталась=%s" % (err, still), not ok)


def check_004(page, log):
    num = 4
    if not _ensure_register(page):
        _report(page, log, num, "BLOCKED", "Форма регистрации недоступна")
        return
    _fill_registration(page, "Yulia", _uniq("latin"), "Москва", "Retest123!")
    err, still, limited = _submit_validation(page, "name")
    _logout(page)
    if limited:
        _report(page, log, num, "BLOCKED", "Стенд ограничил регистрации с этого адреса")
        return
    ok = bool(err) and still
    _report(page, log, num, "PASS" if ok else "FAIL",
            "Латиница в «Имени»: ошибка=%r, форма осталась=%s (регистрация=%s)"
            % (err, still, not still), not ok)


def check_006(page, log):
    num = 6
    if not _ensure_register(page):
        _report(page, log, num, "BLOCKED", "Форма регистрации недоступна")
        return
    _fill_registration(page, "Иван", _uniq("city"), "№34прghfdsdsass", "Retest123!")
    err, still, limited = _submit_validation(page, "city")
    _logout(page)
    if limited:
        _report(page, log, num, "BLOCKED", "Стенд ограничил регистрации с этого адреса")
        return
    ok = bool(err) and still
    _report(page, log, num, "PASS" if ok else "FAIL",
            "Некорректный «Город»: ошибка=%r, форма осталась=%s" % (err, still), not ok)


def check_013(page, log):
    num = 13
    if not _ensure_register(page):
        _report(page, log, num, "BLOCKED", "Форма регистрации недоступна")
        return
    _fill_registration(page, "Иван", _uniq("weak"), "Москва", "tttttttt")
    err, still, limited = _submit_validation(page, "password")
    text = body_text(page, 4000)
    hints = all(x in text for x in ("От 8 до 64", "Строчная", "Заглавная",
                                    "Цифра", "Спецсимвол"))
    _logout(page)
    if limited:
        keep, old = _keep_confirmed_verdict(num)
        if keep:
            # квота auth_throttle — проблема окружения, не дефекта:
            # подтверждённый вердикт сохраняем, запись не перезаписываем
            print("#13: квота регистрации, вердикт %s сохранён" % old)
            return
        _report(page, log, num, "BLOCKED",
                "Стенд ограничил регистрации с этого адреса; подсказки требований=%s" % hints)
        return
    ok = bool(err) and still and hints
    if not ok:
        # отладка: почему не поймана ошибка/квота
        try:
            dbg = page.evaluate("""() => ({
                url: location.href,
                alerts: [...document.querySelectorAll('.alert, [role=alert]')]
                    .filter(e => e.getBoundingClientRect().width)
                    .map(e => (e.innerText || '').trim().slice(0, 120))
            })""")
        except Exception as e:
            dbg = {"err": str(e)[:120]}
        print("#13 debug:", dbg)
    _report(page, log, num, "PASS" if ok else "FAIL",
            "Пароль 'tttttttt': ошибка=%r, форма осталась=%s, подсказки=%s"
            % (err, still, hints), not ok)


# ---------------------------------------------------------------------------
# лимиты и счётчики (без отправки формы)
# ---------------------------------------------------------------------------
def check_005(page, log):
    num = 5
    if not _ensure_register(page):
        _report(page, log, num, "BLOCKED", "Форма регистрации недоступна")
        return
    domain = ".".join(["j" * 63, "k" * 63, "l" * 63, "m" * 63])  # 255
    addr = "g" * 64 + "@" + domain                                  # 320
    sel = "%s input[name=email]" % FORM
    page.fill(sel, addr)
    fill_len = page.eval_on_selector(sel, "e => e.value.length")
    page.fill(sel, "")
    page.type(sel, addr, delay=0)
    page.wait_for_timeout(150)
    typed_len = page.eval_on_selector(sel, "e => e.value.length")
    counters = _char_counters(page)
    ok = typed_len == len(addr) and not any("254" in c for c in counters)
    _report(page, log, num, "PASS" if ok else "FAIL",
            "Email 320 символов не принимается: после вставки=%d, после ввода=%d, "
            "счётчики=%s" % (fill_len, typed_len, counters), not ok)


def check_055(page, log):
    num = 55
    if not _ensure_register(page):
        _report(page, log, num, "BLOCKED", "Форма регистрации недоступна")
        return
    addr = "e" * 64 + "@" + ".".join(["g" * 63, "h" * 63, "i" * 62])  # 255
    sel = "%s input[name=email]" % FORM
    page.type(sel, addr, delay=0)
    page.wait_for_timeout(150)
    length = page.eval_on_selector(sel, "e => e.value.length")
    counters = _char_counters(page)
    err = _visible_field_error(page, "email")
    ok = (length == 254 and any("254" in c for c in counters)
          and not err and not _has_negative(counters))
    _report(page, log, num, "PASS" if ok else "FAIL",
            "Email 255 символов: в поле=%d, счётчики=%s, ошибка=%r"
            % (length, counters, err), not ok)


def check_156(page, log):
    num = 156
    if not _ensure_register(page):
        _report(page, log, num, "BLOCKED", "Форма регистрации недоступна")
        return
    sel = "%s input[name=name]" % FORM
    page.type(sel, "А" * 120, delay=0)
    page.wait_for_timeout(120)
    length = page.eval_on_selector(sel, "e => e.value.length")
    counters = _char_counters(page)
    ok = length == 100 and not _has_negative(counters) and any("100" in c for c in counters)
    _report(page, log, num, "PASS" if ok else "FAIL",
            "«Имя» 120 символов: в поле=%d, счётчики=%s" % (length, counters), not ok)


def check_159(page, log):
    num = 159
    if not _ensure_register(page):
        _report(page, log, num, "BLOCKED", "Форма регистрации недоступна")
        return
    sel = "%s input[name=email]" % FORM
    page.type(sel, "a" * 300, delay=0)
    page.wait_for_timeout(120)
    length = page.eval_on_selector(sel, "e => e.value.length")
    counters = _char_counters(page)
    ok = length == 254 and not _has_negative(counters) and any("254" in c for c in counters)
    _report(page, log, num, "PASS" if ok else "FAIL",
            "Email 300 символов: в поле=%d, счётчики=%s" % (length, counters), not ok)


def check_168(page, log):
    num = 168
    if not _ensure_register(page):
        _report(page, log, num, "BLOCKED", "Форма регистрации недоступна")
        return
    sel = "%s input[name=city]" % FORM
    page.type(sel, "А" * 120, delay=0)
    page.wait_for_timeout(120)
    length = page.eval_on_selector(sel, "e => e.value.length")
    counters = _char_counters(page)
    ok = length == 100 and not _has_negative(counters) and any("100" in c for c in counters)
    _report(page, log, num, "PASS" if ok else "FAIL",
            "«Город» 120 символов: в поле=%d, счётчики=%s" % (length, counters), not ok)


# ---------------------------------------------------------------------------
# модалки: клик вне и выделение текста
# ---------------------------------------------------------------------------
def check_002(page, log):
    num = 2
    if not _open_login_modal(page):
        _report(page, log, num, "BLOCKED", "Модалка входа не открылась")
        return
    modal = page.locator("#loginModal").first
    page.mouse.click(3, 3)
    page.wait_for_timeout(350)
    login_stays = modal.is_visible()

    reg_modal_checked = False
    reg_stays = True
    sw = page.locator("button.auth-switch:visible")
    if sw.count():
        sw.first.click(timeout=5000)
        page.wait_for_timeout(450)
        reg = page.locator('dialog[open]:has(input[name=password2]), '
                           '#loginModal:visible:has(input[name=password2])')
        if reg.count():
            reg_modal_checked = True
            page.mouse.click(3, 3)
            page.wait_for_timeout(350)
            reg_stays = reg.first.is_visible()

    ok = login_stays and reg_stays
    state = ("есть, остаётся=%s" % reg_stays) if reg_modal_checked else "отсутствует (отдельная страница)"
    _report(page, log, num, "PASS" if ok else "FAIL",
            "Клик вне модалки входа: открыта=%s; модалка регистрации: %s"
            % (login_stays, state), not ok)


def check_031(page, log):
    num = 31
    if not _open_login_modal(page):
        _report(page, log, num, "BLOCKED", "Модалка входа не открылась")
        return
    modal = page.locator("#loginModal").first
    email = page.locator("#loginModal input[name=email]:visible").first
    if email.count() == 0:
        _report(page, log, num, "BLOCKED", "Поле Email в модалке не найдено")
        return
    text = "abcdefghijklmnop"
    email.fill(text)
    box = email.bounding_box()
    y = box["y"] + box["height"] / 2
    page.mouse.move(box["x"] + 6, y)
    page.mouse.down()
    page.mouse.move(box["x"] + box["width"] - 8, y, steps=10)
    page.mouse.move(3, 3, steps=10)
    page.mouse.up()
    page.wait_for_timeout(350)
    stays = modal.is_visible()
    preserved = email.input_value() == text
    ok = stays and preserved
    _report(page, log, num, "PASS" if ok else "FAIL",
            "Выделение Email с уходом курсора за окно: модалка открыта=%s, текст сохранён=%s"
            % (stays, preserved), not ok)


def check_044(page, log):
    num = 44
    if not _open_login_modal(page):
        _report(page, log, num, "BLOCKED", "Модалка входа не открылась")
        return
    sw = page.locator("button.auth-switch:visible")
    if sw.count():
        sw.first.click(timeout=5000)
        page.wait_for_timeout(450)
    reg = page.locator('dialog[open]:has(input[name=password2]), '
                       '#loginModal:visible:has(input[name=password2])')
    if reg.count() == 0:
        _report(page, log, num, "BLOCKED",
                "Регистрация открывается отдельной страницей, модалки регистрации нет — "
                "проверить выделение в модальном окне невозможно")
        return
    pw = reg.locator("input[name=password]:visible").first
    if pw.count() == 0:
        _report(page, log, num, "BLOCKED", "Поле пароля в модалке регистрации не найдено")
        return
    text = "Retest123!"
    pw.fill(text)
    box = pw.bounding_box()
    y = box["y"] + box["height"] / 2
    page.mouse.move(box["x"] + 6, y)
    page.mouse.down()
    page.mouse.move(box["x"] + box["width"] - 8, y, steps=10)
    page.mouse.move(3, 3, steps=10)
    page.mouse.up()
    page.wait_for_timeout(350)
    stays = reg.first.is_visible()
    preserved = pw.input_value() == text
    ok = stays and preserved
    _report(page, log, num, "PASS" if ok else "FAIL",
            "Выделение пароля в модалке регистрации: открыта=%s, текст сохранён=%s"
            % (stays, preserved), not ok)


# ---------------------------------------------------------------------------
# лимит и выделение при достижении лимита
# ---------------------------------------------------------------------------
def check_208(page, log):
    num = 208
    page.set_viewport_size({"width": 390, "height": 844})
    goto(page, CFG["login_url"], 450)
    sel = "input[name=email]:visible"
    page.fill(sel, "a" * 254)
    page.press(sel, "b")
    page.press(sel, "c")
    page.wait_for_timeout(120)
    state = page.eval_on_selector(sel,
        "e => ({len: e.value.length, s: e.selectionStart, en: e.selectionEnd})")
    counters = _char_counters(page)
    ok = (state["len"] == 254 and state["s"] == state["en"]
          and any("254" in c for c in counters))
    _report(page, log, num, "PASS" if ok else "FAIL",
            "Email в окне входа после 255/256 символов: %s, счётчики=%s"
            % (state, counters), not ok)


def check_212(page, log):
    num = 212
    if not _ensure_register(page):
        _report(page, log, num, "BLOCKED", "Форма регистрации недоступна")
        return
    details = []
    ok = True
    for name, limit in (("name", 100), ("email", 254), ("city", 100)):
        sel = "%s input[name=%s]" % (FORM, name)
        page.fill(sel, "X" * limit)
        page.press(sel, "Y")
        page.press(sel, "Z")
        page.wait_for_timeout(100)
        state = page.eval_on_selector(sel,
            "e => ({len: e.value.length, s: e.selectionStart, en: e.selectionEnd})")
        counters = [c for c in _char_counters(page) if str(limit) in c]
        good = (state["len"] == limit and state["s"] == state["en"]
                and bool(counters) and not _has_negative(counters))
        ok = ok and good
        details.append("%s=%s/%s" % (name, state["len"],
                                     "без выделения" if state["s"] == state["en"] else "ВЫДЕЛЕНИЕ"))
    _report(page, log, num, "PASS" if ok else "FAIL",
            "Лимиты регистрации: %s" % "; ".join(details), not ok)


# ---------------------------------------------------------------------------
# «Глаз»: пересечение длинным паролем и прозрачность фона
# ---------------------------------------------------------------------------
def check_209(page, log):
    num = 209
    page.set_viewport_size({"width": 1280, "height": 900})
    goto(page, CFG["login_url"], 450)
    sel = "input[name=password]:visible"
    page.fill(sel, "A" * 64)
    page.wait_for_timeout(100)
    g = _eye_geometry(page, "input[name=password]")
    pw_type = page.eval_on_selector(sel, "e => e.type")
    ok = bool(g) and not g["overlap"] and g["caret_right"] <= g["eye_left"] and pw_type == "password"
    fact = ("Геометрия входа: конец пароля=%s, глаз=%s, padding=%s, тип=%s"
            % (g and g["caret_right"], g and g["eye_left"], g and g["pad_right"], pw_type)) if g else "Элементы не найдены"
    _report(page, log, num, "PASS" if ok else "FAIL", fact, not ok)


def check_213(page, log):
    num = 213
    if not _ensure_register(page):
        _report(page, log, num, "BLOCKED", "Форма регистрации недоступна")
        return
    sel = "%s input[name=password]" % FORM
    page.fill(sel, "A" * 64)
    page.wait_for_timeout(100)
    g = _eye_geometry(page, "input[name=password]")
    pw_type = page.eval_on_selector(sel, "e => e.type")
    ok = bool(g) and not g["overlap"] and g["caret_right"] <= g["eye_left"] and pw_type == "password"
    fact = ("Геометрия регистрации: конец пароля=%s, глаз=%s, padding=%s, тип=%s"
            % (g and g["caret_right"], g and g["eye_left"], g and g["pad_right"], pw_type)) if g else "Элементы не найдены"
    _report(page, log, num, "PASS" if ok else "FAIL", fact, not ok)


def _eye_transparency(page, log, num, url):
    page.set_viewport_size({"width": 390, "height": 844})
    goto(page, url, 450)
    sel = "input[name=password]:visible"
    page.fill(sel, "TestPass123!")
    page.focus(sel)
    page.mouse.move(2, 2)
    page.wait_for_timeout(180)
    eye = page.locator(".pass-toggle:visible").first
    if eye.count() == 0:
        _report(page, log, num, "BLOCKED", "Иконка «Глаз» не найдена")
        return
    before = eye.evaluate("e => getComputedStyle(e).backgroundColor")
    eye.evaluate("e => e.click()")
    page.wait_for_timeout(250)
    page.mouse.move(2, 2)
    page.wait_for_timeout(100)
    after = eye.evaluate("e => getComputedStyle(e).backgroundColor")
    pw_type = page.eval_on_selector(sel, "e => e.type")
    ok = before in TRANSPARENT and after in TRANSPARENT and pw_type == "text"
    _report(page, log, num, "PASS" if ok else "FAIL",
            "Фон «Глаза»: до клика=%s, после=%s, тип пароля=%s"
            % (before, after, pw_type), not ok)


def check_214(page, log):
    _eye_transparency(page, log, 214, CFG["login_url"])


def check_215(page, log):
    _eye_transparency(page, log, 215, CFG["register_url"])


# ---------------------------------------------------------------------------
# точка входа
# ---------------------------------------------------------------------------
def run(page, log):
    global _RATE_LIMITED
    _RATE_LIMITED = False
    checks = (
        (1, check_001), (2, check_002), (3, check_003), (4, check_004),
        (5, check_005), (6, check_006), (13, check_013), (31, check_031),
        (44, check_044), (55, check_055), (156, check_156), (159, check_159),
        (168, check_168), (208, check_208), (209, check_209), (212, check_212),
        (213, check_213), (214, check_214), (215, check_215),
    )
    for num, func in checks:
        _safe(num, func, page, log)
    try:
        page.set_viewport_size({"width": 1280, "height": 900})
    except Exception:
        pass


if __name__ == "__main__":
    from sweep_utils import launch
    pw, browser = launch()
    context = browser.new_context(viewport={"width": 1280, "height": 900})
    p = context.new_page()
    p.set_default_timeout(10000)
    try:
        run(p, print)
    finally:
        browser.close()
        pw.stop()
