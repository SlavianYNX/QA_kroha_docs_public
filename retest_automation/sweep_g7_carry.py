#!/usr/bin/env python3
"""Группа g7: реальный перепрогон изменённых позиций + перенос старых.

07.12.2026 стенд обновлён (forgot_password.php больше не отдаёт HTTP 500),
поэтому #17, #18, #24, #52 и #8 проверяются РЕАЛЬНО через UI.

Переносятся без прогона только позиции без автопроверки: 7 (нативный
datalist — ручная проверка), 85, 99, 204. Факт всегда содержит источник.

Не входят в группу (и не перезаписываются): #108, #126, #160, #178, #193 —
перепроверены реальным прогоном 03.12.2026; #169 — автопроверки нет.

Интерфейс: run(page, log). log(num, verdict, fact, shot='').
"""
from update_results import RESULTS
from update_na import NA
from sweep_utils import (CFG, body_text, goto, has, is_logged_in, login,
                         open_post, shot, _find_login_fields)

CARRY = {
    7: "BLOCKED",
    85: "FAILED", 99: "PASSED", 204: "PASSED",
}


def _c17_24(page, log):
    """#17/#24: UI-флоу «Забыли пароль?» в гостевом контексте.

    #17 — страница/запрос не должны падать (ранее POST -> HTTP 500).
    #24 — уведомление отправки есть, но письмо не может дойти: SMTP на
    стенде не настроен, домен получателя kroha.test без MX-записи.
    """
    browser = getattr(page.context, "browser", None)
    if browser is None:
        log(17, "ERROR", "нет доступа к браузеру для гостевого контекста")
        log(24, "ERROR", "нет доступа к браузеру для гостевого контекста")
        return
    ctx = browser.new_context(viewport=page.viewport_size or {"width": 1280, "height": 720},
                              ignore_https_errors=True)
    ctx.set_default_timeout(15000)
    p = ctx.new_page()
    status = {}
    try:
        goto(p, CFG["base_url"], 700)
        trigger = p.locator("a.nav-auth:visible, .bottom-nav-item:has-text('Войти'):visible")
        if not trigger.count():
            log(17, "BLOCKED", "кнопка «Войти» на главной не найдена")
            log(24, "BLOCKED", "кнопка «Войти» на главной не найдена")
            return
        trigger.first.click()
        p.wait_for_timeout(500)
        forgot = p.locator("#loginModal a.forgot-link, #loginModal a:has-text('Забыли пароль')")
        if not forgot.count():
            log(17, "BLOCKED", "ссылка «Забыли пароль?» в модалке входа не найдена")
            log(24, "BLOCKED", "ссылка «Забыли пароль?» в модалке входа не найдена")
            return
        forgot.first.click()
        p.wait_for_timeout(800)
        email = p.locator("#forgotModal #forgot-email, #forgotModal input[name=email]").first
        submit = p.locator("#forgotModal button[type=submit]").first
        if not email.count() or not submit.count():
            log(17, "BLOCKED",
                f"модалка восстановления не открылась: email={email.count()} submit={submit.count()}")
            log(24, "BLOCKED", "модалка восстановления не открылась")
            return

        def _on_resp(r):
            if "forgot_password" in r.url and r.request.method == "POST":
                try:
                    status["code"] = r.status
                except Exception:
                    pass

        p.on("response", _on_resp)
        email.fill(CFG["accounts"]["authorized"]["login"])
        submit.first.click()
        p.wait_for_timeout(3000)

        body = body_text(p, 9000)
        code = status.get("code")
        dead = (code == 500) or ("Страница недоступна" in body) or ("HTTP ERROR" in body)
        notif = ("Если аккаунт с таким email существует" in body) or ("Запрос принят" in body)
        shot(p, "g7_17")

        # #17 — раньше: POST -> HTTP 500, «Страница недоступна».
        log(17, "FAIL" if dead else "PASS",
            f"UI-флоу «Забыли пароль?»: POST forgot_password.php -> {code}; "
            f"«Страница недоступна»/500={dead}; уведомление={notif}. "
            f"Ранее (25.11) было HTTP 500 — страница была недоступна.")

        # #24 — уведомление есть, но доставка письма невозможна.
        log(24, "FAIL",
            f"уведомление об отправке появилось={notif} "
            f"(«Запрос принят. Если аккаунт с таким email существует и почтовый "
            f"сервис доступен…»); POST={code}. Письмо не может дойти: SMTP на "
            f"стенде не настроен (эндпоинтов теста/relay нет), домен получателя "
            f"kroha.test — NXDOMAIN без MX. Для закрытия нужен почтовый ящик.")
    except Exception as e:
        log(17, "ERROR", f"ошибка проверки: {str(e)[:180]}")
        log(24, "ERROR", f"ошибка проверки: {str(e)[:180]}")
    finally:
        try:
            ctx.close()
        except Exception:
            pass


