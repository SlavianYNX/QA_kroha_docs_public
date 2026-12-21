"""Страница регистрации (register.php)."""
from __future__ import annotations

from playwright.sync_api import Page

from market import settings
from market.pages.base import BasePage

ORIGIN = settings.BASE_URL.split("/index.php")[0]


class RegisterPage(BasePage):
    def __init__(self, page: Page):
        super().__init__(page)

    def open(self) -> "RegisterPage":
        self.goto(f"{ORIGIN}/register.php", 600)
        return self

    def fill(self, name: str = "", email: str = "", city: str = "",
             password: str = "", password2: str | None = None,
             agree: bool = True) -> "RegisterPage":
        if name:
            self.page.fill("#name", name)
        if email:
            self.page.fill("#email", email)
        if city:
            self.page.fill("#city", city)
        if password:
            self.page.fill("#password", password)
            self.page.fill("#password2", password if password2 is None else password2)
        if agree:
            box = self.page.locator("form:has(#name) input[name=agree]")
            if box.count() and not box.first.is_checked():
                box.first.check()
        return self

    def submit(self, wait: int = 1200) -> "RegisterPage":
        self.page.click("form:has(#name) button[type=submit]")
        self.page.wait_for_timeout(wait)
        return self

    def invalid_fields(self) -> int:
        return int(self.page.evaluate(
            "() => [...document.querySelectorAll('form:has(#name) :invalid')].length"))

    def errors(self) -> list[str]:
        return self.page.evaluate("""() => [...document.querySelectorAll(
            '.field-error,.alert,[role=alert],.form-error,[class*=error-text]')]
            .filter(e => e.offsetParent !== null && (e.innerText || '').trim())
            .map(e => e.innerText.trim())""")

    def meter(self) -> str:
        try:
            return self.page.locator(".pass-meter-score").first.inner_text().strip()
        except Exception:
            return ""

    def value(self, selector: str) -> str:
        try:
            return self.page.locator(selector).first.input_value()
        except Exception:
            return ""

    def char_counter(self, selector: str) -> str:
        """Текст счётчика, привязанного к полю через aria-describedby."""
        return self.page.evaluate("""(sel) => {
            const el = document.querySelector(sel);
            if (!el) return '';
            const id = el.getAttribute('aria-describedby');
            if (!id) return '';
            const c = document.getElementById(id.split(' ')[0]);
            return c ? c.innerText.trim() : '';
        }""", selector)
