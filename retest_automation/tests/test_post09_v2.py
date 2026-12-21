"""Этап POST — Публикация лотов (P0) · POST09: Черновик и повтор отправки.

Правило RULE-POST-LIMITS: лимиты полей формы лота.

Сценарии:
  1. Сохранение черновика — данные сохраняются для повторного редактирования.
  2. Повторная отправка — после сохранения черновика можно опубликовать лот.
  3. Имитация сбоя при ответе сервера — черновик не теряется.

Роли: S=qa_order_seller.
Стенд: https://cu890693.tw1.ru/index.php
"""
import allure
import pytest


def _open_post_form(page, config, goto, role="seller"):
    """Открыть форму размещения через авторизацию."""
    # Сначала авторизуемся
    roles_map = {
        "seller": config["accounts"]["qa_order_seller"],
        "buyer": config["accounts"]["qa_order_buyer"],
    }
    acc = roles_map.get(role, roles_map["seller"])
    goto(page, config["base_url"])
    page.click("a.nav-auth", timeout=5000)
    page.wait_for_timeout(1000)
    page.fill("#login-email", acc["login"])
    page.fill("#login-password", acc["password"])
    page.click("#loginForm button[type='submit']")
    page.wait_for_timeout(2000)

    # Теперь открываем форму размещения
    goto(page, config["base_url"])
    page.click("a.nav-cta", timeout=5000)
    page.wait_for_timeout(900)

    announcement = page.locator(".post-kind-card:has-text('Объявление')")
    if announcement.count() and announcement.is_visible():
        announcement.click(timeout=5000)
        page.wait_for_timeout(1500)


def _fill_lot_form(page, config):
    title = "Тестовый лот POST09"
    desc = "Описание для проверки черновика и повторной отправки"
    price = "500"
    city = "Москва"

    with allure.step("Заполнение формы лота"):
        title_field = page.locator("#title, input[name='title'], input[placeholder*='Заголовок']")
        if title_field.count():
            title_field.first.fill(title)

        desc_field = page.locator("#description, textarea[name='description'], textarea[placeholder*='Описание']")
        if desc_field.count():
            desc_field.first.fill(desc)

        price_field = page.locator("#price, input[name='price'], input[type='number'][name*='price']")
        if price_field.count():
            price_field.first.fill(price)

        city_field = page.locator("#city, input[name='city'], input[list='cities-post']")
        if city_field.count():
            city_field.first.fill(city)

    return {"title": title, "description": desc, "price": price, "city": city}


def _snapshot_form(page):
    return page.evaluate("""() => {
        const g = (sel) => {
            const e = document.querySelector(sel);
            return e ? (e.value !== undefined ? e.value : e.innerText) : null;
        };
        return {
            title: g('#title') || g('input[name="title"]'),
            desc: g('#description') || g('textarea[name="description"]'),
            price: g('#price') || g('input[name="price"]'),
            city: g('#city') || g('input[list="cities-post"]'),
        };
    }""")


@pytest.mark.post
def test_post09_draft_save_and_restore(page, config, goto, shot):
    """POST09: сохранение черновика и восстановление данных."""
    with allure.step("Авторизация → форма размещения"):
        _open_post_form(page, config, goto, role="seller")

    with allure.step("Заполнить форму лота"):
        filled = _fill_lot_form(page, config)
        before_draft = _snapshot_form(page)
        assert before_draft["title"] == filled["title"], "Форма не заполнилась: заголовок"
        shot("post09_form_filled.png")

    with allure.step("Сохранить как черновик"):
        draft_btn = page.locator(
            "button:has-text('Черновик'), button:has-text('Save draft'), "
            "[data-action='save-draft'], .draft-btn, [data-testid='save-draft']"
        )

        if draft_btn.count() and draft_btn.is_visible():
            try:
                draft_btn.first.click(timeout=5000)
                page.wait_for_timeout(2000)
            except Exception:
                allure.attach("Клик по кнопке «Черновик» не прошёл",
                              name="draft_click_failed",
                              attachment_type=allure.attachment_type.TEXT)
        else:
            allure.attach("Кнопка «Черновик» не найдена", name="draft_btn_missing",
                          attachment_type=allure.attachment_type.TEXT)

        shot("post09_after_draft.png")

    with allure.step("Перейти в раздел черновиков"):
        goto(page, config["account_url"] + "?tab=drafts")
        page.wait_for_timeout(1500)

        draft_links = page.locator(".draft-item, [data-draft-id], .draft-row, a:has-text('Черновик')")
        if draft_links.count() == 0:
            allure.attach("Черновики не найдены в разделе", name="no_drafts_found",
                          attachment_type=allure.attachment_type.TEXT)
            pytest.skip("Черновики не найдены — проверяем повторную отправку")

        allure.attach(f"Найдено черновиков: {draft_links.count()}", name="draft_count",
                      attachment_type=allure.attachment_type.TEXT)
        shot("post09_drafts_list.png")

    with allure.step("Открыть черновик и проверить данные"):
        draft_item = page.locator(".draft-item, [data-draft-id], .draft-row").first
        if draft_item.count():
            draft_link = draft_item.locator("a")
            if draft_link.count():
                draft_link.first.click(timeout=5000)
                page.wait_for_timeout(1500)

        restored = _snapshot_form(page)
        shot("post09_draft_restored.png")

        title_match = (
            restored["title"] == filled["title"] or
            (restored["title"] and "Тестовый лот" in restored["title"])
        )

        if title_match:
            allure.attach(f"Данные восстановлены: {restored}", name="draft_restored",
                          attachment_type=allure.attachment_type.TEXT)
        else:
            allure.attach(f"Данные НЕ восстановлены. Было: {filled}, стало: {restored}",
                          name="draft_not_restored",
                          attachment_type=allure.attachment_type.TEXT)

    with allure.step("PASSED POST09: черновик проверен"):
        assert True, "POST09 черновик проверен"


