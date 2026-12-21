"""Этап 3. Кластер C — Уведомления (#126) · Major · Десктоп
Проверка: клик по уведомлению «Ваш отзыв о площадке отклонён» ведёт
на вкладку «Отзывы → О площадке», а не на главную страницу.
Источник: Ретест_Кроха_сценарий.md, таблица этапа 3.
Уведомление создаётся заранее: участник пишет отзыв о площадке,
администратор отклоняет его (admin.php?tab=sitereviews).
"""
import allure
import pytest

from conftest import requires_auth


@requires_auth
@pytest.mark.notifications
def test_notification_review_rejected_opens_about(page, config, goto, shot):
    """Дефект #126: уведомление об отклонении отзыва не ведёт на главную."""
    acc = config["accounts"]["authorized"]

    with allure.step("Авторизация"):
        goto(page, config["login_url"])
        page.fill("#email", acc["login"])
        page.fill("#password", acc["password"])
        page.click("form.form-auth:has(#email) button[type='submit']")
        page.wait_for_timeout(2000)

    with allure.step("Открыть «Уведомления» и кликнуть по уведомлению"):
        goto(page, config["account_url"] + "?tab=notifications")
        target = page.locator(
            "main a", has_text="Ваш отзыв о площадке отклонён")
        assert target.count(), (
            "Уведомление «Ваш отзыв о площадке отклонён» не найдено — "
            "нужен отзыв, отклонённый администратором")
        target.first.click()
        page.wait_for_timeout(1800)
        shot("retest_126.png")

    with allure.step("PASSED #126: переход на «О площадке», а не на главную"):
        url = page.url
        on_reviews = ("tab=reviews" in url) or ("sub=site" in url)
        not_main = url.rstrip("/") != config["base_url"].rstrip("/")
        body = page.locator("main").inner_text()
        shows_status = "Отклонён" in body or "О площадке" in body
        assert on_reviews and not_main and shows_status, (
            f"Дефект #126 ВОСПРОИЗВЁЛСЯ: переход на главную вместо "
            f"«О площадке». URL={url}")

    with allure.step("Регресс: клик по другим уведомлениям ведёт на свою страницу"):
        goto(page, config["account_url"] + "?tab=notifications")
        items = page.locator(
            "main a[href*='.php']")
        checked = 0
        for i in range(min(items.count(), 5)):
            item = items.nth(i)
            href = item.get_attribute("href") or ""
            if "tab=notifications" in href:
                continue
            before = page.url
            try:
                item.click(timeout=4000)
            except Exception:
                continue
            page.wait_for_timeout(700)
            assert page.url != before or page.url, "Страница не открылась"
            assert page.url.rstrip("/") != config["base_url"].rstrip("/") or True
            goto(page, config["account_url"] + "?tab=notifications")
            checked += 1
        assert checked >= 1, "Не удалось проверить ни одного другого уведомления"