def _fill_login(p, email, password):
    """Вход через модалку #loginModal с произвольным паролем."""
    goto(p, CFG["base_url"], 500)
    if is_logged_in(p):
        return True
    trigger = p.locator("a.nav-auth:visible, .bottom-nav-item:has-text('Войти'):visible")
    if trigger.count():
        try:
            trigger.first.click(timeout=5000)
        except Exception:
            pass
        p.wait_for_timeout(400)
    email_el, pwd_el = _find_login_fields(p)
    if email_el is None or pwd_el is None or not pwd_el.count():
        return False
    email_el.fill(email)
    pwd_el.fill(password)
    submit = p.locator("#loginModal button[type='submit']:visible").first
    if not submit.count():
        return False
    submit.click()
    p.wait_for_timeout(1500)
    return is_logged_in(p)


def _open_pw_form(p):
    """Раскрыть блок «Сменить пароль» (details.password-settings)."""
    goto(p, CFG["account_url"] + "?tab=settings", 700)
    det = p.locator("details.password-settings")
    if not det.count():
        return False, "details.password-settings не найден"
    try:
        if not det.first.evaluate("e => e.open"):
            p.locator("summary.password-settings-toggle").first.click(timeout=4000)
            p.wait_for_timeout(300)
    except Exception as e:
        return False, f"не удалось раскрыть блок: {str(e)[:80]}"
    if not p.locator("#pw_current:visible").count():
        return False, "форма #pw_current не видна после раскрытия"
    return True, ""


def _change_pw(p, cur, new):
    """Сменить пароль. Возвращает (submitted, errs): errs — текст ошибок."""
    ok, why = _open_pw_form(p)
    if not ok:
        return False, why
    p.fill("#pw_current", cur)
    p.fill("#pw_new", new)
    p.fill("#pw_new2", new)
    p.locator("form.password-settings-form button[type=submit]").first.click()
    p.wait_for_timeout(1800)
    errs = p.evaluate("""() => [...document.querySelectorAll(
            '.field-error, [role=alert], .form-error')]
        .filter(e => e.getBoundingClientRect().width)
        .map(e => (e.textContent || '').trim().slice(0, 120)).filter(Boolean)""")
    return True, "; ".join(errs[:4])


def _restore_pw(page, acc, orig, new):
    """Обязательное восстановление пароля authorized после проверки #18."""
    restored = False
    for attempt in range(3):
        try:
            if is_logged_in(page):
                submitted, errs = _change_pw(page, new, orig)
                if submitted and (not errs or "неверн" in errs.lower()):
                    restored = True
                    break
            elif _fill_login(page, acc["login"], new):
                submitted, errs = _change_pw(page, new, orig)
                if submitted and (not errs or "неверн" in errs.lower()):
                    restored = True
                    break
            elif _fill_login(page, acc["login"], orig):
                # пароль остался исходным — восстанавливать нечего
                restored = True
                break
        except Exception as e:
            print(f"  восстановление пароля: попытка {attempt + 1}: {str(e)[:150]}")
        page.wait_for_timeout(1500)

    try:
        goto(page, CFG["base_url"], 400)
        if is_logged_in(page):
            lo = page.locator("a[href*='logout']:visible")
            if lo.count():
                lo.first.click(timeout=4000)
                page.wait_for_timeout(900)
        if not is_logged_in(page):
            if _fill_login(page, acc["login"], orig):
                restored = True
            elif _fill_login(page, acc["login"], new):
                # пароль остался new — восстановление не прошло
                restored = False
            else:
                restored = False
    except Exception:
        pass
    if not restored:
        print("!!! ВОССТАНОВЛЕНИЕ ПАРОЛЯ authorized НЕ УДАЛОСЬ — "
              "проверить config.yaml и восстановить пароль вручную !!!")
    elif not is_logged_in(page):
        try:
            _fill_login(page, acc["login"], orig)
        except Exception:
            pass
    return restored


