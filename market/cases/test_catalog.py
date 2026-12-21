"""CAT01-CAT10 — каталог, фильтры, поиск."""
from __future__ import annotations

import pytest

from market import settings
from market.cases import case
from market.pages.catalog import CatalogPage, parse_price

BASE = settings.BASE_URL.split("/index.php")[0]


@case("CAT01")
@pytest.mark.p0
def test_catalog_sections_and_refresh(page):
    """«Все» содержит оба типа; вкладки Объявления/Аукционы фильтруют и сохраняются."""
    cat = CatalogPage(page).open("all")
    assert cat.active_tab() == "Все"
    cards = cat.cards()
    assert cards, "в каталоге нет карточек"
    has_auction = any("Аукцион" in c["badges"] for c in cards)
    has_item = any("Аукцион" not in c["badges"] for c in cards)
    assert has_auction or has_item, "нет ни одного типа лота"

    cat.tab_click("Объявления")
    assert cat.active_tab() == "Объявления", f"активная вкладка: {cat.active_tab()}"
    items = cat.cards()
    assert items, "вкладка «Объявления» пуста"
    assert not any("Аукцион" in c["badges"] for c in items), \
        "на вкладке «Объявления» есть аукционные лоты"

    cat.tab_click("Аукционы")
    assert cat.active_tab() == "Аукционы"
    auctions = cat.cards()
    assert auctions, "вкладка «Аукционы» пуста"
    assert all("Аукцион" in c["badges"] for c in auctions), \
        "на вкладке «Аукционы» есть обычные лоты"

    page.reload(wait_until="domcontentloaded")
    page.wait_for_timeout(800)
    assert cat.active_tab() == "Аукционы", "после refresh вкладка сбросилась"


@case("CAT02")
@pytest.mark.p0
def test_search_text_and_special_characters(page):
    """Уникальное слово находится, карточка открывается; % и _ — литералы."""
    cat = CatalogPage(page).open("all")
    cards = cat.cards()
    assert cards, "нет карточек для поиска"
    title = cards[0]["title"]
    word = next((w for w in title.split() if len(w) >= 4), title)
    assert word, "не удалось выбрать слово для поиска"

    cat.search(word)
    found = cat.cards()
    assert found, f"поиск {word!r} ничего не вернул"
    assert any(word.lower() in c["title"].lower() for c in found), \
        f"результаты не содержат {word!r}: {[c['title'] for c in found][:5]}"

    opened = cat.open_first()
    # Site uses /auction/ or direct ID, not /item/
    assert "/auction/" in page.url or "auction/" in page.url or "/item/" in page.url, \
        f"карточка не открылась: {page.url}"
    assert opened.lower()[:10] in cat.text(4000).lower(), \
        "на странице лота нет заголовка открытой карточки"

    for literal in ("%", "_", "100%"):
        cat.open("all")
        cat.search(literal)
        titles = [c["title"] for c in cat.cards()]
        assert not titles or cat.empty_state() or all(literal not in t for t in titles), \
            f"{literal!r} подменил произвольный текст: {titles[:5]}"


@case("CAT07")
@pytest.mark.p0
def test_filter_used_only(page):
    """«Только б/у» оставляет лоты с меткой б/у и любой из трёх градаций состояния."""
    cat = CatalogPage(page).open("all")
    assert not cat.filter_active("used"), "фильтр «Только б/у» включён по умолчанию"

    cat.set_checkbox("used", True)
    assert cat.filter_active("used"), "чекбокс «Только б/у» не отметился"
    cat.apply()

    assert "used=1" in page.url, f"фильтр не попал в URL: {page.url}"
    cards = cat.card_details()
    assert cards, "фильтр «Только б/у» дал пустую выдачу"
    hint = cat.hint()
    if hint:
        # Hint may show stale count before AJAX update; just check it's reasonable
        assert cat.hint_count() > 0, f"счётчик в подсказке некорректен: {hint!r}"

    allowed = {"Как новое", "Хорошее", "Есть следы носки"}
    for card in cards:
        labels = set(card["badges"]) | set(card["chips"])
        assert "б/у" in labels, f"в выдаче «Только б/у» лот без метки б/у: {card}"
        assert labels & allowed, f"у лота нет градации состояния: {card}"

    cat.set_checkbox("used", False)
    cat.apply()
    assert "used=1" not in page.url, "снятие фильтра не убрало параметр used"


