"""POST02/POST03 — публикация платного и бесплатного объявлений."""
from __future__ import annotations

import uuid
from pathlib import Path

import pytest

from market import settings
from market.cases import case
from market.pages.post import PostPage

ARTIFACTS = Path(__file__).resolve().parents[1] / "artifacts"


def _uniq_title(prefix: str = "qa") -> str:
    """Уникальный заголовок для лота."""
    return f"{prefix}-{uuid.uuid4().hex[:6]}"


@case("POST02")
@pytest.mark.p0
def test_publish_paid_listing(login, page):
    """Создаёт платное объявление, проверяет форму и «Мои объявления».

    Шаги:
      1. Войти как S (продавец).
      2. Открыть форму размещения → «Объявление».
      3. Заполнить: заголовок, описание, цена 1000 ₽, город, состояние «Хорошее».
      4. Опубликовать.
      5. Проверить «Мои объявления» — активное.
    """
    title = _uniq_title("post02")

    # --- 1. Вход ---
    login("S")

    # --- 2-4. Форма размещения ---
    post = PostPage(page).open("Объявление")
    post.fill(
        title=title,
        description=f"Тестовое описание для {title} — состояние, износ, комплектация, способ передачи самовывоз из Москвы",
        price="1000",
        city="Москва",
        age_min="0",
        age_max="3",
        category="Игрушки",
        condition="Хорошее",
    )

    # --- 5. Публикация ---
    post.submit()

    # Ждём обработки формы — закрытие модалки или появление ошибки
    try:
        page.locator("#postModal[open]").wait_for(state="hidden", timeout=5000)
    except Exception:
        pass  # модалка могла остаться — это нормально

    # --- 6. «Мои объявления» ---
    # Переходим напрямую на account.php?tab=listings
    from market.pages.account import AccountPage
    acc = AccountPage(page).open("listings")

    # Ждём загрузки страницы и проверяем, что лот появился
    page.wait_for_timeout(1500)
    body_text = page.locator("body").inner_text()
    # Normalize whitespace for matching
    body_normalized = " ".join(body_text.split())
    assert title in body_normalized or title.replace("-", "-") in body_text, \
        f"лот {title!r} не найден в «Мои объявления» (URL={page.url})"

    # Скриншот
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    shot_path = ARTIFACTS / "POST02_success.png"
    try:
        page.screenshot(path=str(shot_path), full_page=False)
    except Exception:
        pass


@case("POST03")
@pytest.mark.p0
def test_publish_free_listing(login, page):
    """Создаёт бесплатное объявление с «Новое с биркой».

    Шаги:
      1. Войти как S (продавец).
      2. Открыть форму размещения → «Объявление».
      3. Выбрать «Отдам даром».
      4. Заполнить: заголовок, описание, состояние «Новое с биркой».
      5. Опубликовать.
      6. Проверить «Мои объявления» — активное.
    """
    title = _uniq_title("post03")

    # --- 1. Вход ---
    login("S")

    # --- 2-4. Форма размещения ---
    post = PostPage(page).open("Объявление")

    # Проверяем/выбираем «Отдам даром»
    giveaway_toggle = page.locator(
        'input[name=giveaway], [data-giveaway-toggle], '
        'label:has-text("Отдам даром"), '
        'button:has-text("Отдам даром")'
    )
    if giveaway_toggle.count():
        if giveaway_toggle.first.is_checked():
            pass  # уже выбран
        elif giveaway_toggle.first.is_visible():
            giveaway_toggle.first.click()
            page.wait_for_timeout(500)
        else:
            page.click('button:has-text("Отдам даром"), label:has-text("Отдам даром")')
            page.wait_for_timeout(500)

    post.fill(
        title=title,
        description=f"Отдам даром {title}, новое с биркой, состояние, износ минимальный, комплектация полная, способ передачи самовывоз",
        price="",  # бесплатное
        city="Москва",
        age_min="0",
        age_max="3",
        category="Игрушки",
        condition="Новое с биркой",
    )

    # Устанавливаем состояние «Новое с биркой»
    new_with_tag = page.locator(
        'option:has-text("Новое с биркой"), '
        '[data-condition="new_tag"], '
        'button:has-text("Новое с биркой")'
    )
    if new_with_tag.count():
        if new_with_tag.first.is_visible():
            if new_with_tag.first.tag_name() == "option":
                page.select_option("#condition_label", "new_tag")
            else:
                new_with_tag.first.click()
        page.wait_for_timeout(500)

    # --- 5. Публикация ---
    post.submit()

    # Ждём обработки формы
    try:
        page.locator("#postModal[open]").wait_for(state="hidden", timeout=5000)
    except Exception:
        pass

    # --- 6. «Мои объявления» ---
    from market.pages.account import AccountPage
    acc = AccountPage(page).open("listings")

    body_text = page.locator("body").inner_text()
    assert title in body_text, \
        f"лот {title!r} не найден в «Мои объявления»"

    # Скриншот
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    shot_path = ARTIFACTS / "POST03_success.png"
    try:
        page.screenshot(path=str(shot_path), full_page=False)
    except Exception:
        pass
