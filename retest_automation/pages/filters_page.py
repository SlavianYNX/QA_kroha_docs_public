from playwright.sync_api import Page, expect
from pages.base_page import BasePage
import allure


class FiltersPage(BasePage):
    def set_price_from(self, value: str):
        with allure.step(f"Цена от = {value}"):
            self.fill("[name='priceFrom'], [placeholder*='Цена от']", value)

    def set_price_to(self, value: str):
        with allure.step(f"Цена до = {value}"):
            self.fill("[name='priceTo'], [placeholder*='Цена до']", value)

    def set_age_from(self, value: str):
        with allure.step(f"Возраст от = {value}"):
            self.fill("[name='ageFrom'], [placeholder*='Возраст от']", value)

    def set_age_to(self, value: str):
        with allure.step(f"Возраст до = {value}"):
            self.fill("[name='ageTo'], [placeholder*='Возраст до']", value)

    def apply(self):
        with allure.step("Нажать «Применить»"):
            self.click("text=Применить")

    def reset(self):
        with allure.step("Нажать «Сбросить»"):
            self.click("text=Сбросить")

    def has_error(self) -> bool:
        return self.page.is_visible(".error, .error-message, [role='alert']")

    def has_chip(self, text: str) -> bool:
        return self.page.is_visible(f".chip, .filter-chip:has-text('{text}')")

    def get_error_text(self) -> str:
        locator = self.page.locator(".error, .error-message, [role='alert']").first
        return locator.inner_text() if locator.count() > 0 else ""

    def get_chip_text(self) -> str:
        locator = self.page.locator(".chip, .filter-chip").first
        return locator.inner_text() if locator.count() > 0 else ""