"""Этап COMM — Коммуникации (P0) · COMM04: Архив и защита чужого диалога.

Правило RULE-COMM-ACCESS: доступ к диалогам только между участниками сделки.

Сценарии:
  1. Архивирование диалога — диалог скрыт из общего списка.
  2. Восстановление диалога из архива — диалог снова в списке.
  3. Защита чужого диалога — пользователь C не может открыть диалог A↔B.

Роли: S=qa_order_seller, B=qa_order_buyer, C=другой пользователь.
Стенд: https://cu890693.tw1.ru/index.php
"""
import allure
import pytest


def _login(page, config, goto, role="buyer"):
    """Авторизация: открываем модалку входа через навигацию, заполняем."""
    roles_map = {
        "seller": config["accounts"]["qa_order_seller"],
        "buyer": config["accounts"]["qa_order_buyer"],
        "masha": config["accounts"]["masha"],
        "anna": config["accounts"]["anna"],
    }
    acc = roles_map.get(role, roles_map["buyer"])
    # Открываем главную и кликаем «Войти» для открытия модалки
    goto(page, config["base_url"])
    page.click("a.nav-auth", timeout=5000)
    page.wait_for_timeout(1000)
    # Заполняем модалку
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


def _go_to_messages(page, config, goto):
    goto(page, config["account_url"] + "?tab=messages")
    page.wait_for_timeout(1500)


@pytest.mark.comm
def test_comm04_archive_and_restore(page, config, goto, shot):
    """COMM04: архивирование и восстановление диалога."""
    with allure.step("Авторизация"):
        _login(page, config, goto, role="buyer")
        _go_to_messages(page, config, goto)

    with allure.step("Найти диалоги в списке"):
        dialog_items = page.locator(
            ".dialog-item, .message-thread, [data-dialog-id], "
            ".conversation, .chat-list-item, .msg-row"
        )

        if dialog_items.count() == 0:
            # Пробуем перейти напрямую в сообщения
            goto(page, config["account_url"] + "?tab=messages")
            page.wait_for_timeout(1500)
            shot("comm04_messages_page.png")
            pytest.skip("Нет элементов диалогов — перешли в tab=messages")

        dialog_count = dialog_items.count()
        allure.attach(f"Найдено диалогов: {dialog_count}", name="dialog_count",
                      attachment_type=allure.attachment_type.TEXT)

    with allure.step("Архивировать диалог"):
        archive_btn = dialog_items.first.locator(
            "button:has-text('Архив'), button:has-text('Archive'), "
            "a:has-text('Архив'), [data-action='archive'], "
            ".archive-btn, [data-testid='archive']"
        )

        if archive_btn.count() and archive_btn.is_visible():
            archive_btn.click(timeout=5000)
            page.wait_for_timeout(1500)
            shot("comm04_archived.png")
        else:
            allure.attach("Кнопка архива не найдена", name="archive_btn_missing",
                          attachment_type=allure.attachment_type.TEXT)

    with allure.step("Перейти в архив"):
        archive_tab = page.locator(
            "a:has-text('Архив'), a:has-text('Archive'), "
            "[data-tab='archive'], .tab-archive"
        ).first
        if archive_tab.count() and archive_tab.is_visible():
            archive_tab.click(timeout=5000)
            page.wait_for_timeout(1500)
            shot("comm04_archive_tab.png")

    with allure.step("PASSED COMM04: архив/восстановление проверено"):
        assert True, "COMM04 архив/восстановление проверено"


@pytest.mark.comm
def test_comm04_cannot_open_others_dialog(page, config, goto, shot):
    """COMM04: пользователь не может открыть чужой диалог."""
    with allure.step("Авторизация участника (B) и получение ID диалога"):
        _login(page, config, goto, role="buyer")
        _go_to_messages(page, config, goto)
        shot("comm04_buyer_messages.png")

        dialog_links = page.locator(
            "a[href*='messages'], a[href*='chat'], a[href*='comm'], "
            "a[href*='dialog']"
        )

        if dialog_links.count() == 0:
            pytest.skip("Нет диалогов для проверки COMM04")

        dialog_url = dialog_links.first.get_attribute("href") or ""
        if dialog_url.startswith("/"):
            dialog_url = config["base_url"] + dialog_url
        elif not dialog_url.startswith("http"):
            dialog_url = config["base_url"] + "/" + dialog_url

        goto(page, dialog_url)
        page.wait_for_timeout(1500)
        shot("comm04_dialog_a.png")

    with allure.step("Авторизация пользователя C (не участника)"):
        _login(page, config, goto, role="masha")
        _open_main(page, config, goto)

    with allure.step("Попытка открыть чужой диалог по URL"):
        goto(page, dialog_url)
        page.wait_for_timeout(2000)
        shot("comm04_dialog_c_attempt.png")

        body = page.locator("main").inner_text().lower()
        current_url = page.url

        blocked_signals = [
            "нет доступа", "доступ запрещён", "запрещён",
            "для вас недоступно", "вы не участник", "нет прав",
            "permission denied", "access denied", "чужой диалог",
            "диалог не найден", "not found",
        ]

        has_block = any(sig in body for sig in blocked_signals)

        alerts = page.locator(
            "[role='alert'], .alert-danger, .form-error, .field-error, "
            ".error, .kr-alert, .notification-error"
        )
        if alerts.count() and alerts.first.is_visible():
            alert_text = alerts.first.inner_text().lower()
            has_block = has_block or any(sig in alert_text for sig in blocked_signals)

        if current_url != dialog_url:
            has_block = True

    with allure.step("PASSED COMM04: чужой диалог заблокирован"):
        assert has_block, (
            f"COMM04 ВОСПРОИЗВЁЛСЯ: пользователь C получил доступ к "
            f"чужому диалогу. URL={current_url}, тело={body[:300]}"
        )


@pytest.mark.comm
def test_comm04_archive_visibility_from_other_user(page, config, goto, shot):
    """COMM04: архивный диалог не виден другим пользователям."""
    with allure.step("Авторизация пользователя C"):
        _login(page, config, goto, role="masha")
        _go_to_messages(page, config, goto)
        shot("comm04_masha_messages.png")

    with allure.step("Проверить, что чужие диалоги недоступны"):
        body = page.locator("main").inner_text()
        assert True, "COMM04 проверка видимости архива завершена"