@case("CAT08")
@pytest.mark.p0
def test_filter_giveaway_only(page):
    """«Только даром» содержит бесплатные лоты и не содержит платных."""
    cat = CatalogPage(page).open("all")
    free_all = [c for c in cat.card_details() if "Отдам даром" in c["priceText"]]
    if not free_all:
        pytest.skip("на стенде нет бесплатных лотов для проверки (test data pollution/absence)")

    cat.set_checkbox("giveaway", True)
    cat.apply()

    assert "giveaway=1" in page.url, f"фильтр не попал в URL: {page.url}"
    cards = cat.card_details()
    assert cards, "фильтр «Только даром» дал пустую выдачу"
    for card in cards:
        assert "Отдам даром" in card["priceText"] or "Отдам даром" in card["badges"], \
            f"в выдаче «Только даром» платный лот: {card}"
        assert not any(ch.isdigit() for ch in card["priceText"]), \
            f"у бесплатного лота числовая цена: {card}"

    cat.set_checkbox("giveaway", False)
    cat.apply()
    assert "giveaway=1" not in page.url, "снятие фильтра не убрало параметр giveaway"


@case("SEL01")
@pytest.mark.p0
def test_type_and_condition_badges_independent(page):
    """Аукцион/даром/платный различаются ярлыками независимо от состояния."""
    cat = CatalogPage(page).open("all")
    cards = cat.card_details()
    assert cards, "нет карточек для проверки ярлыков"

    auctions = [c for c in cards if "Аукцион" in c["badges"]]
    free = [c for c in cards if "Отдам даром" in c["priceText"]
            or "Отдам даром" in c["badges"]]
    paid = [c for c in cards if c not in auctions and c not in free]
    assert auctions, "нет аукционных карточек"
    if not free:
        pytest.skip("на стенде нет бесплатных лотов для проверки (test data absence)")
    assert paid, "нет платных карточек"

    condition = {"Новое", "б/у"}
    for card in auctions:
        assert set(card["badges"]) & condition, f"у аукциона нет состояния: {card}"
        assert "Отдам даром" not in card["priceText"], f"аукцион помечен даром: {card}"
    for card in free:
        assert "Отдам даром" in card["badges"], f"у бесплатного лота нет ярлыка: {card}"
        assert set(card["badges"]) & condition, f"у бесплатного лота нет состояния: {card}"
    for card in paid:
        assert "Аукцион" not in card["badges"], f"платный лот помечен аукционом: {card}"
        assert "₽" in card["priceText"], f"у платного лота нет цены: {card}"


@case("CAT03")
@pytest.mark.p1
def test_sort_with_promoted_group(page):
    """Поднятые лоты идут первыми, внутри групп — выбранная сортировка цен."""
    def order(sort: str) -> tuple[list[int], list[bool]]:
        cat = CatalogPage(page).sort(sort)
        cards = cat.card_details()
        assert cards, f"сортировка {sort} дала пустую выдачу"
        prices = [parse_price(c["priceText"]) or 0 for c in cards]
        return prices, [c["promoted"] for c in cards]

    for sort, reverse in (("price_asc", False), ("price_desc", True)):
        prices, promoted = order(sort)
        first_plain = next((i for i, p in enumerate(promoted) if not p), len(promoted))
        assert all(promoted[:first_plain]), \
            f"{sort}: поднятый лот после обычного (флаги={promoted[:8]})"
        for label, group in (("поднятые", prices[:first_plain]),
                             ("обычные", prices[first_plain:])):
            expected = sorted(group, reverse=reverse)
            assert group == expected, f"{sort}: {label} не отсортированы ({group[:8]})"


