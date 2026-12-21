# -*- coding: utf-8 -*-
"""BID01 — создание аукциона.

Тест-кейс из market-functional-testcases.docx:
  BID01 Создание аукциона | P0 | S

  Предусловия: Доступна форма аукциона и допустимое фото.
  1. Заполнить лот со стартом 1000 ₽, состоянием «Как новое» и сроком из списка.
  2. Опубликовать и открыть лот.
  3. Проверить цену, срок и минимальный шаг ставки.

  Ожидается: Создан один активный аукцион. Показаны «Аукцион» и «б/у»;
  шаг рассчитывается как 5% от старта, не меньше 50 ₽.
"""
from __future__ import annotations

import uuid
from pathlib import Path

import pytest

from market import settings
from market.cases import case
from market.pages.post import PostPage

ARTIFACTS = Path(__file__).resolve().parents[1] / "artifacts"


def _uniq_title(prefix: str = "qa") -> str:
    """Уникальный заголовок для лота (кириллица для валидации)."""
    return f"{prefix}-{uuid.uuid4().hex[:6]}"


@case("BID01")
@pytest.mark.p0
def test_create_auction(login, page):
    """Создаёт аукцион со стартовой ценой 1000 ₽, проверяет шаг ставки."""
    title = _uniq_title("тест")  # кириллица — требование сервера
    start_price = "1000"
    expected_step = "50"  # 5% от 1000 = 50, минимум 50
    duration = "3 дня"

    # --- 1. Вход как S ---
    login("S")

    # --- 2. Открытие формы аукциона ---
    post = PostPage(page).open("Аукцион")
    page.screenshot(path=r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха\artifacts\BID01_form_opened.png", full_page=True)

    # --- 3. Заполнение формы ---
    desc = (
        f"Тестовый аукцион {title} — состояние, износ, комплектация, "
        f"способ передачи самовывоз из Москвы. Подробное описание лота."
    )

    # Заполняем поля через post.fill (без description)
    post.fill(
        title=title,
        description="",
        price=start_price,
        city="",
        age_min="0",
        age_max="3",
        category="Игрушки",
        condition="Как новое",
        kind="auction",
    )

    # Заполняем description через evaluate — обходим кастомные компоненты
    page.evaluate("""(text) => {
        const el = document.querySelector('#description');
        if (!el) return;
        const nativeInputValueSetter = Object.getOwnPropertyDescriptor(
            window.HTMLTextAreaElement.prototype, 'value'
        ).set;
        nativeInputValueSetter.call(el, text);
        el.dispatchEvent(new Event('input', {bubbles: true}));
        el.dispatchEvent(new Event('change', {bubbles: true}));
        el.dispatchEvent(new Event('keyup', {bubbles: true}));
    }""", desc)
    page.wait_for_timeout(500)

    # Устанавливаем срок торгов
    if post.has("#duration"):
        page.select_option("#duration", duration)

    # Загружаем dummy-фото (обязательно для аукциона)
    photo_path = r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха\artifacts\test_photo.jpg"
    page.set_input_files("#photos, input[name='photos[]']", photo_path)

    # --- 4. Публикация ---
    post.submit()

    try:
        page.locator("#postModal[open]").wait_for(state="hidden", timeout=5000)
    except Exception:
        pass

    # Ждём загрузки страницы лота
    page.wait_for_timeout(2000)

    # --- 5. Проверка URL — должны перейти на страницу аукциона ---
    assert "auction/" in page.url or "lot/" in page.url, \
        f"ожидался URL с auction/, получен {page.url}"

    # --- 6. Проверка публичной карточки ---
    page_text = page.locator("body").inner_text()

    # Проверка: «Аукцион» указан как тип продажи
    assert "Аукцион" in page_text, \
        f"тип «Аукцион» не найден на странице лота (URL={page.url})"

    # Проверка: стартовая цена (нормализуем пробелы — сервер использует "1 000")
    page_text_normalized = " ".join(page_text.split())
    assert start_price in page_text_normalized, \
        f"цена {start_price} ₽ не найдена на странице лота"

    # Проверка: шаг ставки (5% от старта, минимум 50 ₽)
    assert expected_step in page_text_normalized, \
        f"шаг ставки {expected_step} ₽ не найден на странице"

    # Проверка: состояние
    assert "Как новое" in page_text, \
        f"состояние «Как новое» не найдено"

    # Проверка: заголовок лота
    assert title in page_text, \
        f"заголовок {title!r} не найден на странице"

    # Скриншот
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    shot_path = ARTIFACTS / "BID01_success.png"
    try:
        page.screenshot(path=str(shot_path), full_page=False)
    except Exception:
        pass
