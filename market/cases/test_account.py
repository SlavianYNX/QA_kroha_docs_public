"""ACC01-ACC08 — профиль и личный кабинет."""
from __future__ import annotations

import pytest

from market.cases import case
from market.pages.account import AccountPage


@case("ACC01")
@pytest.mark.p0
def test_profile_name_and_city_validation(login, page):
    """Имя и город: только буквы/пробел/дефис, лимит 100; данные восстанавливаются.

    Известный дефект реестра #4: латиница в имени профиля принимается и
    сохраняется без ошибки.
    """
    login("S")
    acc = AccountPage(page).open("settings")
    original = acc.profile_values()
    assert original["name"], "нет исходного имени для теста"

    try:
        # 1. Допустимое изменение сохраняется и переживает refresh
        acc.update_profile(name=original["name"], city=original["city"])
        assert not acc.alerts(), f"ошибка на допустимых данных: {acc.alerts()}"

        # 2. Недопустимая латиница в имени
        acc.update_profile(name="Test User")
        alerts = " ".join(acc.alerts()).lower()
        acc.open("settings")
        saved = acc.profile_values()["name"]
        assert "лат" in alerts or "букв" in alerts or saved != "Test User", \
            f"латиница в имени принята и сохранена без ошибки: name={saved!r}"

        # 3. Недопустимые символы в городе
        acc.update_profile(name=original["name"], city="Москва<script>")
        alerts = " ".join(acc.alerts()).lower()
        acc.open("settings")
        saved_city = acc.profile_values()["city"]
        assert "город" in alerts or "букв" in alerts or "<" not in saved_city, \
            f"спецсимволы в городе сохранены: city={saved_city!r}"

        # 4. Лимит 100 символов
        acc.page.fill("#pname", "Я" * 150)
        acc.page.fill("#pcity", "М" * 150)
        page.wait_for_timeout(300)
        lengths = page.evaluate("""() => ({
            name: document.querySelector('#pname').value.length,
            city: document.querySelector('#pcity').value.length})""")
        assert lengths["name"] <= 100, f"имя не ограничено 100: {lengths}"
        assert lengths["city"] <= 100, f"город не ограничен 100: {lengths}"
    finally:
        acc.open("settings")
        acc.update_profile(name=original["name"], city=original["city"])
        restored = acc.profile_values()
        assert restored["name"] == original["name"], "не удалось восстановить имя профиля"