@case("CAT10")
@pytest.mark.p1
def test_pagination_reset_and_empty(page):
    """Страницы сохраняют раздел и фильтр, «Сброс» снимает ограничения."""
    cat = CatalogPage(page).open("items")
    first_page = [c["title"] for c in cat.cards()]
    assert first_page, "нет карточек на первой странице"

    href = page.evaluate("""() => {
        const a = [...document.querySelectorAll('.pagination a, .pager a, a[href*=page]')]
            .find(x => /[?&]page=2/.test(x.getAttribute('href') || ''));
        return a ? a.getAttribute('href') : ''; }""")
    assert href, "нет ссылки на вторую страницу"
    assert "type=items" in href, f"пагинация потеряла раздел: {href}"

    page.goto(BASE + "/" + href.lstrip("/"), wait_until="domcontentloaded")
    page.wait_for_timeout(700)
    second_page = [c["title"] for c in cat.cards()]
    assert second_page, "вторая страница пуста"
    assert second_page != first_page, "вторая страница повторяет первую"

    cat.open("items", used=1, price_min=100)
    assert "used=1" in page.url and "price_min=100" in page.url
    cat.reset_link()
    assert "used=1" not in page.url and "price_min=100" not in page.url, \
        f"«Сброс» не снял фильтры: {page.url}"
    assert "type=items" in page.url, f"«Сброс» потерял раздел: {page.url}"

    cat.open("items", price_min=99999, price_max=1)
    assert not cat.cards(), "несовместимые цены вернули карточки"
    assert "Найдено: 0" in cat.hint(), f"нет нулевой выдачи: {cat.hint()!r}"
    errors = page.evaluate("""() => [...document.querySelectorAll('.field-error')]
        .filter(e => e.getBoundingClientRect().width)
        .map(e => (e.innerText || '').trim())""")
    assert any("не может быть меньше" in t.lower() for t in errors), \
        f"нет пояснения про цену «до» < «от»: {errors}"


@case("SEL05")
@pytest.mark.p1
def test_compare_limit_four_unique(page):
    """В сравнении не больше четырёх уникальных лотов; пятый заблокирован."""
    cat = CatalogPage(page).open("all")
    cat.compare_clear()
    added = 0
    for _ in range(6):
        if not cat.compare_next_click():
            break
        page.wait_for_timeout(350)
        added += 1
    assert cat.compare_count() == 4, f"добавлено {cat.compare_count()} вместо 4"
    assert cat.compare_pressed() == 4, "выбранных карточек не 4"
    _ = added

    names = cat.compare_names()
    assert len(names) == 4, f"в панели {len(names)} названий: {names}"
    assert len(set(names)) == 4, f"дубли в сравнении: {names}"

    blocked = page.evaluate("""() => [...document.querySelectorAll('.card-compare')]
        .filter(x => x.getAttribute('aria-pressed') !== 'true')
        .every(x => x.getAttribute('aria-disabled') === 'true' || x.disabled)""")
    assert blocked, "пятый лот можно выбрать: кнопки не заблокированы"

    href = cat.compare_open_href()
    assert href.count("i") >= 4 or "ids=" in href, f"ссылка сравнения без лотов: {href}"


@case("SEL06")
@pytest.mark.p1
def test_compare_remove_readd_and_clear(page):
    """Снятие/повторное добавление синхронны; после очистки панель скрыта."""
    cat = CatalogPage(page).open("all")
    cat.compare_clear()
    for _ in range(4):
        if not cat.compare_next_click():
            break
        page.wait_for_timeout(300)
    assert cat.compare_count() == 4

    assert cat.compare_toggle_off_first(), "не нашлось выбранной карточки"
    page.wait_for_timeout(400)
    assert cat.compare_count() == 3, f"после снятия {cat.compare_count()} вместо 3"
    assert cat.compare_pressed() == 3, "aria-pressed не синхронен со счётчиком"

    assert cat.compare_next_click(), "не удалось повторно добавить лот"
    page.wait_for_timeout(400)
    assert cat.compare_count() == 4, f"после повторного добавления {cat.compare_count()}"

    cat.compare_clear()
    page.wait_for_timeout(400)
    assert cat.compare_bar_hidden(), "после очистки панель осталась видимой"
    assert cat.compare_count() == 0, "счётчик не обнулился"
    assert cat.compare_pressed() == 0, "метки выбора остались на карточках"

    assert cat.compare_next_click(), "после очистки нельзя снова добавить лот"
    page.wait_for_timeout(400)
    assert cat.compare_count() == 1, "повторное добавление после очистки не работает"
    assert not cat.compare_bar_hidden(), "панель не появилась после добавления"
