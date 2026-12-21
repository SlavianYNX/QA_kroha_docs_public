from playwright.sync_api import Page, expect
import allure


class BasePage:
    def __init__(self, page: Page, base_url: str):
        self.page = page
        self.base_url = base_url

    def open(self, path: str = "/"):
        with allure.step(f"Открыть страницу {self.base_url}{path}"):
            self.page.goto(f"{self.base_url}{path}")

    def click(self, selector: str):
        with allure.step(f"Клик по {selector}"):
            self.page.click(selector)

    def fill(self, selector: str, value: str):
        with allure.step(f"Заполнить {selector} значением '{value}'"):
            self.page.fill(selector, value)

    def is_visible(self, selector: str) -> bool:
        return self.page.is_visible(selector)

    def wait_for_selector(self, selector: str):
        self.page.wait_for_selector(selector)

    def screenshot_on_fail(self, name: str):
        self.page.screenshot(path=f"results/{name}.png", full_page=True)