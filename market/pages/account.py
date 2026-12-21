"""Личный кабинет: профиль, вкладки, счётчики."""
from __future__ import annotations

from playwright.sync_api import Page

from market import settings
from market.pages.base import BasePage

ORIGIN = settings.BASE_URL.split("/index.php")[0]


class AccountPage(BasePage):
    def __init__(self, page: Page):
        super().__init__(page)

    def open(self, tab: str = "") -> "AccountPage":
        url = f"{ORIGIN}/account.php" + (f"?tab={tab}" if tab else "")
        self.goto(url, 700)
        return self

    def is_login_screen(self) -> bool:
        return bool(self.page.locator("#login-email:visible, #loginModal[open]").count())

    def tabs(self) -> list[str]:
        return self.page.evaluate("""() => [...document.querySelectorAll('a[href*="tab="]')]
            .map(a => a.innerText.trim()).filter(Boolean)""")

    def update_profile(self, name: str | None = None, city: str | None = None) -> "AccountPage":
        if name is not None:
            self.page.fill("#pname", name)
        if city is not None:
            self.page.fill("#pcity", city)
        form = self.page.locator("form:has(#pname)")
        form.locator("button[type=submit]").first.click()
        self.page.wait_for_timeout(1000)
        return self

    def profile_values(self) -> dict:
        return self.page.evaluate("""() => ({
            name: (document.querySelector('#pname') || {}).value || '',
            city: (document.querySelector('#pcity') || {}).value || ''})""")

    def alerts(self) -> list[str]:
        """Возвращает только ошибки, игнорируя success/сообщения 'Сохранено'."""
        return self.page.evaluate("""() => [...document.querySelectorAll(
            '.alert,[role=alert],.field-error,[class*=error]')]
            .filter(e => e.offsetParent !== null && (e.innerText || '').trim())
            .map(e => e.innerText.trim())
            .filter(t => !/сохранен|success|ok|готов|успех/i.test(t))""")

    def logout(self) -> "AccountPage":
        """Выход через форму logout.php (кнопка в скрытом меню, GET не завершает сессию)."""
        submitted = self.page.evaluate("""() => {
            const f = document.querySelector("form[action*='logout']");
            if (!f) return false;
            f.submit();
            return true; }""")
        if not submitted:
            self.page.goto(ORIGIN + "/logout.php", wait_until="domcontentloaded")
        self.page.wait_for_timeout(1200)
        return self
