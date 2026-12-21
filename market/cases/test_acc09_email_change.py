"""ACC09: Смена email на уже занятый другим аккаунтом.

Сервер должен ОТКЛОНИТЬ смену email на адрес, который уже используется.
"""
from __future__ import annotations

import json
import uuid

import pytest

from market import settings
from market.cases import case
from market.pages.register import RegisterPage


@case("ACC09")
@pytest.mark.p1
def test_change_email_to_duplicate(login, page):
    """Проверка: сервер ОТКЛОНЯЕТ смену email на уже используемый.

    Фактовый результат:
    - Сервер возвращает ошибку: "Этот email недоступен. Укажите другой адрес."
    - Email остаётся неизменным
    """
    # --- 1. Создаём аккаунт А ---
    email_a = f"acc09-a-{uuid.uuid4().hex[:6]}@kroha.test"
    email_b = f"acc09-b-{uuid.uuid4().hex[:6]}@kroha.test"

    # Регистрируем аккаунт А
    reg = RegisterPage(page).open()
    reg.fill(
        name="Тест Аккаунт А",
        email=email_a,
        city="Москва",
        password="Abcdef12",
        agree=True,
    )
    reg.submit()
    page.locator("body").wait_for(state="attached")

    # Выход
    page.context.clear_cookies()
    page.locator("body").wait_for(state="attached")

    # --- 2. Создаём аккаунт Б ---
    reg = RegisterPage(page).open()
    reg.fill(
        name="Тест Аккаунт Б",
        email=email_b,
        city="Москва",
        password="Abcdef12",
        agree=True,
    )
    reg.submit()
    page.locator("body").wait_for(state="attached")

    # --- 3. Входим как Б ---
    from market.pages.auth import AuthPage

    auth = AuthPage(page)
    auth.login(email_b, "Abcdef12")
    page.locator("body").wait_for(state="attached")

    # --- 4. Открываем настройки ---
    from market.pages.account import AccountPage

    acc = AccountPage(page).open("settings")
    page.locator("body").wait_for(state="attached")

    # --- 5. Раскрываем details "Изменить email" ---
    page.locator("summary.btn.btn-secondary").click()

    # Ждём раскрытия details
    page.locator("details.email-change-details[open]").wait_for(
        state="attached", timeout=5000
    )

    # Ждём видимости формы (она внутри details, может быть скрыта CSS)
    page.locator("#email-new").wait_for(
        state="visible", timeout=5000
    )

    # --- 7. Заполняем и отправляем форму с дубликатом email ---
    page.locator("#email-new").fill(email_a)
    page.locator("#email-password").fill("Abcdef12")

    page.locator("form.email-change-form button[type='submit']").click()

    # --- 8. Ждём ошибку ---
    try:
        error_alert = page.locator(
            ".alert, [role='alert'], .field-error, [class*='error']"
        ).first
        error_alert.wait_for(state="attached", timeout=10000)
        error_text = error_alert.inner_text()
    except Exception:
        error_text = ""

    # --- 9. Фактическая проверка ---
    # 9a. Email НЕ изменился
    current_email = page.locator("p.email-current strong").inner_text()
    assert current_email == email_b, (
        f"Email должен остаться {email_b}, но стал {current_email}"
    )

    # 9b. Сервер показал ошибку о недоступности email
    # Фактический текст: "Этот email недоступен. Укажите другой адрес."
    error_lower = error_text.lower()
    assert (
        "\u043d\u0435\u0434\u043e\u0441\u0442\u0443\u043f\u0435\u043d" in error_lower  # недоступен
        or "duplicate" in error_lower
    ), (
        f"Сервер должен показать ошибку о недоступности email, "
        f"но получил: '{error_text}'"
    )

    # Скриншот
    try:
        page.screenshot(
            path=r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха\artifacts\acc09_email_duplicate.png",
            full_page=True,
        )
    except Exception:
        pass
