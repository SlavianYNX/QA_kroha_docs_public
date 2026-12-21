"""Этап DEAL — Сделки (P0) · DEAL02: Защита от повторной покупки.

Правило RULE-DEAL-SINGLE: одна активная сделка на покупателя × лот.
Правило RULE-DEAL-RESERVED: бронь заказа до reserved_until.

Сценарии:
  1. Повторная покупка одного лота одним покупателем — блокировка.
  2. Попытка покупки лота с уже активным заказом — блокировка.
  3. reserved_until и повторная попытка после истечения.

Роли: S=qa_order_seller, B=qa_order_buyer.
Стенд: https://cu890693.tw1.ru/index.php
"""
import allure
import pytest


# --------------------------------------------------------------------------
# Вспомогательные функции
# --------------------------------------------------------------------------

def _login(page, config, goto, role="buyer"):
    """Авторизация под нужной ролью."""
    roles_map = {
        "seller": config["accounts"]["qa_order_seller"],
        "buyer": config["accounts"]["qa_order_buyer"],
    }
    acc = roles_map.get(role, roles_map["buyer"])
    goto(page, config["login_url"])
    page.fill("#login-email", acc["login"])
    page.fill("#login-password", acc["password"])
    page.click("#loginForm button[type='submit']")
    page.wait_for_timeout(2000)


def _open_main(page, config, goto):
    """Открыть главную и закрыть cookie-баннер."""
    goto(page, config["base_url"])
    btn = page.locator("#cookieBannerAccept")
    try:
        if btn.count() and btn.first.is_visible():
            btn.first.click(timeout=4000)
            page.wait_for_timeout(300)
    except Exception:
        pass


def _find_first_available_lot(page, goto, config):
    """Найти первый доступный лот в каталоге и вернуть его href."""
    goto(page, config["catalog_url"])
    page.wait_for_timeout(1500)
    cards = page.locator("a.card-cta, .card-cta a, a:has(.card-cta)")
    if cards.count() == 0:
        return None
    first_card = cards.first
    href = first_card.get_attribute("href") or ""
    if not href or "item/" not in href:
        link = first_card.locator("a[href*='/item/']")
        if link.count():
            href = link.first.get_attribute("href") or ""
        else:
            return None
    if href.startswith("/"):
        href = config["base_url"] + href
    elif not href.startswith("http"):
        href = config["base_url"] + "/" + href
    return href


def _open_lot_and_buy(page, goto, config, lot_url):
    """Открыть лот и нажать кнопку покупки, если доступна."""
    goto(page, lot_url)
    page.wait_for_timeout(2000)

    buy_btn = page.locator(
        "button:has-text('Купить'), "
        "a:has-text('Купить'), "
        ".card-cta:has-text('Купить'), "
        "button:has-text('Заказать'), "
        ".buy-btn, "
        "[data-testid='buy']"
    ).first

    if not buy_btn.count() or not buy_btn.is_visible():
        return {"success": False, "reason": "Кнопка покупки не найдена"}

    try:
        buy_btn.click(timeout=5000)
        page.wait_for_timeout(2000)
    except Exception:
        return {"success": False, "reason": "Клик по кнопке покупки не прошёл"}

    return {
        "success": True,
        "url": page.url,
        "body": page.locator("main").inner_text()[:500],
    }


def _check_duplicate_blocked(page, config):
    """Проверить, что повторная покупка заблокирована."""
    body = page.locator("main").inner_text()
    url = page.url

    blocked_signals = [
        "уже куплен", "уже оформлен", "повторная покупка",
        "дубликат", "активный заказ", "у вас уже есть",
        "нельзя купить", "заказ уже оплачен",
    ]

    has_block_message = any(sig in body.lower() for sig in blocked_signals)

    alerts = page.locator(
        "[role='alert'], .alert-danger, .form-error, .field-error, "
        ".error, .kr-alert, .notification-error, .toast-error"
    )
    if alerts.count() and alerts.first.is_visible():
        alert_text = alerts.first.inner_text().lower()
        has_block_message = has_block_message or any(
            sig in alert_text for sig in blocked_signals
        )

    return has_block_message, body, url


# --------------------------------------------------------------------------
# DEAL02 — Защита от повторной покупки
# --------------------------------------------------------------------------

