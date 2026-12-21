"""UI01-UI06 — адаптив и визуальные требования."""
from __future__ import annotations

import pytest

from market import settings
from market.cases import case
from market.pages.account import AccountPage
from market.pages.catalog import CatalogPage

ORIGIN = settings.BASE_URL.split("/index.php")[0]


@case("UI01")
@pytest.mark.p0
@pytest.mark.ui
def test_compare_bar_above_bottom_nav_mobile(page):
    """На 375 панель сравнения и её кнопки целиком выше нижнего меню."""
    cat = CatalogPage(page).open("all")
    added = cat.compare_add(2)
    assert added >= 2, f"не удалось добавить лоты в сравнение: {added}"

    page.set_viewport_size({"width": 375, "height": 812})
    page.reload(wait_until="domcontentloaded")
    page.wait_for_timeout(900)

    state = page.evaluate("""() => {
        const bar = document.querySelector('#compareBar');
        const nav = document.querySelector('.bottom-nav');
        const cookie = document.querySelector('.cookie-banner');
        const openBtn = bar ? bar.querySelector('[data-compare-open]') : null;
        const clearBtn = bar ? bar.querySelector('[data-compare-clear]') : null;
        const r = el => el ? el.getBoundingClientRect() : null;
        const b = r(bar), n = r(nav), o = r(openBtn), c = r(clearBtn),
              cb = r(cookie);
        return {
            barHidden: bar ? bar.hidden : null,
            count: bar ? (bar.querySelector('[data-compare-count]') || {}).innerText : null,
            bar: b ? {top: b.top, bottom: b.bottom, left: b.left, right: b.right} : null,
            nav: n ? {top: n.top, bottom: n.bottom} : null,
            navActive: nav ? getComputedStyle(nav).display !== 'none' && n.height > 0 : false,
            open: o ? {top: o.top, bottom: o.bottom, left: o.left, right: o.right} : null,
            clear: c ? {top: c.top, bottom: c.bottom} : null,
            cookie: cb && cb.height > 0 ? {top: cb.top, bottom: cb.bottom} : null,
            vw: innerWidth, vh: innerHeight,
            overflowX: document.documentElement.scrollWidth > innerWidth + 1
        }; }""")

    assert not state["barHidden"], "панель сравнения не показалась при 375"
    assert state["bar"], "панели сравнения нет на мобильном viewport"
    assert state["open"], "в панели нет кнопки открытия сравнения"
    assert state["open"]["right"] <= state["vw"] + 1, f"кнопка выходит за экран: {state}"
    assert state["open"]["left"] >= -1, f"кнопка выходит за левый край: {state}"
    assert not state["overflowX"], "появился горизонтальный скролл на 375"

    if state["navActive"]:
        assert state["bar"]["bottom"] <= state["nav"]["top"] + 1, \
            f"панель сравнения перекрыта нижним меню: bar={state['bar']} nav={state['nav']}"
    if state["cookie"]:
        assert state["bar"]["top"] >= state["cookie"]["bottom"] - 1 or \
            state["bar"]["bottom"] <= state["cookie"]["top"] + 1, \
            f"панель пересекает cookie-баннер: {state}"


@case("UI02")
@pytest.mark.p0
@pytest.mark.ui
def test_avatar_stays_round_with_long_name(login, page):
    """Аватар в шапке остаётся 38×38 с круглой обрезкой при длинном имени."""
    login("S")
    acc = AccountPage(page).open("settings")
    original = acc.profile_values()
    assert original["name"], "нет исходного имени"

    try:
        acc.update_profile(name="Оченьдлинноеимябезпробелов" * 3)
        page.goto(settings.BASE_URL, wait_until="domcontentloaded")
        page.wait_for_timeout(700)

        boxes = page.evaluate("""() => [...document.querySelectorAll('.user-avatar, .nav-avatar')]
            .filter(b => b.getBoundingClientRect().width > 0)
            .map(b => {
                const cs = getComputedStyle(b);
                const r = b.getBoundingClientRect();
                const img = b.querySelector('img');
                const ir = img ? img.getBoundingClientRect() : null;
                return {cls: b.className, w: r.width, h: r.height,
                        radius: cs.borderRadius, overflow: cs.overflow,
                        imgW: ir ? ir.width : null, imgH: ir ? ir.height : null};
            })""")
        assert boxes, "в шапке нет видимого аватара"
        for box in boxes:
            assert abs(box["w"] - box["h"]) <= 1, f"аватар не квадратный: {box}"
            assert abs(box["w"] - 38) <= 1, f"аватар не 38×38: {box}"
            assert box["radius"].startswith("50%") or "19" in box["radius"], \
                f"нет круглой обрезки: {box}"
            assert box["overflow"] in ("hidden", "clip"), f"нет обрезки содержимого: {box}"
    finally:
        acc.open("settings")
        acc.update_profile(name=original["name"], city=original["city"])
        restored = acc.profile_values()
        assert restored["name"] == original["name"], "имя профиля не восстановлено"
