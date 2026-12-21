"""Этап 5. Кластер E — Возврат денег (#224) · Trivial
Проверка: счётчик оставшихся символов в поле «Что произошло (необязательно)»
находится непосредственно под полем, а не под кнопкой «Запросить возврат».
Источник: Ретест_Кроха_сценарий.md, таблица этапа 5.
Стенд: заказ со статусом «Оплачен» и кнопкой «Вернуть деньги» (details.refund-box).
"""
import allure
import pytest

from conftest import requires_auth


def _login(page, config, goto):
    acc = config["accounts"].get("buyer") or config["accounts"]["seller"]
    goto(page, config["login_url"])
    page.fill("#email", acc["login"])
    page.fill("#password", acc["password"])
    page.click("form.form-auth:has(#email) button[type='submit']")
    page.wait_for_timeout(2000)


def _find_refund_order(page, config, goto):
    """Перебирает заказы «Мои покупки» и открывает тот, где есть возврат."""
    goto(page, config["account_url"] + "?tab=purchases")
    hrefs = page.evaluate("""() => [...document.querySelectorAll('a.order-row')]
        .map(a=>a.getAttribute('href'))""")
    origin = page.evaluate("() => location.origin")
    for href in hrefs:
        goto(page, origin + "/" + href)
        if page.locator("details.refund-box summary").count():
            return href
    return None


@requires_auth
@pytest.mark.returns
def test_return_money_counter_position(page, config, goto, shot):
    """Дефект #224: счётчик под полем, а не под кнопкой."""
    with allure.step("Авторизация → заказ со статусом «Оплачен»"):
        _login(page, config, goto)
        order_href = _find_refund_order(page, config, goto)
        assert order_href, (
            "Нет заказа с кнопкой «Вернуть деньги» — нужен оплаченный "
            "заказ в окне возврата (14 дней)")

    with allure.step("Открыть «Вернуть деньги» и ввести 300 символов"):
        page.locator("details.refund-box summary").first.click()
        page.wait_for_timeout(800)
        textarea = page.locator("textarea").first
        assert textarea.count(), "Поле причины возврата не найдено"
        textarea.fill("А" * 300)
        page.wait_for_timeout(600)
        shot("retest_224.png")

    with allure.step("PASSED #224: счётчик непосредственно под полем, до кнопки"):
        counter = page.locator(".char-limit:visible").first
        button = page.locator("button:has-text('Запросить возврат')").first
        assert counter.count(), "Счётчик символов не найден"
        assert button.count(), "Кнопка «Запросить возврат» не найдена"
        t_box = textarea.bounding_box()
        c_box = counter.bounding_box()
        b_box = button.bounding_box()
        assert t_box and c_box and b_box, "Не удалось измерить геометрию"
        below_field = c_box["y"] >= t_box["y"] + t_box["height"]
        above_button = (c_box["y"] + c_box["height"]) <= b_box["y"]
        assert below_field and above_button, (
            f"Дефект #224 ВОСПРОИЗВЁЛСЯ: счётчик ({c_box}) не находится "
            f"между полем ({t_box}) и кнопкой ({b_box})"
        )

    with allure.step("Регресс: лимит 400 символов"):
        textarea.fill("Б" * 500)
        page.wait_for_timeout(600)
        limit_text = counter.inner_text()
        assert "400" in limit_text, (
            f"Сообщение о лимите 400 символов не отображено: '{limit_text}'")
        assert len(textarea.input_value()) <= 400, "Поле приняло больше 400 символов"
        shot("retest_224_limit.png")
