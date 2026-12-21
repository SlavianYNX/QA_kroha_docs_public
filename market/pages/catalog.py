"""Каталог: разделы, фильтры, карточки, сравнение."""
from __future__ import annotations

import re
from urllib.parse import urlencode, urljoin

from playwright.sync_api import Page

from market import settings
from market.pages.base import BasePage


def parse_price(text: str) -> int | None:
    """«2 500 ₽» -> 2500, «Отдам даром» -> None."""
    digits = re.sub(r"[^\d]", "", text or "")
    return int(digits) if digits else None


class CatalogPage(BasePage):
    def __init__(self, page: Page):
        super().__init__(page)

    def open(self, section: str = "all", **params) -> "CatalogPage":
        query = {"type": section, **params}
        url = settings.BASE_URL.split("index.php")[0] + "index.php?" + urlencode(query)
        self.goto(url, 700)
        self._open_filters()
        return self

    def _open_filters(self) -> "CatalogPage":
        """Раскрыть блок фильтров, если он свёрнут.

        Панель может быть уже открыта (например, активен фильтр): в этом случае
        повторный клик по «Фильтры» её закрывает и скрывает сообщения валидации.
        """
        toggle = self.page.locator("button.filter-toggle:visible, #filtersToggle:visible")
        if toggle.count():
            opened = self.page.evaluate("""() => {
                const t = document.querySelector('button.filter-toggle, #filtersToggle');
                if (!t) return false;
                return t.classList.contains('is-open') ||
                       t.getAttribute('aria-expanded') === 'true'; }""")
            if opened:
                return self
            try:
                toggle.first.click(timeout=3000)
                self.page.wait_for_timeout(400)
            except Exception:
                pass
        return self

    # ------------------------------------------------------------- данные --
    def cards(self) -> list[dict]:
        return self.page.evaluate("""() => [...document.querySelectorAll('.card')].map(c => {
            const t = c.querySelector('.card-title');
            const a = t ? t.querySelector('a') : null;
            const badges = [...c.querySelectorAll('.card-badges .badge')]
                .map(b => (b.innerText || '').trim());
            return {
                title: t ? t.innerText.trim() : '',
                price: (c.querySelector('.card-price') || {}).innerText || '',
                href: a ? a.getAttribute('href') : '',
                badges,
                promoted: c.classList.contains('is-promoted') ||
                          /promo|boost|podnyat|is-pinned/i.test(c.outerHTML.slice(0, 1200))
            };
        })""")

    def hint(self) -> str:
        try:
            return self.page.locator(".filters-hint").first.inner_text().strip()
        except Exception:
            return ""

    def search(self, query: str) -> "CatalogPage":
        """Поиск через поле в шапке (#header-q)."""
        box = self.page.locator("#header-q:visible").first
        box.fill(query)
        box.press("Enter")
        self.page.wait_for_load_state("domcontentloaded")
        self.page.wait_for_timeout(1200)
        return self

    def open_first(self) -> str:
        """Открыть первую карточку по её href, вернуть заголовок.

        Клик по заголовку иногда проигрывает гонку с AJAX-перерисовкой выдачи,
        поэтому переходим по ссылке напрямую; клик — резервный путь.
        """
        data = self.page.evaluate("""() => {
            const a = document.querySelector('.card-title a');
            return a ? {title: a.innerText.trim(), href: a.getAttribute('href')} : null; }""")
        if data and data.get("href"):
            self.goto(urljoin(self.page.url, data["href"]), 700)
            self.accept_cookies()
            return data["title"]
        title = self.page.evaluate("""() => {
            const a = document.querySelector('.card-title a');
            if (!a) return '';
            const t = a.innerText.trim();
            a.click();
            return t; }""")
        self.page.wait_for_load_state("domcontentloaded")
        self.page.wait_for_timeout(700)
        return title

    def active_tab(self) -> str:
        try:
            return self.page.locator("a.tab.is-active").first.inner_text().strip()
        except Exception:
            return ""

    def tab_click(self, label: str) -> "CatalogPage":
        self.page.click(f"a.tab:has-text('{label}')")
        self.page.wait_for_load_state("domcontentloaded")
        self.page.wait_for_timeout(700)
        return self

    def empty_state(self) -> bool:
        return bool(self.page.locator(".empty-state").count()) or \
            "Ничего не найдено" in self.text(3000)

    def hint_count(self) -> int:
        m = re.search(r"(\d+)", self.hint())
        return int(m.group(1)) if m else -1

    # ------------------------------------------------------------ фильтры --
    def set_filter(self, selector: str, value: str) -> "CatalogPage":
        self.page.fill(selector, value)
        return self

    def apply(self) -> "CatalogPage":
        """Нажать «Применить». Ждёт навигацию; при клиентской валидации её нет."""
        selector = "#filtersForm button[type=submit]"
        clicked = False
        for _ in range(3):
            try:
                with self.page.expect_navigation(timeout=8000):
                    self.page.click(selector, timeout=4000)
                clicked = True
                break
            except Exception:
                # либо кнопка ещё не готова, либо форма не уходит (валидация)
                if self.page.locator(selector).count():
                    try:
                        clicked = True
                        self.page.click(selector, timeout=4000)
                    except Exception:
                        clicked = False
                    break
                self.page.wait_for_timeout(400)
        if not clicked:
            try:
                self.page.click(selector, timeout=3000)
            except Exception:
                pass
        try:
            self.page.wait_for_load_state("domcontentloaded", timeout=8000)
        except Exception:
            pass
        self.page.wait_for_timeout(600)
        return self

    def _read(self, script: str, arg=None):
        """page.evaluate с ретраем: перерисовка/навигация может оборвать контекст."""
        last = None
        for attempt in range(3):
            try:
                return (self.page.evaluate(script) if arg is None
                        else self.page.evaluate(script, arg))
            except Exception as exc:  # noqa: BLE001 - ждём, пока страница успокоится
                last = exc
                try:
                    self.page.wait_for_load_state("domcontentloaded", timeout=6000)
                except Exception:
                    pass
                self.page.wait_for_timeout(700)
        raise last

    def set_field(self, name: str, value: str) -> "CatalogPage":
        """Заполнить поле фильтра по name (input или select)."""
        self._open_filters()
        field = self.page.locator(f"#filtersForm [name={name}]").first
        tag = field.evaluate("e => e.tagName")
        if tag == "SELECT":
            field.select_option(value=value)
        else:
            field.fill(value)
        return self

    def field_value(self, name: str) -> str:
        return self.page.locator(f"#filtersForm [name={name}]").first.input_value()

    def field_options(self, name: str) -> list[tuple[str, str]]:
        """[(value, label)] для select-фильтра."""
        return self.page.evaluate("""(n) => {
            const s = document.querySelector('#filtersForm select[name="'+n+'"]');
            if (!s) return [];
            return [...s.options].map(o => [o.value, (o.text || '').trim()]); }""", name)

    def active_chips(self) -> list[str]:
        """Видимые чипы активных фильтров рядом с выдачей."""
        return self.page.evaluate("""() => [...document.querySelectorAll('.active-filters .chip, .filters-active .chip, .chips .chip')]
            .map(c => (c.innerText || '').trim())
            .filter(t => t && !/^×$/.test(t))""")

    def age_ranges(self) -> list[tuple[int, int]]:
        """Диапазоны возраста из чипов карточек («0–5 лет» → (0, 5))."""
        texts = self.page.evaluate("""() => [...document.querySelectorAll('.card .chip')]
            .map(c => (c.innerText || '').trim())
            .filter(t => /лет|год/.test(t))""")
        out: list[tuple[int, int]] = []
        for t in texts:
            nums = re.findall(r"\d+", t)
            if len(nums) >= 2:
                out.append((int(nums[0]), int(nums[1])))
            elif nums:
                out.append((int(nums[0]), int(nums[0])))
        return out

    def age_chips(self) -> list[int]:
        """Возраста, размеченные на карточках («0–5 лет», «6–8 лет»)."""
        return [n for pair in self.age_ranges() for n in pair]

    def set_checkbox(self, name: str, checked: bool = True) -> "CatalogPage":
        """Отметить чекбокс фильтра (used / giveaway), раскрыв панель при необходимости."""
        box = self.page.locator(f"#filtersForm input[name={name}]")
        if not box.count():
            self._open_filters()
            box = self.page.locator(f"#filtersForm input[name={name}]")
        target = box.first
        try:
            target.set_checked(checked, timeout=4000, force=True)
        except Exception:
            self.page.evaluate(
                "(args) => { const b = document.querySelector('#filtersForm input[name=\""
                "+args.name+\"\"]'); if (b) { b.checked = args.on; "
                "b.dispatchEvent(new Event('change', {bubbles: true})); } }",
                {"name": name, "on": checked})
        return self

    def filter_active(self, name: str) -> bool:
        return bool(self.page.evaluate(
            "(n) => { const b = document.querySelector('#filtersForm input[name=\"'+n+'\"]');"
            " return !!(b && b.checked); }", name))

    def card_details(self) -> list[dict]:
        """Карточки с чипами (состояние/возраст/город) и числовой ценой."""
        return self.page.evaluate("""() => [...document.querySelectorAll('.card')].map(c => {
            const t = c.querySelector('.card-title');
            return {
                title: t ? t.innerText.trim() : '',
                priceText: ((c.querySelector('.card-price') || {}).innerText || '').trim(),
                badges: [...c.querySelectorAll('.card-badges .badge')].map(b => b.innerText.trim()),
                chips: [...c.querySelectorAll('.chip')].map(b => b.innerText.trim()),
                promoted: c.classList.contains('is-promoted')
            };
        })""")

    def reset(self) -> "CatalogPage":
        self.open()
        return self

    def reset_link(self) -> "CatalogPage":
        """Нажать кнопку «Сброс» в панели фильтров."""
        self._open_filters()
        link = self.page.locator("a:has-text('Сброс'), button:has-text('Сброс')")
        if link.count():
            link.first.click()
            self.page.wait_for_load_state("domcontentloaded")
            self.page.wait_for_timeout(600)
        return self

    def sort(self, value: str) -> "CatalogPage":
        """Сортировка через URL: newest | price_asc | price_desc."""
        return self.open("items", sort=value)

    def promoted_flags(self) -> list[bool]:
        return self.page.evaluate("""() => [...document.querySelectorAll('.card')]
            .map(c => c.classList.contains('is-promoted'))""")

    # ---------------------------------------------------------- сравнение --
    def compare_count(self) -> int:
        try:
            return int(self.page.locator("#compareBar [data-compare-count]").first.inner_text())
        except Exception:
            return 0

    def compare_pressed(self) -> int:
        """Сколько карточек помечено выбранными (aria-pressed=true)."""
        return int(self.page.evaluate(
            "() => document.querySelectorAll('.card-compare[aria-pressed=\"true\"]').length"))

    def compare_names(self) -> list[str]:
        try:
            text = self.page.locator("#compareBar [data-compare-names]").first.inner_text()
        except Exception:
            return []
        return [n.strip() for n in text.split("·") if n.strip()]

    def compare_open_href(self) -> str:
        try:
            return self.page.locator("#compareBar [data-compare-open]").first.get_attribute("href") or ""
        except Exception:
            return ""

    def compare_next_click(self) -> bool:
        """Нажать следующую невыбранную карточку. False, если все выбраны/заблокированы."""
        return bool(self.page.evaluate("""() => {
            const b = [...document.querySelectorAll('.card-compare')]
                .find(x => x.getAttribute('aria-pressed') !== 'true'
                        && x.getAttribute('aria-disabled') !== 'true'
                        && !x.disabled);
            if (!b) return false;
            b.click();
            return true; }"""))

    def compare_toggle_off_first(self) -> bool:
        return bool(self.page.evaluate("""() => {
            const b = document.querySelector('.card-compare[aria-pressed="true"]');
            if (!b) return false;
            b.click();
            return true; }"""))

    def compare_add(self, n: int = 2) -> int:
        if self.has("#compareBar"):
            self.compare_clear()
        if not self.has(".card-compare"):
            return 0
        for _ in range(n * 4):
            if self.compare_count() >= n:
                break
            clicked = self.page.evaluate("""() => {
                const b = [...document.querySelectorAll('.card-compare')]
                    .find(x => x.getAttribute('aria-pressed') !== 'true'
                            && !x.classList.contains('is-on'));
                if (!b) return false;
                b.click();
                return true;
            }""")
            if not clicked:
                break
            self.page.wait_for_timeout(350)
        return self.compare_count()

    def compare_clear(self) -> "CatalogPage":
        try:
            self.page.evaluate("""() => {
                const b = document.querySelector('#compareBar [data-compare-clear]');
                if (b) b.click();
            }""")
            self.page.wait_for_timeout(500)
        except Exception:
            pass
        return self

    def compare_bar_hidden(self) -> bool:
        try:
            return not self.page.locator("#compareBar").first.is_visible()
        except Exception:
            return True

    def open_compare(self) -> "CatalogPage":
        self.page.click("#compareBar [data-compare-open]", timeout=5000)
        self.page.wait_for_load_state("domcontentloaded")
        self.page.wait_for_timeout(500)
        return self
