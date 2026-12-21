from playwright.sync_api import Page, expect
from pages.base_page import BasePage
import allure


class NotificationsPage(BasePage):
    def open_notification(self, text_contains: str):
        with allure.step(f"Кликнуть по уведомлению: {text_contains}"):
            self.page.locator(f"text={text_contains}").first.click()

    def is_on_about_page(self) -> bool:
        """Ожидаемый переход на страницу «О площадке», а не на главную."""
        with allure.step("Проверить, что открыта страница «О площадке»"):
            return "about" in self.page.url or self.page.is_visible("text=О площадке")

    def click_other_notifications(self, count: int = 3):
        """Регресс: клик по другим типам уведомлений."""
        with allure.step(f"Регресс: клик по {count} другим уведомлениям"):
            items = self.page.locator(".notification-item, [data-testid='notification']").all()
            for item in items[:count]:
                item.click()
                self.page.go_back()