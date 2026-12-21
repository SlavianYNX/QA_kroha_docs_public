import os

import pytest
import yaml
from playwright.sync_api import sync_playwright

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.yaml")


def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


@pytest.fixture(scope="session")
def config():
    return load_config()


@pytest.fixture(scope="session")
def playwright_instance():
    with sync_playwright() as p:
        yield p


@pytest.fixture
def browser(playwright_instance, config):
    """Запуск браузера из блока browsers в config.yaml.

    Выбор: env KROHA_BROWSER -> browser_default -> chromium.
    Для yandex используется executable_path Яндекс Браузера; для chromium,
    firefox и webkit — встроенный браузер Playwright (пустой executable).
    """
    key = (os.environ.get("KROHA_BROWSER") or "").strip().lower()
    key = key or config.get("browser_default") or "chromium"
    cfg = (config.get("browsers") or {}).get(key) or {}
    engine = (cfg.get("engine") or ("firefox" if key == "firefox" else "chromium")).lower()
    executable_path = (cfg.get("executable") or "").strip()
    if not executable_path and key == "yandex":
        executable_path = (config.get("browser_executable") or "").strip()

    browser_type = getattr(playwright_instance, engine)
    launch_kwargs = {
        "headless": config.get("headless", True),
        "slow_mo": config.get("slow_mo", 0),
    }
    if executable_path:
        if not os.path.exists(executable_path):
            pytest.fail(
                f"Браузер не найден: {executable_path} — "
                f"проверьте browsers.{key}.executable в config.yaml"
            )
        launch_kwargs["executable_path"] = executable_path
    browser = browser_type.launch(**launch_kwargs)
    yield browser
    browser.close()


@pytest.fixture
def context(browser, config):
    ctx = browser.new_context(viewport=config["viewport"])
    ctx.set_default_timeout(config["timeout"])
    yield ctx
    ctx.close()


@pytest.fixture
def page(context):
    page = context.new_page()
    yield page
    page.close()


@pytest.fixture
def app_url(config):
    return config["base_url"]


@pytest.fixture
def catalog_url(config):
    return config["catalog_url"]


@pytest.fixture
def sel(config):
    """Селекторы стенда."""
    return config["selectors"]


@pytest.fixture
def goto():
    """Открыть страницу и закрыть cookie-баннер, если он есть."""
    def _goto(page, url, settle=2000):
        page.goto(url, wait_until="domcontentloaded")
        page.wait_for_timeout(settle)
        btn = page.locator("#cookieBannerAccept")
        try:
            if btn.count() and btn.first.is_visible():
                btn.first.click(timeout=4000)
                page.wait_for_timeout(300)
        except Exception:
            pass
        return page
    return _goto


def has_real_credentials(config):
    acc = (config.get("accounts") or {}).get("authorized") or {}
    login = (acc.get("login") or "").strip()
    password = (acc.get("password") or "").strip()
    return bool(login) and bool(password) and "@" in login


requires_auth = pytest.mark.skipif(
    not has_real_credentials(load_config()),
    reason="Нет учётных данных тестового аккаунта — заполните accounts.authorized в config.yaml",
)


@pytest.fixture
def shot(page):
    """Скриншот в results/ — скриншот-подтверждение для дефекта."""
    def _shot(name, full_page=True):
        out = os.path.join(os.path.dirname(__file__), "results", name)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        page.screenshot(path=out, full_page=full_page)
        return out
    return _shot
