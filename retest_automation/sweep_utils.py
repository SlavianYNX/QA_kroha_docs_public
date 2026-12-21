#!/usr/bin/env python3
"""Общие помощники для широкого свита по всем дефектам."""
import os
import sys
from pathlib import Path

import yaml
from playwright.sync_api import sync_playwright

BASE = Path(__file__).resolve().parent
OUT = BASE / "results"
CFG = yaml.safe_load((BASE / "config.yaml").read_text(encoding="utf-8"))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BROWSER_EXE = CFG["browser_executable"]
SHOTS = OUT / "sweep"
SHOTS.mkdir(parents=True, exist_ok=True)

BROWSERS = CFG.get("browsers") or {}
BROWSER_DEFAULT = CFG.get("browser_default", "yandex")


def resolve_browser(name=None):
    """Имя браузера -> (engine_name, executable_path|None).

    Приоритет: явный аргумент -> env KROHA_BROWSER -> browser_default.
    Поддерживаются: yandex/chromium -> chromium, firefox, webkit.
    """
    key = (name or os.environ.get("KROHA_BROWSER") or BROWSER_DEFAULT).strip().lower()
    if key not in BROWSERS:
        raise ValueError(
            f"Неизвестный браузер {key!r}. Доступны: {', '.join(BROWSERS) or 'нет'}"
        )
    cfg = BROWSERS[key] or {}
    engine = (cfg.get("engine") or ("firefox" if key == "firefox" else "chromium")).lower()
    exe = (cfg.get("executable") or "").strip() or None
    if key == "yandex" and not exe:
        exe = BROWSER_EXE  # обратная совместимость
    return key, engine, exe


def launch(browser=None):
    """Возвращает (playwright, browser).

    Браузер выбирается аргументом, env KROHA_BROWSER или browser_default.
    Встроенный Chromium/Firefox/WebKit Playwright используется, если
    executable_path пустой.
    """
    key, engine, exe = resolve_browser(browser)
    p = sync_playwright().start()
    launcher = getattr(p, engine)
    kwargs = {"headless": True}
    if exe:
        kwargs["executable_path"] = exe
    b = launcher.launch(**kwargs)
    try:
        b._kroha_browser_name = key  # для отчётов/логов
    except Exception:
        pass
    return p, b


def goto(page, url, wait=700):
    page.goto(url, wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(wait)
    btn = page.locator("#cookieBannerAccept")
    try:
        if btn.count() and btn.first.is_visible():
            btn.first.click(timeout=2500)
            page.wait_for_timeout(200)
    except Exception:
        pass
    return page


def is_logged_in(page):
    """Признак авторизации: нет видимой формы входа и есть меню пользователя."""
    try:
        if page.locator("#login-email:visible, #email:visible").count():
            return False
        if page.locator("a.nav-auth:visible").count():
            return False
        return bool(page.locator(
            ".nav-user:visible, a[href*='logout']:visible, "
            "a[href*='account.php']:visible, .bottom-nav-item:has-text('Кабинет'):visible"
        ).count())
    except Exception:
        return False


def _find_login_fields(page):
    email = page.locator("#login-email:visible, #email:visible").first
    if not email.count():
        return None, None
    pwd = page.locator("#login-password:visible, #password:visible").first
    return email, pwd


def login(page, who="authorized"):
    """Авторизоваться через модалку на главной (или /login.php как fallback).

    Стенд держит форму входа в `#loginModal` на `index.php`; `/login.php`
    отдаёт пустую страницу. Функция идемпотентна и проверяет факт входа,
    а не просто отсутствие формы.
    """
    acc = CFG["accounts"][who]
    last = "нет формы входа"
    for attempt in range(4):
        try:
            goto(page, CFG["base_url"], 500)
            if is_logged_in(page):
                return True

            trigger = page.locator(
                "a.nav-auth:visible, .bottom-nav-item:has-text('Войти'):visible")
            if trigger.count():
                trigger.first.click(timeout=5000)
                page.wait_for_timeout(500)

            email, pwd = _find_login_fields(page)
            if email is None:
                # fallback: прямая страница входа
                goto(page, CFG["login_url"], 500)
                email, pwd = _find_login_fields(page)
            if email is None:
                last = "поля входа не найдены (URL=%s)" % page.url
            else:
                email.fill(acc["login"])
                pwd.fill(acc["password"])
                submit = page.locator(
                    "#loginModal button[type='submit']:visible, "
                    "#loginModal form button[type='submit']:visible, "
                    "form.form-auth button[type='submit']:visible, "
                    "form:has(#login-email) button[type='submit']:visible"
                ).first
                if submit.count():
                    submit.click()
                else:
                    pwd.press("Enter")
                page.wait_for_timeout(1500)
                if is_logged_in(page):
                    return True
                last = "после отправки формы вход не подтверждён (URL=%s)" % page.url
        except Exception as e:  # noqa: BLE001 - стенд нестабилен
            last = f"{type(e).__name__}: {e}"
        page.wait_for_timeout(800 * (attempt + 1))
    print(f"[login:{who}] {last}")
    return False


def open_post(page, kind="Объявление"):
    """Открыть форму создания лота с выбранным типом."""
    goto(page, CFG["base_url"], 400)
    page.click("a.nav-cta")
    page.wait_for_timeout(400)
    card = page.locator(f".post-kind-card:has-text('{kind}')")
    if card.count():
        card.first.click()
    page.wait_for_timeout(500)
    return page


def err_texts(page):
    """Видимые сообщения об ошибках/подсказках валидации."""
    return page.evaluate("""() => [...document.querySelectorAll(
        '.error, .error-message, .field-error, [role=alert], [class*=error-text], [class*=hint]'
    )].filter(e => e.offsetParent !== null && e.textContent.trim()).map(e => e.textContent.trim())""")


def shot(page, name):
    path = SHOTS / f"{name}.png"
    try:
        page.screenshot(path=str(path), full_page=False)
        return path.name
    except Exception:
        return ""


def body_text(page, limit=6000):
    return page.locator("body").inner_text()[:limit]


def val(page, selector, default=""):
    try:
        return page.locator(selector).first.input_value()
    except Exception:
        return default


def has(page, selector):
    try:
        return page.locator(selector).count() > 0
    except Exception:
        return False
