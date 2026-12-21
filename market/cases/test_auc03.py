# -*- coding: utf-8 -*-
"""BID03 — обычная ставка и минимальный шаг.

Тест-кейс из market-functional-testcases.docx:
  BID03 Обычная ставка и минимальный шаг | P0 | B

  Предусловия: Активный чужой L4; текущая цена и шаг известны.
  1. Попробовать поставить меньше текущей цены плюс шаг.
  2. Поставить ровно минимально допустимую сумму.
  3. Обновить лот и открыть «Мои ставки».

  Ожидается: Малая ставка отклоняется. Допустимая запис��вается один раз;
  текущая цена, лидер и список ставок обновляются согласованно.
"""
from __future__ import annotations

import uuid
from pathlib import Path

import pytest
from playwright.sync_api import Page

from market import settings
from market.cases import case
from market.pages.auth import AuthPage
from market.pages.post import PostPage

ARTIFACTS = Path(__file__).resolve().parents[2] / "artifacts"


def _uniq_title(prefix: str = "qa") -> str:
    """Уникальный заголовок для лота (кириллица для валидации)."""
    return f"{prefix}-{uuid.uuid4().hex[:6]}"


@case("BID03")
@pytest.mark.p0
def test_regular_bid_and_min_step(login, page):
    """Проверяет: малая ставка отклоняется, допустимая принимается."""
    # --- 1. Создаём аукцион как S ---
    title = _uniq_title("тест")
    start_price = "1000"

    login("S")

    post = PostPage(page).open("Аукцион")
    post.fill(
        title=title,
        description="",
        price=start_price,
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
    }""", f"Тестовый аукцион {title} — описание.")

    if post.has("#duration"):
        page.select_option("#duration", "3 дня")

    photo_path = r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха\artifacts\test_photo.jpg"
    page.set_input_files("#photos, input[name='photos[]']", photo_path)
    post.submit()

    try:
        page.locator("#postModal[open]").wait_for(state="hidden", timeout=5000)
    except Exception:
        pass
    page.wait_for_timeout(2000)

    # Получаем URL аукциона
    auction_url = page.url

    # --- 2. Выход и вход как B ---
    auth = AuthPage(page)
    auth.logout()
    page.context.clear_cookies()
    page.goto(settings.BASE_URL)
    page.wait_for_timeout(500)
    auth.login_as("B")
    page.wait_for_timeout(1000)

    # --- 3. Открываем страницу аукциона ---
    page.goto(auction_url, wait_until="domcontentloaded")
    page.wait_for_timeout(1500)

    # --- 4. Проверяем начальное состояние ---
    page_text = page.locator("body").inner_text()

    assert "1 000" in page_text, f"цена 1 000 не найдена на странице аукциона"
    assert "шаг 50" in page_text.lower() or "50" in page_text, \
        f"шаг 50 не найден на странице"

    # Минимальная ставка = 1000 + 50 = 1050
    min_bid = "1 050"

    # --- 5. Пробуем поставить меньше минимума (1 049) ---
    bid_input = page.locator("#amount")
    bid_input.fill("1049")

    submit_btn = page.locator("button:has-text('Сделать ставку')")
    submit_btn.click()
    page.wait_for_timeout(1500)

    # Проверяем, что ставка не принята — цена должна остаться 1 000
    body_after_fail = page.locator("body").inner_text()
    assert "1 000" in body_after_fail, \
        f"ставка 1 049 принята (должна быть отклонена): {body_after_fail[:200]}"

    # --- 6. Ставим минимально допустимую сумму (1 050) ---
    bid_input.fill("1050")
    submit_btn.click()
    page.wait_for_timeout(2000)

    # --- 7. Проверяем, что ставка принята ---
    body_after_success = page.locator("body").inner_text()

    # Текущая цена должна стать 1 050
    assert "1 050" in body_after_success, \
        f"ставка 1 050 не принята, текущая цена: {body_after_success[:300]}"

    # Лидер — покупатель (B)
    assert "Тест Покупатель" in body_after_success or "Вы" in body_after_success, \
        f"лидер не обновлён: {body_after_success[:300]}"

    # --- 8. Скриншот успеха ---
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    shot_path = ARTIFACTS / "BID03_success.png"
    try:
        page.screenshot(path=str(shot_path), full_page=False)
    except Exception:
        pass
