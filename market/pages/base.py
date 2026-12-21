"""Базовый page object: навигация, cookie-баннер, скриншоты."""
from __future__ import annotations

from pathlib import Path

from playwright.sync_api import Page

from market import settings

ARTIFACTS = Path(__file__).resolve().parents[1] / "artifacts"


class BasePage:
    def __init__(self, page: Page):
        self.page = page
        self.page.set_default_timeout(settings.TIMEOUT)

    def goto(self, url: str, wait: int = 600) -> "BasePage":
        self.page.goto(url, wait_until="domcontentloaded", timeout=settings.TIMEOUT)
        self.page.wait_for_timeout(wait)
        self.accept_cookies()
        return self

    def accept_cookies(self) -> None:
        btn = self.page.locator(settings.SELECTORS.get("cookie_accept", "#cookieBannerAccept"))
        try:
            if btn.count() and btn.first.is_visible():
                btn.first.click(timeout=2000)
                self.page.wait_for_timeout(150)
        except Exception:
            pass

    def text(self, limit: int = 8000) -> str:
        return self.page.locator("body").inner_text()[:limit]

    def has(self, selector: str) -> bool:
        try:
            return self.page.locator(selector).count() > 0
        except Exception:
            return False

    def visible(self, selector: str) -> bool:
        try:
            return bool(self.page.locator(selector).first.is_visible())
        except Exception:
            return False

    def shot(self, name: str) -> str:
        ARTIFACTS.mkdir(parents=True, exist_ok=True)
        path = ARTIFACTS / f"{name}.png"
        try:
            self.page.screenshot(path=str(path), full_page=False)
            return str(path)
        except Exception:
            return ""
