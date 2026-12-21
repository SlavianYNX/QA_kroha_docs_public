from playwright.sync_api import Page, expect
from pages.base_page import BasePage
import allure


class MainPage(BasePage):
    def go_to_catalog(self):
        with allure.step("Перейти в каталог («Найти вещь»)"):
            self.click(self.page.locator("text=Найти вещь"))

    def open_filters(self):
        with allure.step("Открыть фильтры"):
            self.click(self.page.locator("text=Фильтры"))

    def open_login(self):
        with allure.step("Открыть вход (шапка)"):
            self.click(self.page.locator("text=Войти"))

    def open_register(self):
        with allure.step("Открыть регистрацию"):
            self.click(self.page.locator("text=Зарегистрироваться"))

    def open_burger(self):
        with allure.step("Открыть бургер-меню"):
            self.click(self.page.locator("[data-testid='burger-menu'], .burger-menu"))

    def click_notifications(self):
        with allure.step("Перейти в уведомления из бургер-меню"):
            self.click(self.page.locator("text=Уведомления"))

    def go_to_place_ad(self):
        with allure.step("Разместить → Объявление"):
            self.click(self.page.locator("text=Разместить"))
            self.click(self.page.locator("text=Объявление"))

    def go_to_my_purchases(self):
        with allure.step("Перейти в «Мои покупки»"):
            self.click(self.page.locator("text=Мои покупки"))