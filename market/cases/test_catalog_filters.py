"""CAT04/CAT05/CAT09 — возраст, пол и совместное действие фильтров."""
from __future__ import annotations

import re

import pytest

from market.cases import case
from market.pages.catalog import CatalogPage, parse_price


def _count(cat: CatalogPage) -> int:
    n = cat.hint_count()
    return n if n >= 0 else len(cat.cards())


@case("CAT04")
@pytest.mark.p0
def test_age_range_overlap_and_clearing(page):
    """Возрастные диапазоны пересекаются; пустые поля снимают ограничение."""
    cat = CatalogPage(page).open("all")
    total = _count(cat)
    assert total > 0, "каталог пуст — нечего фильтровать по возрасту"

    cat.set_field("age_min", "0").set_field("age_max", "4").apply()
    assert "age_min=0" in page.url and "age_max=4" in page.url, page.url
    n_04 = _count(cat)
    for lo, hi in cat.age_ranges():
        assert lo <= 4 and hi >= 0, f"лот с возрастом {lo}–{hi} вне 0–4"

    cat.set_field("age_max", "6").apply()
    assert "age_max=6" in page.url, page.url
    n_06 = _count(cat)
    assert n_06 >= n_04, f"диапазон 0–6 дал {n_06}, а 0–4 — {n_04}"
    for lo, hi in cat.age_ranges():
        assert lo <= 6 and hi >= 0, f"лот с возрастом {lo}–{hi} вне 0–6"

    cat.set_field("age_min", "").set_field("age_max", "").apply()
    assert not re.search(r"age_(?:min|max)=\d", page.url), \
        f"пустые поля оставили ограничение: {page.url}"
    assert _count(cat) == total, "очистка возраста не вернула полную выдачу"


@case("CAT05")
@pytest.mark.p1
def test_gender_filter_keeps_universal(page):
    """«Девочке»/«Мальчику» не исключают универсальные лоты без метки пола."""
    cat = CatalogPage(page).open("all")
    base = cat.card_details()
    assert base, "нет карточек для проверки пола"
    gender_marks = {"Девочке", "Мальчику"}
    universal = {c["title"] for c in base
                 if not (set(c["chips"]) & gender_marks)}
    assert universal, "в выдаче нет универсальных лотов — проверка вырождена"

    cat.set_field("gender", "girl").apply()
    assert "gender=girl" in page.url, page.url
    girl = cat.card_details()
    assert girl, "фильтр «Девочке» дал пустую выдачу"
    assert not any("Мальчику" in c["chips"] for c in girl), \
        "в выдаче «Девочке» есть лоты «Мальчику»"
    girl_titles = {c["title"] for c in girl}

    cat.set_field("gender", "boy").apply()
    assert "gender=boy" in page.url, page.url
    boy = cat.card_details()
    assert boy, "фильтр «Мальчику» дал пустую выдачу"
    assert not any("Девочке" in c["chips"] for c in boy), \
        "в выдаче «Мальчику» есть лоты «Девочке»"
    boy_titles = {c["title"] for c in boy}

    for title in universal:
        if title in girl_titles or title in boy_titles:
            continue
        assert False, f"универсальный лот {title!r} пропал из обоих фильтров"

    cat.set_field("gender", "").apply()
    assert "gender=girl" not in page.url and "gender=boy" not in page.url, page.url
    assert _count(cat) >= max(len(girl), len(boy)), \
        "«Не важно» вернуло меньше, чем один из гендерных фильтров"


@case("CAT09")
@pytest.mark.p1
def test_combined_filters_narrow_results(page):
    """Несколько фильтров сужают выдачу; несовместимый параметр исключает лоты."""
    cat = CatalogPage(page).open("all")
    chosen = None
    for value, label in cat.field_options("category"):
        if not value:
            continue
        cat.open("all", category=value)
        cards = cat.card_details()
        if cards and any("Девочке" in c["chips"] for c in cards):
            chosen = (value, label, cards)
            break
    if not chosen:
        pytest.skip("нет категории с лотами «Девочке» для комбинированного фильтра")
    value, label, base_cards = chosen
    girl_titles = {c["title"] for c in base_cards if "Девочке" in c["chips"]}
    n_base = _count(cat)

    cat.open("all", category=value, gender="boy")
    assert "category=" in page.url and "gender=boy" in page.url, page.url
    assert cat.field_value("category") == value
    assert cat.field_value("gender") == "boy"
    boy = cat.card_details()
    assert not (girl_titles & {c["title"] for c in boy}), \
        "комбинация категории и «Мальчику» оставила лоты «Девочке»"
    assert _count(cat) <= n_base, "добавление фильтра расширило выдачу"

    cat.open("all", category=value, gender="", price_max="100000")
    assert "price_max=100000" in page.url, page.url
    assert "gender=boy" not in page.url
    neutral = cat.card_details()
    assert girl_titles <= {c["title"] for c in neutral}, \
        "снятие пола не вернуло лоты «Девочке»"
    for card in neutral:
        price = parse_price(card["priceText"])
        assert price is None or price <= 100000, f"цена выше лимита: {card}"

    chips = " ".join(cat.active_chips())
    if chips:
        assert label in chips or value in chips, \
            f"активный фильтр категории не показан: {chips!r}"
