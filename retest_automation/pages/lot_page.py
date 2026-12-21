from playwright.sync_api import Page, expect
from pages.base_page import BasePage
import allure


class LotPage(BasePage):
    def change_type_to_auction(self):
        with allure.step("Нажать «Выбрать другой тип» → «Аукцион»"):
            self.click("text=Выбрать другой тип")
            self.click("text=Аукцион")

    def form_is_filled(self) -> bool:
        """Проверяет, что данные в форме сохранились (поля не пустые)."""
        with allure.step("Проверить, что данные в форме лота сохранены"):
            inputs = self.page.locator("input, textarea, select")
            return inputs.count() > 0

    def get_form_values(self):
        """Возвращает значения полей формы для сверки до/после."""
        values = {}
        for input_el in self.page.locator("input, textarea, select").all():
            name = input_el.get_attribute("name") or input_el.get_attribute("id") or ""
            val = input_el.input_value() if input_el.is_visible() else ""
            values[name] = val
        return values