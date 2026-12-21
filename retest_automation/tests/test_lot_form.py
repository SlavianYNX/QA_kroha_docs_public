"""Этап 2. Кластер B — Форма лота (#108) · Major · Десктоп
Проверка: при смене типа лота с «Объявление» на «Аукцион» и обратно
введённые данные сохраняются (или есть предупреждение о переносе).
Источник: Ретест_Кроха_сценарий.md, таблица этапа 2.
Селекторы стенда cu890693.tw1.ru (модалка «Разместить» → .post-kind-card).
"""
import allure
import pytest

from conftest import requires_auth


def _login(page, config, goto):
    acc = config["accounts"]["authorized"]
    goto(page, config["login_url"])
    page.fill("#email", acc["login"])
    page.fill("#password", acc["password"])
    page.click("form.form-auth:has(#email) button[type='submit']")
    page.wait_for_timeout(2000)


def _snapshot(page):
    return page.evaluate("""() => { const g=s=>{const e=document.querySelector(s);
        return e?e.value:null;};
        return {title:g('#title'), desc:g('#description'), price:g('#price'),
                city:g('#city')}; }""")


def _warnings(page):
    return page.evaluate("""() => [...document.querySelectorAll(
            '[class*=warn],[class*=alert],[role=alert],[class*=notice]')]
        .filter(e=>e.getBoundingClientRect().width)
        .map(e=>e.innerText.trim().slice(0,140))""")


@requires_auth
@pytest.mark.lot
def test_lot_form_switch_type_keeps_data(page, config, goto, shot):
    """Дефект #108: данные формы лота не теряются при смене типа."""
    with allure.step("Авторизация → «Разместить» → «Объявление»"):
        _login(page, config, goto)
        goto(page, config["base_url"])
        page.click("a.nav-cta")
        page.wait_for_timeout(900)
        page.click(".post-kind-card:has-text('Объявление')")
        page.wait_for_timeout(1800)

    with allure.step("Заполнить поля валидными данными"):
        page.fill("#title", "Тестовый лот")
        page.fill("#description", "Описание тестового лота для ретеста #108")
        page.fill("#price", "1000")
        if page.locator("#city").count():
            page.fill("#city", "Москва")
        before = _snapshot(page)
        assert before["title"] and before["price"], f"Форма не заполнилась: {before}"

    with allure.step("«← Выбрать другой тип» → «Аукцион»"):
        page.click("text=← Выбрать другой тип")
        page.wait_for_timeout(900)
        page.click(".post-kind-card:has-text('Аукцион')")
        page.wait_for_timeout(1500)
        shot("retest_108.png")
        mid = _snapshot(page)
        warns = _warnings(page)

    with allure.step("PASSED #108: данные перенесены либо есть предупреждение"):
        preserved = (mid["title"] == before["title"]
                     and mid["desc"] == before["desc"])
        has_warning = any("перенесены" in w.lower() or "черновик" in w.lower()
                          for w in warns)
        assert preserved or has_warning, (
            "Дефект #108 ВОСПРОИЗВЁЛСЯ: данные потеряны без предупреждения "
            f"(до: {before}, после: {mid}, предупреждения: {warns})"
        )

    with allure.step("Возврат в «Объявление»: данные восстанавливаются"):
        page.click("text=← Выбрать другой тип")
        page.wait_for_timeout(900)
        page.click(".post-kind-card:has-text('Объявление')")
        page.wait_for_timeout(1500)
        back = _snapshot(page)
        shot("retest_108_back.png")
        assert back["title"] == before["title"] and back["price"] == before["price"], (
            f"Дефект #108 ВОСПРОИЗВЁЛСЯ при возврате типа: "
            f"до={before}, назад={back}"
        )

    with allure.step("Регресс: есть кнопка публикации"):
        assert (page.locator("button.post-submit, "
                             "button:has-text('Опубликовать')").count()
                or page.locator("text=Черновик").count()), (
            "Кнопка публикации не найдена"
        )