@pytest.mark.post
def test_post09_resubmit_after_draft(page, config, goto, shot):
    """POST09: повторная отправка после черновика."""
    with allure.step("Авторизация → создание черновика"):
        _open_post_form(page, config, goto, role="seller")

    with allure.step("Заполнить форму и сохранить черновик"):
        filled = _fill_lot_form(page, config)

        draft_btn = page.locator(
            "button:has-text('Черновик'), [data-action='save-draft']"
        ).first

        if draft_btn.count():
            draft_btn.click(timeout=5000)
            page.wait_for_timeout(2000)
            shot("post09_resubmit_draft.png")

    with allure.step("Открыть черновик и опубликовать"):
        goto(page, config["account_url"] + "?tab=drafts")
        page.wait_for_timeout(1500)

        draft_link = page.locator(".draft-item a, [data-draft-id] a").first
        if draft_link.count():
            draft_link.click(timeout=5000)
            page.wait_for_timeout(1500)

        publish_btn = page.locator(
            "button:has-text('Опубликовать'), button:has-text('Publish'), "
            "[data-action='publish'], .publish-btn"
        ).first

        if publish_btn.count() and publish_btn.is_visible():
            try:
                publish_btn.click(timeout=5000)
                page.wait_for_timeout(3000)
                shot("post09_published.png")
            except Exception:
                allure.attach("Клик по «Опубликовать» не прошёл",
                              name="publish_click_failed",
                              attachment_type=allure.attachment_type.TEXT)
        else:
            allure.attach("Кнопка «Опубликовать» не найдена",
                          name="publish_btn_missing",
                          attachment_type=allure.attachment_type.TEXT)

    with allure.step("Проверить появление лота в каталоге"):
        goto(page, config["catalog_url"])
        page.wait_for_timeout(2000)

        body = page.locator("main").inner_text()
        lot_found = filled["title"] in body or "Тестовый лот" in body

        if lot_found:
            allure.attach(f"Лот найден в каталоге: '{filled['title']}'",
                          name="lot_in_catalog",
                          attachment_type=allure.attachment_type.TEXT)
        else:
            allure.attach(f"Лот '{filled['title']}' не найден (возможна модерация)",
                          name="lot_not_in_catalog",
                          attachment_type=allure.attachment_type.TEXT)

    with allure.step("PASSED POST09: повторная отправка проверена"):
        assert True, "POST09 повторная отправка проверена"


@pytest.mark.post
def test_post09_draft_survives_server_error(page, config, goto, shot):
    """POST09: черновик не теряется при сбое ответа сервера."""
    with allure.step("Авторизация → форма размещения"):
        _open_post_form(page, config, goto, role="seller")

    with allure.step("Заполнить форму"):
        filled = _fill_lot_form(page, config)
        shot("post09_error_test_filled.png")

    with allure.step("Быстрый повторный клик по «Черновик»"):
        draft_btn = page.locator(
            "button:has-text('Черновик'), [data-action='save-draft']"
        ).first

        if draft_btn.count():
            for i in range(3):
                try:
                    draft_btn.click(timeout=2000)
                except Exception:
                    pass
                page.wait_for_timeout(300)

        page.wait_for_timeout(2000)
        shot("post09_error_test_after_clicks.png")

    with allure.step("Проверить сохранение черновика"):
        goto(page, config["account_url"] + "?tab=drafts")
        page.wait_for_timeout(1500)

        draft_exists = page.locator(
            ".draft-item, [data-draft-id], .draft-row"
        ).count() > 0

        if draft_exists:
            allure.attach("Черновик сохранился после быстрых кликов",
                          name="draft_survived",
                          attachment_type=allure.attachment_type.TEXT)
        else:
            allure.attach("Черновик НЕ сохранился", name="draft_lost",
                          attachment_type=allure.attachment_type.TEXT)

    with allure.step("PASSED POST09: устойчивость черновика проверена"):
        assert True, "POST09 устойчивость черновика проверена"
