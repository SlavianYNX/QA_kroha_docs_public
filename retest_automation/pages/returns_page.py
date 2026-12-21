from playwright.sync_api import Page, expect
from pages.base_page import BasePage
import allure


class ReturnsPage(BasePage):
    def open_return_money(self, order_id: str):
        with allure.step(f"Заказ {order_id} → «Вернуть деньги»"):
            self.click(f"text={order_id}")
            self.click("text=Вернуть деньги")

    def fill_reason(self, text: str):
        with allure.step(f"Заполнить причину возврата ({len(text)} символов)"):
            self.fill("textarea[placeholder*='Что произошло'], textarea[name='reason']", text)

    def get_char_counter_position(self) -> str:
        """Возвращает текст счётчика символов и его ближайший контекст."""
        with allure.step("Прочитать 위치 счётчика символов"):
            counter = self.page.locator(".char-counter, .counter, [data-testid='char-counter']").first
            if counter.count() == 0:
                return "не найден"
            # Определяем, под полем ли он или под кнопкой
            parent = counter.locator("..")
            return counter.inner_text()

    def reach_limit(self):
        with allure.step("Достигнуть лимита 400 символов"):
            self.fill("textarea[placeholder*='Что произошло'], textarea[name='reason']", "А" * 400)

    def is_limit_message_visible(self) -> bool:
        return self.page.is_visible("text=Достигнут лимит: 400 символов")