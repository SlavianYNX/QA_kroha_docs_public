"""REG225-REG235 — регресс по маркетинговому отчёту 01.12.2026.

Маркеры соответствуют строкам реестра `Дефекты_Кроха_02.12.26.xlsx`.
Автотесты проверяют UI-часть исправлений на разрешённом стенде без публикации
лотов, смены пароля и отправки писем.
"""
from __future__ import annotations

import pytest

from market import settings
from market.cases import case
from market.pages.account import AccountPage
from market.pages.auth import AuthPage
from market.pages.catalog import CatalogPage
from market.pages.post import PostPage


def _open_post(page) -> PostPage:
    AuthPage(page).login_as("S")
    return PostPage(page).open("Объявление")


def _field(page, selector: str) -> dict:
    return page.evaluate("""(sel) => {
        const e = document.querySelector(sel);
        if (!e) return {exists: false};
        return {exists: true, valid: e.checkValidity(),
                aria: e.getAttribute('aria-invalid'),
                msg: e.validationMessage || '', value: e.value}; }""", selector)


def _badge(page, selector: str, value: str) -> dict:
    return page.evaluate("""(args) => {
        const e = document.querySelector(args.sel);
        if (!e) return {exists: false};
        e.value = args.value;
        e.dispatchEvent(new Event('input', {bubbles: true}));
        e.dispatchEvent(new Event('change', {bubbles: true}));
        return {exists: true, valid: e.checkValidity(),
                aria: e.getAttribute('aria-invalid'),
                msg: e.validationMessage || ''}; }""", {"sel": selector, "value": value})


@case("REG225")
@pytest.mark.p1
def test_auction_delete_control(page):
    """#225: в «Мои аукционы» есть действие удаления у незавершённого аукциона."""
    AuthPage(page).login_as("S")
    page.goto(settings.BASE_URL.split("/index.php")[0] + "/account.php?tab=auctions",
              wait_until="domcontentloaded")
    page.wait_for_timeout(900)
    cards = page.locator(".card, .listing-card, .account-item").count()
    if cards == 0:
        pytest.skip("#225: у продавца нет аукционов — нужен throwaway-аукцион без ставок")
    controls = page.evaluate("""() => {
        const c = [...document.querySelectorAll('.card, .listing-card, .account-item')];
        const del = [...document.querySelectorAll(
            "button, a, [role=button], [data-action]")]
            .filter(e => /удал|delete|trash|корзин/i.test(
                (e.innerText || '') + ' ' + (e.getAttribute('aria-label') || '')
                + ' ' + (e.getAttribute('data-action') || '')));
        return {cards: c.length, deleteControls: del.length}; }""")
    assert controls["deleteControls"] > 0, \
        f"#225: у аукциона нет действия удаления: {controls}"


@case("REG226")
@pytest.mark.p1
def test_description_digits_and_symbols_rejected(page):
    """#226: описание только из цифр/спецсимволов невалидно."""
    _open_post(page)
    state = _badge(page, "#description", "1234567890!@#$%^&*()")
    assert state["exists"], "#226: нет поля описания"
    assert not state["valid"], f"#226: описание из цифр и спецсимволов валидно: {state}"
    assert state["aria"] == "true", f"#226: нет aria-invalid: {state}"
    assert "букв" in state["msg"].lower() or "знак" in state["msg"].lower(), \
        f"#226: непонятное сообщение: {state['msg']!r}"


@case("REG227")
@pytest.mark.p1
def test_title_symbols_blocked_before_404(page):
    """#227: название из спецсимволов блокируется (не создаёт 404-лот)."""
    _open_post(page)
    state = _badge(page, "#title", "?((:%№№;%:?*(*?:%;№")
    assert state["exists"], "#227: нет поля названия"
    assert not state["valid"], f"#227: название из спецсимволов валидно: {state}"
    assert state["aria"] == "true", f"#227: нет aria-invalid: {state}"


@case("REG228")
@pytest.mark.p1
def test_title_requires_letters(page):
    """#228: название только из цифр и спецсимволов отклоняется."""
    _open_post(page)
    symbols = _badge(page, "#title", "!!!###%%%")
    digits = _badge(page, "#title", "1796048050496")
    assert not symbols["valid"], f"#228: спецсимволы проходят: {symbols}"
    assert not digits["valid"], f"#228: цифры проходят: {digits}"
    assert "букв" in digits["msg"].lower() or "слово" in digits["msg"].lower(), \
        f"#228: нет требования к буквам: {digits['msg']!r}"

    good = _badge(page, "#title", "Проверка заголовка объявления")
    assert good["valid"], f"#228: корректное название отклонено: {good}"


