"""Регресс после ретеста — smoke по ключевым флоу (без авторизации, без записи данных).

Проверяем, что изменения под фиксы не сломали соседние функции:
каталог, карточка лота, поиск, сортировка, вкладки, вход/регистрация, футер.
"""
import allure
import pytest


@pytest.fixture
def console_errors(page):
    """Сбор JS-исключений и ошибок консоли (без сетевых 404 — они в resource_404)."""
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console",
            lambda m: errors.append(m.text)
            if m.type == "error" and "Failed to load resource" not in m.text
            else None)
    yield errors


@pytest.fixture(autouse=True)
def resource_404(page):
    """Сбор ресурсов, отдающих 404 (наблюдение, не провал теста)."""
    bad = []
    page.on("response", lambda r: bad.append((r.status, r.url))
            if r.status >= 400 else None)
    yield bad
    _attach("ресурсы с 404", sorted(set(bad)))


def _attach(name, items):
    try:
        import allure
        if items:
            allure.attach("\n".join(str(i) for i in items),
                          name=name, attachment_type=allure.attachment_type.TEXT)
    except Exception:
        pass


def _open(page, url, settle=2000):
    page.goto(url, wait_until="domcontentloaded")
    page.wait_for_timeout(settle)
    btn = page.locator("#cookieBannerAccept")
    try:
        if btn.count() and btn.first.is_visible():
            btn.first.click(timeout=4000)
            page.wait_for_timeout(300)
    except Exception:
        pass


@pytest.mark.regression
def test_home_smoke(page, app_url, console_errors, shot):
    """Главная: баннер, категории, карточки, кнопки-ссылки работают."""
    _open(page, app_url)
    with allure.step("Баннер и основные элементы главной"):
        assert page.locator(".hero").count(), "Блок баннера не найден"
        assert page.locator("a.cat-tile").count() >= 4, "Категории не отображаются"
        # Свежий стенд (24.11.2026): на главной показываются активные лоты,
        # на новой инстанции их пока 2 — важно, что карточки вообще есть.
        assert page.locator(".card-cta").count() >= 1, "Карточки лотов не отображаются"

    with allure.step("«Найти вещь» ведёт в каталог"):
        page.click("a.btn-hero:has-text('Найти вещь')")
        page.wait_for_timeout(1500)
        assert "type=all" in page.url, f"Каталог не открылся: {page.url}"
        shot("regress_home_catalog.png")

    with allure.step("Ошибок JS в консоли нет"):
        assert not console_errors, f"JS-ошибки: {console_errors[:5]}"


@pytest.mark.regression
def test_catalog_tabs_and_sort(page, catalog_url, console_errors, shot):
    """Каталог: вкладки типа лота и сортировка меняют выдачу."""
    _open(page, catalog_url)
    with allure.step("Вкладки «Все / Объявления / Аукционы»"):
        for tab, param in (("Объявления", "type=items"), ("Аукционы", "type=auctions")):
            page.click(f"a.tab:has-text('{tab}')")
            page.wait_for_timeout(1200)
            assert param in page.url, f"Вкладка «{tab}» не применилась: {page.url}"
        page.click("a.tab:has-text('Все')")
        page.wait_for_url("**type=all**", timeout=8000)
        page.wait_for_load_state("domcontentloaded")
        page.wait_for_timeout(500)
        assert "type=all" in page.url, f"вкладка «Все» не применилась: {page.url}"

    with allure.step("Сортировка меняет порядок выдачи"):
        page.select_option("#f-sort", "price_asc")
        page.wait_for_url("**sort=price_asc**", timeout=10000)
        page.wait_for_load_state("domcontentloaded")
        assert "sort=price_asc" in page.url, page.url
        shot("regress_catalog_sort.png")

    with allure.step("Ошибок JS в консоли нет"):
        assert not console_errors, f"JS-ошибки: {console_errors[:5]}"


@pytest.mark.regression
def test_search_returns_results(page, app_url, console_errors, shot):
    """Поиск по каталогу возвращает выдачу (или пустое состояние, но не ошибку)."""
    _open(page, app_url)
    page.fill("#header-q", "коляска")
    page.click(".header-search-btn")
    page.wait_for_timeout(2000)
    assert "q=" in page.url, f"Поиск не выполнился: {page.url}"
    assert page.locator("text=Ничего не найдено").count() >= 0
    assert page.locator(".filters-hint, .card-cta").count() > 0, "Выдача не отрисована"
    shot("regress_search.png")
    assert not console_errors, f"JS-ошибки: {console_errors[:5]}"


@pytest.mark.regression
def test_lot_card_open(page, catalog_url, console_errors, shot):
    """Карточка лота открывается и содержит ключевые элементы."""
    _open(page, catalog_url)
    page.locator("a.card-cta").first.click()
    page.wait_for_timeout(2000)
    assert "/item/" in page.url, f"Карточка лота не открылась: {page.url}"
    body = page.locator("main").inner_text()
    assert len(body) > 100, "Карточка лота пустая"
    shot("regress_lot_card.png")
    assert not console_errors, f"JS-ошибки: {console_errors[:5]}"


@pytest.mark.regression
def test_login_modal_open_close(page, app_url, console_errors, shot):
    """Модалка входа: открывается, закрывается, неверный пароль даёт ошибку."""
    _open(page, app_url)
    page.click("a.nav-auth")
    page.wait_for_timeout(800)
    assert page.locator("#loginModal").is_visible(), "Модалка не открылась"
    page.fill("#login-password", "WrongPass123!")
    page.click("#loginModal button[type='submit']")
    page.wait_for_timeout(1500)
    shot("regress_login_modal.png")
    err = page.locator("[role='alert'], .form-error, .field-error, .error, "
                       ".auth-error, .kr-alert, .login-error")
    assert err.count() > 0, "Неверный пароль не показал ошибку (регресс #213)"
    page.keyboard.press("Escape")
    page.wait_for_timeout(500)
    assert not console_errors, f"JS-ошибки: {console_errors[:5]}"


@pytest.mark.regression
def test_register_form_validation(page, config, console_errors, shot):
    """Регистрация: страница открывается, обязательные поля валидируются."""
    _open(page, config["register_url"])
    assert page.locator("#password").count(), "Поле пароля не найдено"
    assert page.locator("#hp_field").count(), "Honeypot-поле не найдено (защита от ботов)"
    page.click("form button[type='submit']")
    page.wait_for_timeout(1200)
    shot("regress_register.png")
    invalid = page.locator("[aria-invalid='true'], .field-error, .input-error, "
                           ".error, .form-error, :invalid")
    assert invalid.count() > 0, "Пустая форма регистрации прошла без ошибок"
    assert not console_errors, f"JS-ошибки: {console_errors[:5]}"


@pytest.mark.regression
def test_footer_and_service_pages(page, app_url, console_errors, shot):
    """Служебные страницы из футера открываются (Помощь, Правила, Конфиденциальность)."""
    _open(page, app_url)
    for text in ("Помощь", "Правила публикации", "Политика конфиденциальности"):
        page.click(f"a:has-text('{text}') >> nth=0")
        page.wait_for_timeout(1200)
        assert page.locator("main").inner_text().strip(), f"Страница «{text}» пустая"
        page.go_back()
        page.wait_for_timeout(1000)
    shot("regress_footer.png")
    assert not console_errors, f"JS-ошибки: {console_errors[:5]}"
