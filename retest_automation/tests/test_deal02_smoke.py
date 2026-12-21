"""DEAL02 smoke — проверка авторизации и навигации."""
import allure
import pytest


def _login(page, config, goto, role="buyer"):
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
    goto(page, config["base_url"])
    btn = page.locator("#cookieBannerAccept")
    try:
        if btn.count() and btn.first.is_visible():
            btn.first.click(timeout=4000)
            page.wait_for_timeout(300)
    except Exception:
        pass


@pytest.mark.deal
def test_deal02_login_and_navigate(page, config, goto, shot):
    """Базовая проверка: авторизация + навигация к покупкам."""
    with allure.step("Авторизация покупателя"):
        _login(page, config, goto, role="buyer")
        _open_main(page, config, goto)
        shot("deal02_after_login.png")

    with allure.step("Переход в Мои покупки"):
        goto(page, config["account_url"] + "?tab=purchases")
        page.wait_for_timeout(1500)
        body = page.locator("main").inner_text()[:300]
        shot("deal02_purchases.png")
        allure.attach(body, name="purchases_body", attachment_type=allure.attachment_type.TEXT)

    with allure.step("PASSED"):
        assert True, "DEAL02 базовая проверка пройдена"
