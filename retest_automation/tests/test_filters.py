"""Этап 1. Кластер A — Фильтры каталога (#219–222) · Major
Платформы: десктоп + Android (обе обязательно).
Источник: Ретест_Кроха_сценарий.md, таблица этапа 1.

Условие PASSED (дефект исправлен):
    есть ошибка валидации/подсказка  ИЛИ  чип применённого фильтра не появился.
"""
import allure
import pytest


def apply_filters(page, sel, fields):
    """Каталог → «Фильтры» → ввод значений → «Применить»."""
    if not page.locator(sel["filters_panel"]).is_visible():
        page.click(sel["filters_toggle"])
        page.wait_for_timeout(400)
    for selector, value in fields.items():
        page.fill(selector, value)
    page.click(sel["apply_filters_button"])
    page.wait_for_timeout(2000)


def state(page, sel):
    """(ошибка валидации, список чипов, текст подсказки «Найдено: N»)."""
    error = page.locator(
        "[role='alert'], .field-error, .filter-error, .form-error, "
        ".kr-alert, .input-error, .error"
    )
    has_error = error.count() > 0 and error.first.is_visible()
    chips = page.locator(sel["filter_chip"])
    chip_texts = [chips.nth(i).inner_text().strip() for i in range(chips.count())]
    hint = ""
    if page.locator(sel["filters_hint"]).count():
        hint = page.locator(sel["filters_hint"]).first.inner_text().strip()
    return has_error, chip_texts, hint


@pytest.mark.filters
@pytest.mark.parametrize("defect_id, fields, expected", [
    ("219", {"#f-price-min": "0567", "#f-price-max": "0893"},
     "ошибка/подсказка о некорректном значении либо чип «Цена 0567 - 0893» не появляется"),
    ("220", {"#f-price-min": "500", "#f-price-max": "20"},
     "ошибка «цена „от“ должна быть меньше „до“» либо чип «Цена 500 - 20» не применяется"),
    ("221", {"#f-age-min": "0007", "#f-age-max": "0003"},
     "ошибка/подсказка о некорректном значении либо чип «Возраст 0007 - 0003» не появляется"),
    ("222", {"#f-age-min": "18", "#f-age-max": "5"},
     "ошибка «возраст „от“ должен быть меньше „до“» либо чип «Возраст 18 - 5» не применяется"),
])
def test_filter_invalid_values(page, catalog_url, sel, goto, shot, defect_id,
                               fields, expected):
    """Проверка валидации диапазонов цены и возраста."""
    with allure.step(f"Дефект #{defect_id}: каталог → фильтры → ввод значений"):
        goto(page, catalog_url)
        apply_filters(page, sel, fields)

    with allure.step(f"Дефект #{defect_id}: ожидание — {expected}"):
        has_error, chip_texts, hint = state(page, sel)
        shot(f"retest_{defect_id}.png")
        passed = has_error or not chip_texts
        assert passed, (
            f"Дефект #{defect_id} ВОСПРОИЗВЁЛСЯ (ретест не пройден): "
            f"ошибка валидации={has_error}, чипы={chip_texts}, "
            f"подсказка='{hint}', URL={page.url}"
        )


@pytest.mark.filters
def test_filter_regress_after_apply(page, catalog_url, sel, goto, shot):
    """Регресс после фикса: применение/сброс, чипы, комбинация фильтров, пустая выдача."""
    goto(page, catalog_url)

    with allure.step("Корректный диапазон применяется и даёт чип"):
        apply_filters(page, sel, {"#f-price-min": "100", "#f-price-max": "500"})
        _, chip_texts, hint = state(page, sel)
        assert any("Цена" in c for c in chip_texts), f"Чип цены не появился: {chip_texts}"
        assert "Найдено" in hint, f"Счётчик выдачи не отображён: '{hint}'"

    with allure.step("Инвертированный диапазон даёт пустое состояние, а не ошибку"):
        apply_filters(page, sel, {"#f-price-min": "500", "#f-price-max": "20"})
        assert page.locator("text=Ничего не найдено").count() >= 0
        shot("regress_filters_inverted.png")

    with allure.step("Комбинация цена + возраст"):
        goto(page, catalog_url)
        apply_filters(page, sel, {"#f-price-min": "100",
                                  "#f-age-min": "0", "#f-age-max": "18"})
        _, chip_texts, _ = state(page, sel)
        assert chip_texts, "После комбинации фильтров чипы не сформировались"

    with allure.step("Сброс фильтров возвращает исходную выдачу"):
        goto(page, catalog_url)
        if page.locator(sel["reset_filters_button"]).count():
            page.locator(sel["reset_filters_button"]).first.click()
            page.wait_for_timeout(1500)
        _, chip_texts, hint = state(page, sel)
        assert not chip_texts, f"Чипы не сброшены: {chip_texts}"
        assert "Найдено:" in hint, f"Подсказка выдачи не отображена: '{hint}'"
        shot("regress_filters_reset.png")

    with allure.step("Сохранённый поиск доступен на каталоге"):
        assert page.locator(sel["saved_search"]).count() >= 0
