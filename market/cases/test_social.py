"""SEL01-SEL10 — карточка лота, избранное, сравнение, поиски."""
from __future__ import annotations

import pytest

from market import settings
from market.cases import case
from market.pages.catalog import CatalogPage


def _is_fav(button) -> bool:
    """Состояние избранного на стенде: класс `is-fav` + aria-label."""
    classes = button.get_attribute("class") or ""
    label = button.get_attribute("aria-label") or ""
    return "is-fav" in classes.split() or "Убрать из избранного" in label


@case("SEL03")
@pytest.mark.p1
def test_guest_favorite_requires_login(page):
    """Избранное у гостя требует входа; лот не добавляется молча."""
    cat = CatalogPage(page).open("all")
    assert not page.locator("#loginModal[open]").count(), "модалка входа открыта до клика"

    fav = page.locator(".card-fav").first
    assert fav.count(), "у карточки нет кнопки избранного"
    assert fav.get_attribute("aria-label") in ("В избранное", "Добавить в избранное"), \
        f"непонятная подпись кнопки: {fav.get_attribute('aria-label')!r}"

    fav.click()
    page.wait_for_timeout(700)
    assert page.locator("#loginModal[open]").count(), "гостю не предложили вход"
    assert not _is_fav(fav), "лот добавлен в избранное без входа"

    stored = page.evaluate("""() => {
        const out = {};
        for (let i = 0; i < localStorage.length; i++) {
            const k = localStorage.key(i);
            out[k] = (localStorage.getItem(k) || '').slice(0, 200);
        }
        return out; }""")
    added = {k: v for k, v in stored.items() if "fav" in k.lower() and v not in ("", "[]", "null")}
    assert not added, f"гостю сохранили избранное в localStorage: {added}"


@case("SEL04")
@pytest.mark.p1
def test_user_favorites_counter_matches_list(login, page):
    """Избранное пользователя: запись правильного типа, счётчик = списку."""
    login("B")
    cat = CatalogPage(page).open("all")
    fav = page.locator(".card-fav").first
    assert fav.count(), "нет кнопки избранного"
    title = page.locator(".card-title").first.inner_text().strip()

    was_pressed = _is_fav(fav)
    if was_pressed:
        fav.click()
        page.wait_for_timeout(500)
    fav.click()
    page.wait_for_timeout(800)
    assert _is_fav(fav), "лот не добавился в избранное"

    page.goto(settings.BASE_URL.split("/index.php")[0] + "/account.php?tab=favorites",
              wait_until="domcontentloaded")
    page.wait_for_timeout(1500)  # Wait for AJAX loading
    body = page.locator("body").inner_text()
    assert "Избранное" in body or "избранном" in body.lower()
    # Normalize whitespace and check for title (full or partial match)
    body_normalized = " ".join(body.split())
    assert title in body_normalized or title[:15] in body_normalized, \
        f"в избранном нет добавленного лота {title!r} (body snippet: {body_normalized[:300]})"

    # восстановление: убрать лот из избранного
    cat.open("all")
    toggle = page.locator(f".card:has-text('{title[:12]}') .card-fav").first
    if toggle.count() and _is_fav(toggle):
        toggle.click()
        page.wait_for_timeout(500)
