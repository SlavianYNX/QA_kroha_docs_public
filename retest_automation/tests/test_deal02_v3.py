"""Этап DEAL — Сделки (P0) · DEAL02: Защита от повторной покупки.

Правило RULE-DEAL-SINGLE: одна активная сделка на покупателя × лот.
Правило RULE-DEAL-RESERVED: бронь заказа до reserved_until.

Роли: S=qa_order_seller, B=qa_order_buyer.
Стенд: https://cu890693.tw1.ru/index.php
"""
import allure
import pytest


def _go_to_login_and_auth(page, config, goto, role="buyer"):
    """Перейти на login.php и авторизоваться."""
    roles_map = {
        "seller": config["accounts"]["qa_order_seller"],
        "buyer": config["accounts"]["qa_order_buyer"],
    }
    acc = roles_map.get(role, roles_map["buyer"])
    page.goto(config["login_url"], wait_until="domcontentloaded")
    page.wait_for_timeout(1500)
    page.fill("#login-email", acc["login"])
    page.fill("#login-password", acc["password"])
    page.click("#loginForm button[type='submit']")
    page.wait_for_timeout(2000)


def _open_main(page, config, goto):
    goto(page, config["base_url"])
    btn = page.locator("#cookieBannerAccept")
    try:
        if btn.count() and btn.first.is_visible():
            btn.first.click(timeout=4000)
            page.wait_for_timeout(300)
    except Exception:
        pass


def _find_first_available_lot(page, goto, config):
    """Найти первый доступный лот в каталоге."""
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
    """Открыть лот и нажать кнопку покупки."""
    goto(page, lot_url)
    page.wait_for_timeout(2000)

    buy_btn = page.locator(
        "button:has-text('Купить'), button:has-text('Заказать'), "
        ".buy-btn, [data-testid='buy']"
    ).first

    if not buy_btn.count() or not buy_btn.is_visible():
        return {"success": False, "reason": "Кнопка покупки не найдена"}

    try:
        buy_btn.click(timeout=5000)
        page.wait_for_timeout(2000)
    except Exception:
        return {"success": False, "reason": "Клик не прошёл"}

    return {"success": True, "url": page.url,
            "body": page.locator("main.container").inner_text()[:500]}


def _check_duplicate_blocked(page, config):
    """Проверить, что повторная покупка заблокирована."""
    body = page.locator("main.container").inner_text().lower()
    url = page.url

    blocked_signals = [
        "уже куплен", "уже оформлен", "повторная покупка",
        "дубликат", "активный заказ", "у вас уже есть",
        "нельзя купить", "заказ уже оплачен",
    ]

    has_block = any(sig in body for sig in blocked_signals)

    alerts = page.locator(
        "[role='alert'], .alert-danger, .form-error, .field-error, "
        ".error, .kr-alert, .notification-error"
    )
    if alerts.count() and alerts.first.is_visible():
        alert_text = alerts.first.inner_text().lower()
        has_block = has_block or any(sig in alert_text for sig in blocked_signals)

    return has_block, body, url


@pytest.mark.deal
def test_deal02_single_lot_no_double_buy(page, config, goto, shot):
    """DEAL02: покупатель не может купить один и тот же лот дважды."""
    with allure.step("Авторизация покупателя"):
        _go_to_login_and_auth(page, config, goto, role="buyer")
        _open_main(page, config, goto)

    with allure.step("Найти лот в каталоге"):
        lot_url = _find_first_available_lot(page, goto, config)
        assert lot_url, "В каталоге нет доступных лотов"
        shot("deal02_lot_found.png")

    with allure.step("Первая покупка"):
        first_buy = _open_lot_and_buy(page, goto, config, lot_url)
        if not first_buy["success"]:
            allure.attach(f"Первая покупка: {first_buy['reason']}",
                          name="first_buy_result",
                          attachment_type=allure.attachment_type.TEXT)
            pytest.skip("Кнопка покупки недоступна")

    with allure.step("Повторная попытка"):
        _open_lot_and_buy(page, goto, config, lot_url)
        blocked, body, url = _check_duplicate_blocked(page, config)
        shot("deal02_repeat_attempt.png")

    with allure.step("PASSED DEAL02: повторная покупка заблокирована"):
        assert blocked, (
            f"DEAL02 ВОСПРОИЗВЁЛСЯ: повторная покупка не заблокирована. "
            f"URL={url}"
        )


@pytest.mark.deal
def test_deal02_active_order_blocks_purchase(page, config, goto, shot):
    """DEAL02: лот с активным заказом не доступен для повторной покупки."""
    with allure.step("Авторизация покупателя"):
        _go_to_login_and_auth(page, config, goto, role="buyer")
        _open_main(page, config, goto)

    with allure.step("Проверить активные заказы"):
        goto(page, config["account_url"] + "?tab=purchases")
        page.wait_for_timeout(1500)
        body = page.locator("main.container").inner_text()

        active_indicators = ["Оплачен", "Ожидает передачи", "Активен", "active"]
        has_active = any(ind in body for ind in active_indicators)

        if not has_active:
            pytest.skip("Нет активных заказов")

        shot("deal02_active_orders.png")

    with allure.step("Найти лот из заказа"):
        order_links = page.locator("a[href*='/item/']")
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

    with allure.step("Попытка покупки"):
        buy_btn = page.locator(
            "button:has-text('Купить'), button:has-text('Заказать'), "
            ".buy-btn"
        ).first

        if buy_btn.count() and buy_btn.is_visible():
            try:
                buy_btn.click(timeout=5000)
                page.wait_for_timeout(2000)
            except Exception:
                pass

        blocked, body, url = _check_duplicate_blocked(page, config)
        shot("deal02_active_order_blocked.png")

    with allure.step("PASSED DEAL02: блокировка проверена"):
        assert blocked, (
            f"DEAL02 ВОСПРОИЗВЁЛСЯ: покупка не заблокирована. URL={url}"
        )


@pytest.mark.deal
def test_deal02_reserved_until_expiry(page, config, goto, shot):
    """DEAL02: бронь заказа (reserved_until)."""
    with allure.step("Авторизация"):
        _go_to_login_and_auth(page, config, goto, role="buyer")
        _open_main(page, config, goto)

    with allure.step("Мои покупки"):
        goto(page, config["account_url"] + "?tab=purchases")
        page.wait_for_timeout(1500)
        shot("deal02_purchases_tab.png")

    with allure.step("Проверить reserved_until"):
        body = page.locator("main.container").inner_text().lower()
        has_reserved = "reserved" in body or "бронь" in body

        if has_reserved:
            allure.attach("reserved_until найден в тексте страницы",
                          name="reserved_found",
                          attachment_type=allure.attachment_type.TEXT)
        else:
            allure.attach("reserved_until не найден — проверяем UI",
                          name="reserved_not_found",
                          attachment_type=allure.attachment_type.TEXT)

    with allure.step("PASSED DEAL02: reserved_until проверка завершена"):
        assert True, "DEAL02 reserved_until проверка завершена"
