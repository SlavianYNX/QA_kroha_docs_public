"""ADM01-ADM08 — административные разделы и модерация."""
from __future__ import annotations

import pytest

from market import settings
from market.cases import case
from market.pages.auth import AuthPage

ADMIN = settings.ADMIN_URL


@case("ADM01")
@pytest.mark.p0
def test_admin_area_protected(browser):
    """Гость -> логин, B -> 403 «Доступ запрещён», модератор -> админ-панель."""
    guest_ctx = browser.new_context(viewport=settings.VIEWPORT, ignore_https_errors=True)
    try:
        guest = guest_ctx.new_page()
        try:
            resp = guest_ctx.request.get(ADMIN, max_redirects=0, timeout=20000)
        except Exception:
            resp = None  # API-контекст стенда иногда не отвечает; проверим браузером
        if resp is not None:
            assert resp.status in (301, 302, 303, 307, 308), \
                f"гостю admin.php отдал {resp.status} без редиректа"
            location = resp.headers.get("location", "")
            assert "login" in location.lower(), \
                f"гость перенаправлен не на логин: {location!r}"

        guest.goto(ADMIN, wait_until="domcontentloaded")
        guest.wait_for_timeout(500)
        body = guest.locator("body").inner_text()
        assert "Админ-панель" not in body, "гостю показали админ-панель"
        assert "Доступ запрещён" in body or "Войти" in body or "Вход" in body
    finally:
        guest_ctx.close()

    buyer_ctx = browser.new_context(viewport=settings.VIEWPORT, ignore_https_errors=True)
    try:
        buyer = buyer_ctx.new_page()
        AuthPage(buyer).login_as("B")
        try:
            resp = buyer_ctx.request.get(ADMIN, max_redirects=0, timeout=20000)
            api_status = resp.status
        except Exception:
            api_status = None
        buyer.goto(ADMIN, wait_until="domcontentloaded")
        buyer.wait_for_timeout(500)
        body = buyer.locator("body").inner_text()
        assert api_status is None or api_status in (401, 403, 302) \
            or "Доступ запрещён" in body, f"покупателю admin.php отдал {api_status}"
        assert "Доступ запрещён" in body, f"нет отказа покупателю: {body[:160]!r}"
        assert "Админ-панель" not in body, "покупатель увидел админ-панель"
        for marker in ("Модерация", "Платежи", "Пользователи"):
            assert marker not in body, f"покупателю утёк раздел «{marker}»"
    finally:
        buyer_ctx.close()

    mod_ctx = browser.new_context(viewport=settings.VIEWPORT, ignore_https_errors=True)
    try:
        mod = mod_ctx.new_page()
        AuthPage(mod).login_as("moderator")
        mod.goto(ADMIN, wait_until="domcontentloaded")
        mod.wait_for_timeout(700)
        assert mod.url.rstrip("/").endswith("admin.php"), f"модератора выкинуло: {mod.url}"
        body = mod.locator("body").inner_text()
        assert "Админ-панель" in body, f"модератор не видит панель: {body[:160]!r}"
        assert "модерация" in body.lower(), "у модератора нет раздела модерации"
    finally:
        mod_ctx.close()