@case("REG229")
@pytest.mark.p1
def test_listing_photo_loads():
    """#229: фото лота «Качалка» загружается (нужен исходный лот)."""
    pytest.skip("#229: нет доступа к исходному лоту «Качалка»/бэкапу uploads — BLOCKED")


@case("REG230")
@pytest.mark.p1
def test_season_label_round_the_year(page):
    """#230: подпись сезона «Круглогодичный», а не «всесезон»."""
    _open_post(page)
    options = page.evaluate("""() => {
        const s = document.getElementById('season');
        return s ? [...s.options].map(o => ({value: o.value, text: o.text.trim()})) : []; }""")
    assert options, "#230: нет поля «Сезон»"
    labels = [o["text"] for o in options]
    assert any("Круглогодичный" in t for t in labels), f"#230: нет «Круглогодичный»: {labels}"
    assert not any(t.strip().lower() == "всесезон" for t in labels), \
        f"#230: остался слитный вариант: {labels}"


@case("REG231")
@pytest.mark.p1
def test_negative_size_rejected(page):
    """#231: отрицательный размер отклоняется с сообщением."""
    _open_post(page)
    state = _badge(page, "#size", "-8356")
    assert state["exists"], "#231: нет поля «Размер»"
    assert not state["valid"], f"#231: отрицательный размер валиден: {state}"
    assert state["aria"] == "true", f"#231: нет aria-invalid: {state}"
    assert "отрицательн" in state["msg"].lower(), \
        f"#231: нет пояснения про минус: {state['msg']!r}"

    ok = _badge(page, "#size", "92-98")
    assert ok["valid"], f"#231: буквенный диапазон отклонён: {ok}"


@case("REG232")
@pytest.mark.p1
def test_password_block_expands(page):
    """#232: блок «Сменить пароль» раскрывается и содержит три поля."""
    AuthPage(page).login_as("B")
    AccountPage(page).open("settings")
    state = page.evaluate("""() => {
        const d = [...document.querySelectorAll('details')]
            .find(x => /парол/i.test(((x.querySelector('summary') || {}).innerText || '')));
        if (!d) return {found: false};
        const before = d.open;
        (d.querySelector('summary') || d).click();
        return {found: true, before, after: d.open,
                fields: ['pw_current', 'pw_new', 'pw_new2']
                    .map(id => !!d.querySelector('#' + id))}; }""")
    assert state.get("found"), "#232: нет блока «Сменить пароль»"
    assert state["after"], f"#232: блок не раскрылся: {state}"
    assert not state["before"], f"#232: блок был раскрыт до клика: {state}"
    assert all(state["fields"]), f"#232: нет полей пароля: {state}"

    page.evaluate("""() => {
        const d = [...document.querySelectorAll('details')]
            .find(x => /парол/i.test(((x.querySelector('summary') || {}).innerText || '')));
        if (d && d.open) d.querySelector('summary').click(); }""")


@case("REG233")
@pytest.mark.p1
def test_password_reset_mail_delivery():
    """#233: письмо сброса доставляется на контролируемый ящик."""
    pytest.skip("#233: нет контролируемого SMTP/inbox — BLOCKED (ручная проверка)")


@case("REG234")
@pytest.mark.p1
def test_listing_thumb_not_cropped(page):
    """#234: миниатюры лотов показывают товар целиком (без обрезки)."""
    CatalogPage(page).open("all")
    state = page.evaluate("""() => {
        const imgs = [...document.querySelectorAll('.card img')].slice(0, 8);
        if (!imgs.length) return {count: 0};
        return {count: imgs.length,
                fits: imgs.map(i => getComputedStyle(i).objectFit || 'fill')}; }""")
    assert state["count"], "#234: в каталоге нет изображений"
    assert all(f in ("contain", "scale-down") for f in state["fits"]), \
        f"#234: миниатюры обрезаются (object-fit): {state['fits']}"


@case("REG235")
@pytest.mark.p1
def test_city_filter_rejects_digits(page):
    """#235: фильтр «Город» не принимает цифры и не применяет их."""
    AuthPage(page).login_as("B")
    cat = CatalogPage(page).open("all")
    if not page.locator("#f-city").count():
        pytest.skip("#235: нет поля города в фильтрах")
    state = _badge(page, "#f-city", "1111111111")
    assert not state["valid"], f"#235: цифры в городе валидны: {state}"
    assert "город" in state["msg"].lower() or "букв" in state["msg"].lower(), \
        f"#235: нет понятной ошибки: {state['msg']!r}"

    page.click("#filtersForm button[type=submit]")
    page.wait_for_load_state("domcontentloaded")
    page.wait_for_timeout(500)
    assert "city=" not in page.url, f"#235: некорректный город применён: {page.url}"