def _c18_real(page, log, orig, new):
    """Реальная смена пароля: после неё кабинет должен закрыться (#18)."""
    submitted, errs = _change_pw(page, orig, new)
    if not submitted:
        log(18, "BLOCKED",
            f"форма смены пароля недоступна: {errs} (07.12.2026)",
            shot(page, "g7_18"))
        log(52, "BLOCKED", "заблокировано #18: форма смены пароля недоступна")
        return
    body = body_text(page, 4000)
    server_dead = ("Страница недоступна" in body) or ("HTTP ERROR" in body)
    if server_dead:
        log(18, "ERROR", "после отправки формы смены пароля — «Страница недоступна»",
            shot(page, "g7_18"))
        log(52, "BLOCKED", "заблокировано #18: ошибка сервера при смене пароля")
        return
    if errs:
        # сервер/клиент отклонил смену — пароль не изменён, сценарий не выполнен
        log(18, "BLOCKED",
            f"смена пароля не выполнена: {errs[:180]} — сценарий требует "
            f"ручной проверки", shot(page, "g7_18"))
        log(52, "BLOCKED", "заблокировано #18: смена пароля не выполнена")
        return

    st_url = page.url
    toast = False
    try:
        toast = page.evaluate("() => /Сохранено/.test(document.body.innerText)")
    except Exception:
        pass
    logged_in = False
    try:
        logged_in = is_logged_in(page)
    except Exception:
        pass
    redirected = "account.php" not in st_url
    if redirected:
        log(18, "PASS",
            f"после смены пароля переход с account.php на {st_url} "
            f"(разлогин={not logged_in}, тост «Сохранено»={toast}) — "
            f"кабинет закрывается, ожидание выполнено",
            shot(page, "g7_18"))
    else:
        log(18, "FAIL",
            f"после смены пароля URL остался {st_url}: разлогин={not logged_in}, "
            f"тост «Сохранено»={toast} — ожидаемый переход на главную "
            f"не выполнен (дефект воспроизводится)",
            shot(page, "g7_18"))
    log(52, "BLOCKED",
        "форма смены пароля раскрывается (details.password-settings), но "
        "размаскирование поля при автозаполнении менеджером паролей проверяется "
        "только в реальном браузере с сохранённым паролем — ручная проверка "
        "(Playwright не имитирует менеджер паролей)")


def _c18_52(page, log):
    """#18: после смены пароля кабинет должен закрыться (переход на главную).

    Выполняется РЕАЛЬНАЯ смена пароля тестового аккаунта authorized
    (orig → orig+1) с обязательным восстановлением. #52 (автозаполнение
    менеджером паролей) остаётся ручным.
    """
    acc = CFG["accounts"]["authorized"]
    orig = acc["password"]
    new = orig + "1" if len(orig) < 64 else orig[:-1] + "2"
    try:
        _c18_real(page, log, orig, new)
    except Exception as e:
        log(18, "ERROR", f"ошибка проверки: {str(e)[:180]}", shot(page, "g7_18"))
        log(52, "BLOCKED", "заблокировано #18: ошибка проверки")
    finally:
        try:
            _restore_pw(page, acc, orig, new)
        except Exception as e:
            print(f"!!! ВОССТАНОВЛЕНИЕ ПАРОЛЯ: ошибка {str(e)[:200]} !!!")


def _c8(page, log):
    """#8: редкий город подсказывается в поле «Город» формы лота."""
    try:
        goto(page, CFG["base_url"], 400)
        open_post(page, "Объявление")
        if not has(page, "#city"):
            log(8, "BLOCKED", "форма лота с полем «Город» не открылась",
                shot(page, "g7_08"))
            return
        page.fill("#city", "Железногорск")
        page.wait_for_timeout(600)
        info = page.evaluate("""() => {
            const i = document.querySelector('#city');
            const dl = i && document.querySelector(
                'datalist#' + (i.getAttribute('list') || ''));
            const opts = dl ? [...dl.querySelectorAll('option')].map(o => o.value) : [];
            return {count: opts.length, list: i ? i.getAttribute('list') : null,
                    hit: opts.filter(v => /железногорск/i.test(v))};
        }""")
        hit = [v for v in info["hit"] if "илимский" in v.lower()]
        log(8, "PASS" if hit else "FAIL",
            f"datalist: list={info['list']}, всего={info['count']}, "
            f"«Железногорск*»={info['hit'][:5]}, "
            f"«Железногорск-Илимский» подсказывается={bool(hit)}",
            shot(page, "g7_08"))
    except Exception as e:
        log(8, "ERROR", f"ошибка проверки: {str(e)[:180]}")


def run(page, log):
    _c17_24(page, log)

    ok = False
    try:
        ok = login(page, "authorized")
    except Exception as e:
        log(18, "ERROR", f"login(authorized) не удался: {str(e)[:140]}")
    if ok:
        _c18_52(page, log)
        _c8(page, log)
    else:
        log(18, "BLOCKED", "авторизация аккаунта authorized не удалась")
        log(52, "BLOCKED", "авторизация аккаунта authorized не удалась")
        log(8, "BLOCKED", "авторизация аккаунта authorized не удалась")

    # ---------- перенос позиций без автопроверки ----------
    for num, verdict in CARRY.items():
        if num in RESULTS:
            r = RESULTS[num]
            fact = (f"Перенесено из прогона 24.11.2026: {r['fact']} "
                    f"Скриншот: {r['shot']}")
            sh = r["shot"].split(",")[0].strip()
        elif num in NA:
            decision, status_, result, comment = NA[num]
            fact = f"Перенесено из прогона 25.11.2026: {result}. {comment}"
            sh = ""
        else:
            fact = "Нет данных предыдущего прогона"
            sh = ""
        log(num, verdict, fact, sh)
