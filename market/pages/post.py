"""Форма размещения лота: открытие, заполнение, ошибки."""
from __future__ import annotations

from playwright.sync_api import Page

from market import settings
from market.pages.base import BasePage


class PostPage(BasePage):
    def __init__(self, page: Page):
        super().__init__(page)

    def open(self, kind: str = "Объявление") -> "PostPage":
        for _ in range(4):
            try:
                self.goto(settings.BASE_URL, 400)
                cta = self.page.locator("a.nav-cta:visible")
                if cta.count():
                    cta.first.click(timeout=5000)
                    self.page.wait_for_timeout(600)
                if self.page.locator("#loginModal[open]").count():
                    raise AssertionError("нужен вход: открылась модалка логина")
                card = self.page.locator(f".post-kind-card:has-text('{kind}')")
                if not card.count():
                    card = self.page.locator(".post-kind-card").first
                if card.count():
                    card.wait_for(state="visible", timeout=5000)
                    card.click(timeout=5000)
                    self.page.wait_for_timeout(700)
                restart = self.page.locator("button:has-text('Начать заново')")
                if restart.count() and restart.first.is_visible():
                    restart.first.click(timeout=3000)
                    self.page.wait_for_timeout(500)
                if self.page.locator("#title").count():
                    try:
                        self.page.locator("#title").first.wait_for(state="visible", timeout=4000)
                    except Exception:
                        pass
                    return self
            except AssertionError:
                raise
            except Exception:
                self.page.wait_for_timeout(700)
        raise AssertionError(f"форма размещения не открылась (URL={self.page.url})")

    def fill(self, title: str = "", description: str = "", price: str = "500",
             city: str = "Москва", age_min: str = "0", age_max: str = "3",
             kind: str = "advert", category: str = "", condition: str = "") -> "PostPage":
        if title:
            self.page.fill("#title", title)
        # Описание — минимум 20 символов
        if description:
            self.page.fill("#description", description)
        price_sel = "#start_price" if kind == "auction" else "#price"
        if self.has(price_sel) and price:
            self.page.fill(price_sel, price)
        if self.has("#category") and category:
            self.page.select_option("#category", category)
        if self.has("#condition_label") and condition:
            self.page.select_option("#condition_label", condition)
        if self.has("#city") and city:
            self.page.fill("#city", city)
        if self.has("#age_min") and age_min is not None:
            self.page.fill("#age_min", age_min)
        if self.has("#age_max") and age_max is not None:
            self.page.fill("#age_max", age_max)
        return self

    def submit(self, wait: int = 1200) -> "PostPage":
        self.page.click("button.post-submit")
        self.page.wait_for_timeout(wait)
        return self

    def errors(self) -> list[str]:
        return self.page.evaluate("""() => [...document.querySelectorAll(
            '.field-error,.alert,[role=alert],.photo-dropzone-error,'
            + '[id*=error],[class*=error-text]')]
            .filter(e => e.getBoundingClientRect().width && e.innerText.trim())
            .map(e => e.innerText.trim())""")

    def field_state(self, selector: str) -> dict:
        return self.page.evaluate("""(sel) => {
            const e = document.querySelector(sel);
            if (!e) return {len: 0, aria: null, border: '', value: ''};
            const s = getComputedStyle(e);
            return {len: String(e.value).length, aria: e.getAttribute('aria-invalid'),
                    border: s.borderColor, value: e.value};
        }""", selector)
