"""Общие фикстуры «Маркет»: браузер, контекст, страница, вход, артефакты."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import pytest
from playwright.sync_api import sync_playwright

from market import settings
from market.pages.auth import AuthPage

ARTIFACTS = ROOT / "artifacts"


@pytest.fixture(scope="session")
def playwright_instance():
    with sync_playwright() as p:
        yield p


@pytest.fixture(scope="session")
def browser(playwright_instance):
    key, engine, exe = settings.resolve_browser()
    kwargs = {"headless": settings.HEADLESS}
    if exe:
        kwargs["executable_path"] = exe
    browser = getattr(playwright_instance, engine).launch(**kwargs)
    browser._market_name = key
    yield browser
    browser.close()


@pytest.fixture
def context(browser):
    ctx = browser.new_context(
        viewport=settings.VIEWPORT,
        ignore_https_errors=True,
        locale="ru-RU",
    )
    yield ctx
    ctx.close()


@pytest.fixture
def page(context, request):
    page = context.new_page()
    page.set_default_timeout(settings.TIMEOUT)
    logs: list[str] = []
    page.on("console", lambda m: logs.append(f"{m.type}: {m.text}")
            if m.type in ("error", "warning") else None)
    page.on("pageerror", lambda e: logs.append(f"pageerror: {e}"))
    request.node._market_page = page
    request.node._market_console = logs
    yield page


@pytest.fixture
def auth(page) -> AuthPage:
    return AuthPage(page)


@pytest.fixture
def login(auth):
    def _login(role: str = "B") -> AuthPage:
        return auth.login_as(role)
    return _login


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    if report.when != "call" or not report.failed:
        return
    page = getattr(item, "_market_page", None)
    if page is None:
        return
    safe = item.nodeid.replace("::", "_").replace("/", "_").replace("\\", "_")
    folder = ARTIFACTS / safe
    folder.mkdir(parents=True, exist_ok=True)
    try:
        page.screenshot(path=str(folder / "failure.png"), full_page=True)
    except Exception:
        pass
    try:
        (folder / "console.log").write_text(
            "\n".join(getattr(item, "_market_console", [])), encoding="utf-8")
    except Exception:
        pass
    try:
        (folder / "page.html").write_text(page.content(), encoding="utf-8")
    except Exception:
        pass