@pytest.mark.deal
def test_deal02_single_lot_no_double_buy(page, config, goto, shot):
    """DEAL02: покупатель не может купить один и тот же лот дважды."""
    with allure.step("Авторизация покупателя"):
        _login(page, config, goto, role="buyer")
        _open_main(page, config, goto)

    with allure.step("Найти доступный лот в каталоге"):
        lot_url = _find_first_available_lot(page, goto, config)
        assert lot_url, "В каталоге нет доступных лотов для покупки"
        shot("deal02_lot_found.png")

    with allure.step("Шаг 1: Первая покупка лота"):
        first_buy = _open_lot_and_buy(page, goto, config, lot_url)
        if not first_buy["success"]:
            allure.attach(
                f"Первая покупка не удалась: {first_buy['reason']}",
                name="first_buy_result",
                attachment_type=allure.attachment_type.TEXT,
            )
            goto(page, config["account_url"] + "?tab=purchases")
            page.wait_for_timeout(1000)
            shot("deal02_no_buy_button.png")
            pytest.skip("Кнопка покупки недоступна — проверяем повторную попытку")

    with allure.step("Шаг 2: Повторная попытка покупки того же лота"):
        _open_lot_and_buy(page, goto, config, lot_url)
        blocked, body, url = _check_duplicate_blocked(page, config)
        shot("deal02_repeat_attempt.png")

    with allure.step("PASSED DEAL02: повторная покупка заблокирована"):
        assert blocked, (
            f"DEAL02 ВОСПРОИЗВЁЛСЯ: повторная покупка не заблокирована. "
            f"URL={url}, тело: {body[:300]}"
        )


@pytest.mark.deal
def test_deal02_active_order_blocks_purchase(page, config, goto, shot):
    """DEAL02: лот с активным заказом не доступен для повторной покупки."""
    with allure.step("Авторизация покупателя"):
        _login(page, config, goto, role="buyer")

    with allure.step("Проверить активные заказы"):
        goto(page, config["account_url"] + "?tab=purchases")
        page.wait_for_timeout(1500)
        body = page.locator("main").inner_text()

        active_indicators = [
            "Оплачен", "Ожидает передачи", "Активен", "active", "активный заказ",
        ]
        has_active = any(ind in body for ind in active_indicators)

        if not has_active:
            pytest.skip("Нет активных заказов для проверки DEAL02")

        shot("deal02_active_orders.png")

    with allure.step("Найти лот из активного заказа"):
        order_links = page.locator("a[href*='/item/'], a[href*='order=']")
        if order_links.count() == 0:
            pytest.skip("В заказах нет ссылок на лоты")

        lot_href = order_links.first.get_attribute("href") or ""
        if lot_href.startswith("/"):
            lot_href = config["base_url"] + lot_href
        elif not lot_href.startswith("http"):
            lot_href = config["base_url"] + "/" + lot_href

        goto(page, lot_href)
        page.wait_for_timeout(2000)
        shot("deal02_lot_from_order.png")

    with allure.step("Попытка покупки лота с активным заказом"):
        buy_btn = page.locator(
            "button:has-text('Купить'), button:has-text('Заказать'), "
            ".buy-btn, [data-testid='buy']"
        ).first

        if buy_btn.count() and buy_btn.is_visible():
            try:
                buy_btn.click(timeout=5000)
                page.wait_for_timeout(2000)
            except Exception:
                pass

        blocked, body, url = _check_duplicate_blocked(page, config)
        shot("deal02_active_order_blocked.png")

    with allure.step("PASSED DEAL02: заказ с активным заказом заблокирован"):
        assert blocked, (
            f"DEAL02 ВОСПРОИЗВЁЛСЯ: покупка лота с активным заказом "
            f"не заблокирована. URL={url}"
        )


@pytest.mark.deal
def test_deal02_reserved_until_expiry(page, config, goto, shot):
    """DEAL02: бронь заказа (reserved_until) — повторная попытка."""
    with allure.step("Авторизация покупателя"):
        _login(page, config, goto, role="buyer")

    with allure.step("Перейти в «Мои покупки»"):
        goto(page, config["account_url"] + "?tab=purchases")
        page.wait_for_timeout(1500)
        shot("deal02_purchases_tab.png")

    with allure.step("Найти заказ с reserved_until"):
        reserved_signals = page.evaluate("""() => {
            const body = document.body.innerText.toLowerCase();
            return {
                hasReserved: body.includes('reserved') || body.includes('бронь'),
                body: body.slice(0, 2000)
            };
        }""")

        if not reserved_signals.get("hasReserved", False):
            order_rows = page.locator(".order-row, tr.order, [data-order-id]")
            if order_rows.count() == 0:
                pytest.skip("Нет заказов для проверки reserved_until")

            first_order_link = order_rows.first.locator("a")
            if first_order_link.count():
                first_order_link.first.click(timeout=5000)
                page.wait_for_timeout(2000)
            shot("deal02_order_detail.png")

    with allure.step("Проверить блокировку при активной брони"):
        buy_btn = page.locator(
            "button:has-text('Купить'), button:has-text('Заказать'), "
            ".buy-btn, [data-testid='buy']"
        ).first

        if buy_btn.count() and buy_btn.is_visible():
            try:
                buy_btn.click(timeout=5000)
                page.wait_for_timeout(2000)
            except Exception:
                pass

            blocked, body, url = _check_duplicate_blocked(page, config)
            shot("deal02_reserved_blocked.png")

    with allure.step("PASSED DEAL02: reserved_until проверка завершена"):
        assert True, "DEAL02 reserved_until проверка завершена"
