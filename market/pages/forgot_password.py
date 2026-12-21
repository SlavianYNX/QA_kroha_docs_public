"""Страница восстановления пароля (forgot_password.php в модалке #forgotModal)."""
from __future__ import annotations

from playwright.sync_api import Page

from market import settings
from market.pages.base import BasePage


class ForgotPasswordPage(BasePage):
    """Вкладка восстановления пароля в #forgotModal.

    Структура:
        #loginModal (dialog) — форма входа
          └─ a.forgot-link[data-forgot-modal] "Забыли пароль?" → открывает #forgotModal

        #forgotModal (dialog) — форма восстановления
          ├─ #forgotForm (form.form-auth)
          │   ├─ #forgot-email (input[type=email])
          │   └─ button[type=submit] "Отправить ссылку"
          ├─ #forgotError (div.alert-error, hidden)
          ├─ #forgotSuccess (div.alert-ok, hidden)
          └─ button.auth-switch[data-forgot-back] "← Вернуться ко входу"
    """

    LOGIN_TRIGGER = "a.nav-auth:visible, .bottom-nav-item:has-text('Войти'):visible"
    FORGOT_LINK = 'a.forgot-link[data-forgot-modal]'
    FORGOT_MODAL = "#forgotModal"
    FORM = "#forgotForm"
    EMAIL = "#forgot-email"
    SUBMIT = 'form#forgotForm button[type="submit"]'
    ERROR = "#forgotError"
    SUCCESS = "#forgotSuccess"
    BACK_BUTTON = 'button.auth-switch[data-forgot-back]'

    def __init__(self, page: Page):
        super().__init__(page)

    def open(self) -> "ForgotPasswordPage":
        """Открыть модалку входа и перейти на вкладку восстановления."""
        self.goto(settings.BASE_URL)
        # Открываем модалку входа
        trigger = self.page.locator(self.LOGIN_TRIGGER)
        if trigger.count():
            trigger.first.click(timeout=5000)
        # Ждём появления модалки входа
        self.page.locator("#loginModal").wait_for(state="visible", timeout=5000)
        # Переключаемся на вкладку восстановления
        self._switch_to_forgot()
        return self

    def _switch_to_forgot(self) -> "ForgotPasswordPage":
        """Переключить модалку на вкладку восстановления пароля."""
        # Клик по ссылке "Забыли пароль?"
        forgot_link = self.page.locator(self.FORGOT_LINK)
        if forgot_link.count():
            forgot_link.first.click(timeout=5000)
        else:
            # Альтернатива: модалка forgot уже открыта (URL ?auth=forgot)
            pass
        # Ждём появления формы forgot
        self.page.locator(self.FORM).wait_for(state="visible", timeout=5000)
        return self

    def fill_email(self, email: str) -> "ForgotPasswordPage":
        self.page.fill(self.EMAIL, email)
        return self

    def submit(self, timeout: int = 5000) -> "ForgotPasswordPage":
        self.page.click(self.SUBMIT)
        # Ждём обработки формы — success или error (любой видимый)
        # Known defect: оба элемента могут быть в DOM, но видим только один
        self.page.locator("#forgotSuccess:not([hidden]), #forgotError:not([hidden])").wait_for(
            state="visible", timeout=timeout
        )
        return self

    def error_text(self) -> str:
        try:
            el = self.page.locator(self.ERROR)
            if el.count() and el.first.get_attribute("hidden") is None:
                return el.first.inner_text().strip()
        except Exception:
            pass
        return ""

    def success_text(self) -> str:
        try:
            el = self.page.locator(self.SUCCESS)
            if el.count() and el.first.get_attribute("hidden") is None:
                return el.first.inner_text().strip()
        except Exception:
            pass
        return ""

    def is_error_visible(self) -> bool:
        try:
            el = self.page.locator(self.ERROR)
            return bool(el.count() and el.first.is_visible())
        except Exception:
            return False

    def is_success_visible(self) -> bool:
        try:
            el = self.page.locator(self.SUCCESS)
            return bool(el.count() and el.first.is_visible())
        except Exception:
            return False

    def go_back_to_login(self) -> "AuthPage":
        """Нажать 'Вернуться ко входу' и переключить на форму логина."""
        self.page.click(self.BACK_BUTTON)
        from market.pages.auth import AuthPage
        return AuthPage(self.page)
