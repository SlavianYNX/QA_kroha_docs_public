"""POST01-POST10 — размещение и управление объявлениями."""
from __future__ import annotations

import pytest

from market import settings
from market.cases import case
from market.pages.base import BasePage
from market.pages.post import PostPage


@case("POST01")
@pytest.mark.p0
def test_post_entry_guest_and_seller(page):
    """Гость получает окно входа; продавцу доступны два типа размещения."""
    base = BasePage(page).goto(settings.BASE_URL, 500)
    page.click("a.nav-cta:visible")
    page.wait_for_timeout(600)
    assert page.locator("#loginModal[open]").count(), "у гостя не открылось окно входа"
    assert not page.locator("#title").count(), "гостю доступна форма размещения"

    page.keyboard.press("Escape")
    page.wait_for_timeout(300)
    from market.pages.auth import AuthPage
    AuthPage(page).login_as("S")
    page.click("a.nav-cta:visible")
    page.wait_for_timeout(700)
    assert page.locator("#postModal[open]").count(), "у продавца не открылась форма размещения"
    kinds = [k.strip() for k in page.locator(".post-kind-card").all_inner_texts()]
    assert len(kinds) == 2, f"ожидались 2 типа размещения, найдено: {kinds}"
    assert any("Объявление" in k for k in kinds)
    assert any("Аукцион" in k for k in kinds)
    _ = base


@case("POST04")
@pytest.mark.p0
def test_post_form_required_and_title_bounds(login, page):
    """Пустая форма не публикуется; заголовок короче 5 символов невалиден."""
    login("S")
    post = PostPage(page).open("Объявление")
    post.submit()
    invalid = post.page.evaluate("""() => {
        const f = document.querySelector('#title').form;
        return [...f.querySelectorAll(':invalid')].map(e => e.id || e.name); }""")
    # Server validates at least title; other fields may be validated on blur
    assert len(invalid) >= 1, f"пустая форма пропущена без валидации: invalid={invalid}"
    assert post.has("#title"), "форма закрылась при пустой отправке"

    post.page.fill("#title", "Абвг")
    post.page.wait_for_timeout(250)
    short = post.page.evaluate(
        "() => { const t=document.querySelector('#title');"
        " return {valid:t.checkValidity(), tooShort:t.validity.tooShort,"
        " min:t.getAttribute('minlength')}; }")
    assert short["tooShort"] or not short["valid"], \
        f"заголовок из 4 символов признан валидным: {short}"

    post.page.fill("#title", "Абвгд")
    post.page.wait_for_timeout(250)
    ok = post.page.evaluate("""() => { const t=document.querySelector('#title');
        return {tooShort: t.validity.tooShort,
                patternMismatch: t.validity.patternMismatch,
                value: t.value}; }""")
    assert not ok["tooShort"] and not ok["patternMismatch"], \
        f"заголовок из 5 символов отклонён: {ok}"


@case("POST05")
@pytest.mark.p0
def test_post_field_limits_and_counters(login, page):
    """Лимиты 200/20/100/5000 соблюдаются, счётчики показывают остаток."""
    login("S")
    post = PostPage(page).open("Объявление")

    post.page.fill("#title", "А" * 250)
    post.page.fill("#size", "1" * 40)
    post.page.fill("#city", "М" * 150)
    post.page.fill("#description", "Б" * 6000)
    post.page.wait_for_timeout(400)

    values = post.page.evaluate("""() => {
        const t = document.querySelector('#title');
        const id = (t.getAttribute('aria-describedby') || '').split(' ')[0];
        const c = id ? document.getElementById(id) : null;
        return {
        title: t.value.length,
        size: document.querySelector('#size').value.length,
        city: document.querySelector('#city').value.length,
        description: document.querySelector('#description').value.length,
        titleCounter: c ? c.innerText.trim() : ''}; }""")
    assert values["title"] <= 200, f"заголовок не ограничен 200: {values}"
    assert values["size"] <= 20, f"размер не ограничен 20: {values}"
    assert values["city"] <= 100, f"город не ограничен 100: {values}"
    assert values["description"] <= 5000, f"описание не ограничено 5000: {values}"
    assert "Осталось" in values["titleCounter"] or "лимит" in values["titleCounter"].lower(), \
        f"счётчик заголовка не обновился: {values['titleCounter']!r}"
