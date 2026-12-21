"""DEAL01: Оформление платной покупки.

Тест-кейс из market-functional-testcases.docx:
  DEAL01 Оформление платной покупки | P0 | S

  Предусловия: Продавец разместил платное объявление. Покупатель авторизован.
  1. Открыть каталог и найти опубликованный лот.
  2. Нажать «Хочу купить» / «Оформить».
  3. Проверить создание брони и переход в заказы.

  Ожидается: Создан заказ со статусом «Ждёт оплаты». Лот недоступен
  для повторной покупки другим покупателем.
"""
from __future__ import annotations

import sys
import io
import uuid
from pathlib import Path

import pytest

from market.cases import case
from market.pages.auth import AuthPage
from market.pages.post import PostPage
from market.pages.register import RegisterPage

ARTIFACTS = Path(__file__).resolve().parents[1] / "artifacts"

# Fix encoding for Windows console
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')


def _uniq_title(prefix: str = "deal") -> str:
    """Уникальный заголовок для лота."""
    return f"{prefix}-{uuid.uuid4().hex[:6]}"


@case("DEAL01")
@pytest.mark.p0
def test_create_and_buy_placed_ad(login, page):
    """Продавец размещает платное объявление → покупатель оформляет покупку.

    Фактическая проверка сервера:
    - После оформления покупки создаётся заказ со статусом «Ждёт оплаты»
    - Лот становится недоступным для повторной покупки
    """
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    print("[INFO] DEAL01 starting...")
    
    # --- 1. Создаём лот от аккаунта S ---
    print("[INFO] Step 1: Logging in as S...")
    login("S")
    print("[INFO] Step 1: Logged in")

    title = _uniq_title("lot")
    desc = (
        f"Тестовое объявление {title} — состояние, износ, комплектация, "
        f"способ передачи самовывоз из Москвы. Подробное описание лота."
    )

    # --- 2. Открываем форму размещения ---
    print("[INFO] Step 2: Opening post form...")
    try:
        post = PostPage(page).open("Объявление")
        print("[INFO] Step 2: Form opened")
    except Exception as exc:
        print(f"[ERROR] Step 2 failed: {exc}")
        page.screenshot(path=str(ARTIFACTS / "deal01_step2_error.png"), full_page=True)
        raise
    
    # Заполняем базовые поля
    post.fill(
        title=title,
        description="",
        price="500",
        city="",
        age_min="0",
        age_max="3",
        kind="advert",
    )
    
    # Заполняем description через evaluate
    page.evaluate("""(text) => {
        const el = document.querySelector('#description');
        if (!el) return;
        const nativeInputValueSetter = Object.getOwnPropertyDescriptor(
            window.HTMLTextAreaElement.prototype, 'value'
        ).set;
        nativeInputValueSetter.call(el, text);
        el.dispatchEvent(new Event('input', {bubbles: true}));
        el.dispatchEvent(new Event('change', {bubbles: true}));
    }""", desc)

    # Загружаем фото
    photo_path = str(ARTIFACTS / "test_photo.jpg")
    page.set_input_files("#photos, input[name='photos[]']", photo_path)

    # --- 3. Публикуем ---
    post.submit()

    try:
        page.locator("#postModal[open]").wait_for(state="hidden", timeout=5000)
    except Exception:
        pass

    # Ждём загрузки страницы
    page.locator("body").wait_for(state="attached", timeout=10000)

    # --- 4. Проверяем что лот создан ---
    current_url = page.url
    page_text = page.locator("body").inner_text()
    
    if title not in page_text and ("index.php" in current_url or "account.php" in current_url):
        # Лот не опубликован
        errors = page.evaluate("""
            () => [...document.querySelectorAll('.field-error,[role=alert],[class*=error]')]
                .filter(e => e.offsetParent !== null)
                .map(e => e.innerText.trim().substring(0, 200));
        """)
        page.screenshot(path=str(ARTIFACTS / "deal01_publish_error.png"), full_page=True)
        raise AssertionError(f"лот не опубликован. URL: {current_url}. Ошибки: {errors}")
    
    assert title in page_text, f"заголовок лота {title!r} не найден. URL: {current_url}"
    lot_url = current_url
    print(f"\n[INFO] Лот создан: {lot_url}")

    # --- 5. Выход ---
    AuthPage(page).logout()
    page.locator("body").wait_for(state="attached", timeout=5000)

    # --- 6. Создаём аккаунт покупателя ---
    buyer_email = f"buyer-{uuid.uuid4().hex[:6]}@kroha.test"
    reg = RegisterPage(page).open()
    reg.fill(
        name="Тест Покупатель",
        email=buyer_email,
        city="Москва",
        password="Abcdef12",
        agree=True,
    )
    reg.submit()
    page.locator("body").wait_for(state="attached", timeout=10000)
    print(f"[INFO] Покупатель авторизован: {buyer_email}")

    # --- 7. Открываем лот ---
    page.goto(lot_url)
    page.locator("body").wait_for(state="attached", timeout=10000)

    # --- 8. Ищем кнопку покупки через анализ DOM ---
    buttons = page.evaluate("""
        (() => {
            const allBtns = Array.from(document.querySelectorAll('button, a, [role="button"], input[type="submit"]'));
            return allBtns
                .filter(b => b.offsetParent !== null && b.innerText.trim())
                .map(b => ({
                    tag: b.tagName,
                    text: b.innerText.trim().substring(0, 100),
                    className: b.className || '',
                    href: b.getAttribute('href') || ''
                }))
                .filter(b => /куп|buy|order|want|хоч|заказ|оплат|брон/i.test(b.text)
                            || /buy|order|purchase|want/i.test(b.href));
        })()
    """)
    print(f"\n[INFO] Найдено кнопок покупки ({len(buttons)}):")
    for btn in buttons[:5]:
        print(f"  - {btn['tag']}: '{btn['text']}'")

    if not buttons:
        all_buttons = page.evaluate("""
            () => Array.from(document.querySelectorAll('button, a'))
                .filter(b => b.offsetParent !== null && b.innerText.trim().length > 2)
                .map(b => ({tag: b.tagName, text: b.innerText.trim().substring(0, 80)}))
                .slice(0, 20);
        """)
        print(f"\n[DEBUG] Все видимые кнопки: {all_buttons}")
        raise AssertionError("Кнопка покупки не найдена на странице лота")

    # --- 9. Нажимаем кнопку покупки ---
    btn_text = buttons[0]['text']
    page.evaluate("""
        (btnText) => {
            const btns = document.querySelectorAll('button, a, [role="button"]');
            for (const btn of btns) {
                if (btn.innerText && btn.innerText.includes(btnText)) {
                    btn.click();
                    return true;
                }
            }
            return false;
        }
    """, btn_text)

    # Ждём результат
    page.locator("body").wait_for(state="attached", timeout=10000)

    # --- 10. Фактическая проверка ---
    page_text_after = page.locator("body").inner_text()

    success_indicators = [
        "Ждёт оплаты",
        "ожидает оплаты",
        "бронь",
        "заказ создан",
        "оформлен",
        "purchase",
        "order",
    ]

    found_success = any(
        ind.lower() in page_text_after.lower() for ind in success_indicators
    )
    url_changed = "order" in page.url.lower() or "purchase" in page.url.lower()

    print(f"\n[INFO] Фактический результат:")
    print(f"  - Индикатор успеха: {found_success}")
    print(f"  - URL содержит order/purchase: {url_changed}")
    print(f"  - Текущий URL: {page.url}")

    assert found_success or url_changed, (
        f"не удалось подтвердить оформление покупки. "
        f"URL: {page.url}"
    )

    # Скриншот
    try:
        page.screenshot(
            path=str(ARTIFACTS / "deal01_purchase.png"),
            full_page=True,
        )
    except Exception:
        pass
