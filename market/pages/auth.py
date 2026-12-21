"""Вход, выход, проверка сессии."""
from __future__ import annotations

from playwright.sync_api import Page

from market import settings
from market.pages.base import BasePage


class AuthPage(BasePage):
    LOGIN_TRIGGER = "a.nav-auth:visible, .bottom-nav-item:has-text('Войти'):visible"
    USER_MENU = (".nav-user:visible, a[href*='logout']:visible, "
                 "a[href*='account.php']:visible, "
                 ".bottom-nav-item:has-text('Кабинет'):visible")

    def __init__(self, page: Page):
        super().__init__(page)

    def is_logged_in(self) -> bool:
        try:
            if self.page.locator("#login-email:visible, #email:visible").count():
                return False
            if self.page.locator(self.LOGIN_TRIGGER).count():
                return False
            return bool(self.page.locator(self.USER_MENU).count())
        except Exception:
            return False

    def open_login(self) -> "AuthPage":
        self.goto(settings.BASE_URL)
        if self.is_logged_in():
            return self
        trigger = self.page.locator(self.LOGIN_TRIGGER)
        if trigger.count():
            trigger.first.click(timeout=5000)
            self.page.wait_for_timeout(400)
        modal = self.page.locator("#loginModal")
        if modal.count():
            try:
                modal.first.wait_for(state="visible", timeout=5000)
            except Exception:
                pass
        return self

    def login(self, login: str, password: str, attempts: int = 3,
              raise_on_fail: bool = True) -> bool:
        last = ""
        for attempt in range(attempts):
            try:
                self.goto(settings.BASE_URL)
                if self.is_logged_in():
                    return True
                self.open_login()
                email = self.page.locator("#login-email:visible, #email:visible").first
                pwd = self.page.locator("#login-password:visible, #password:visible").first
                if not email.count() or not pwd.count():
                    last = f"поля входа не найдены (URL={self.page.url})"
                else:
                    email.fill(login)
                    pwd.fill(password)
                    submit = self.page.locator(
                        "#loginModal button[type='submit']:visible, "
                        "form:has(#login-email) button[type='submit']:visible").first
                    if submit.count():
                        submit.click()
                    else:
                        pwd.press("Enter")
                    self.page.wait_for_timeout(1500)
                    if self.is_logged_in():
                        return True
                    last = "после отправки вход не подтверждён"
            except Exception as exc:  # стенд нестабилен
                last = f"{type(exc).__name__}: {exc}"
            self.page.wait_for_timeout(500 * (attempt + 1))
        if raise_on_fail:
            raise AssertionError(f"не удалось войти: {last}")
        return False

    def login_as(self, role: str) -> "AuthPage":
        acc = settings.account(role)
        self.login(acc["login"], acc["password"])
        return self

    def logout(self) -> "AuthPage":
        link = self.page.locator("a[href*='logout']:visible")
        if link.count():
            link.first.click()
            self.page.wait_for_timeout(600)
        return self
