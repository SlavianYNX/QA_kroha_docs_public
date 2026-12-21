from playwright.sync_api import Page, expect
from pages.base_page import BasePage
import allure


class AuthPage(BasePage):
    def login(self, login: str, password: str):
        with allure.step(f"Авторизация под {login}"):
            self.fill("input[name='login'], input[type='email'], input[placeholder*='Логин']", login)
            self.fill("input[name='password'], input[type='password'], input[placeholder*='Пароль']", password)
            self.click("text=Войти, button[type='submit']")

    def toggle_eye_icon(self):
        with allure.step("Нажать на иконку «Глаз» (показать/скрыть пароль)"):
            self.click("[data-testid='eye-icon'], .eye, .password-toggle")

    def eye_icon_has_transparent_background(self) -> bool:
        """Проверка, что фон иконки Глаз прозрачный (#214, #215)."""
        with allure.step("Проверить прозрачность фона иконки Глаз"):
            el = self.page.locator("[data-testid='eye-icon'], .eye, .password-toggle").first
            if el.count() == 0:
                return False
            bg = el.evaluate("el => getComputedStyle(el).backgroundColor")
            return bg in ("rgba(0, 0, 0, 0)", "transparent")

    def enter_wrong_password(self):
        with allure.step("Ввести неверный пароль (регресс #214/#215)"):
            self.fill("input[type='password']", "WrongPassword123!")
            self.click("text=Войти")