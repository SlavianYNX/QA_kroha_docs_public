"""Этап 4. Кластер D — Вёрстка/UI (#160, #178, #193, #214, #215)
Платформы: десктоп, Android (вертикаль), iPad (вертикаль + горизонталь).
Источник: Ретест_Кроха_сценарий.md, таблица этапа 4.
"""
import io

import allure
import pytest
from PIL import Image


# --------------------------------------------------------------------------
# Вспомогательные функции
# --------------------------------------------------------------------------
def _open(page, url):
    page.goto(url, wait_until="domcontentloaded")
    page.wait_for_timeout(2000)
    btn = page.locator("#cookieBannerAccept")
    try:
        if btn.count() and btn.first.is_visible():
            btn.first.click(timeout=4000)
            page.wait_for_timeout(300)
    except Exception:
        pass


def _img(page, full_page=False):
    return Image.open(io.BytesIO(page.screenshot(full_page=full_page))).convert("RGB")


def dimming_report(before, after, modal_box, skip_right=25, step=3, threshold=90):
    """Медиана отношения яркости «после/до» вне зоны модалки.

    skip_right — полоса справа (полоса прокрутки браузера, она не затемняется).
    """
    mb_x0, mb_y0, mb_x1, mb_y1 = modal_box
    w, h = before.size
    ratios, light = [], 0
    for y in range(0, h, step):
        for x in range(0, w - skip_right, step):
            if mb_x0 <= x <= mb_x1 and mb_y0 <= y <= mb_y1:
                continue
            pa = before.getpixel((x, y))
            ra = sum(pa) / 3
            if ra < threshold:
                continue
            rb = sum(after.getpixel((x, y))) / 3
            r = rb / ra
            ratios.append(r)
            if r > 0.92:
                light += 1
    ratios.sort()
    n = len(ratios)
    assert n > 500, f"Слишком мало пикселей для анализа: {n}"
    return {
        "samples": n,
        "median": ratios[n // 2],
        "p05": ratios[int(n * 0.05)],
        "p95": ratios[int(n * 0.95)],
        "light_share": light / n,
    }


# --------------------------------------------------------------------------
# #160 — затемнение фона при окне «Войти» (десктоп)
# --------------------------------------------------------------------------
@pytest.mark.ui
def test_desktop_login_overlay_uniform(page, app_url, sel, shot):
    """Дефект #160: фон под окном «Войти» затемнён ровномерно."""
    with allure.step("Снять фон БЕЗ модалки"):
        _open(page, app_url)
        before = _img(page)

    with allure.step("Открыть окно «Войти»"):
        page.click("a.nav-auth")
        page.wait_for_timeout(1200)
        assert page.locator("#loginModal").is_visible(), "Окно «Войти» не открылось"
        after = _img(page)
        shot("retest_160.png", full_page=False)

    with allure.step("PASSED #160: затемнение есть и оно ровное"):
        mb = page.locator("#loginModal").bounding_box()
        modal_box = (mb["x"] - 10, mb["y"] - 10,
                     mb["x"] + mb["width"] + 10, mb["y"] + mb["height"] + 10)
        rep = dimming_report(before, after, modal_box)
        # затемнение присутствует
        assert rep["median"] < 0.97, (
            f"Фон не затемнён (медиана отношения {rep['median']:.3f})"
        )
        # светлых участков практически нет
        assert rep["light_share"] < 0.05, (
            f"Дефект #160 ВОСПРОИЗВЁЛСЯ: {rep['light_share']:.1%} пикселей "
            f"осталось незатемнёнными (медиана {rep['median']:.3f}, "
            f"95% {rep['p95']:.3f})"
        )
        allure.attach(str(rep), name="dimming", attachment_type=allure.attachment_type.TEXT)


# --------------------------------------------------------------------------
# #178 — плашка сравнения не перекрыта нижним меню (Android, вертикаль)
# --------------------------------------------------------------------------
@pytest.mark.ui
def test_android_compare_not_covered(page, catalog_url, sel, shot):
    """Дефект #178: плашка сравнения не перекрыта нижним меню."""
    page.set_viewport_size({"width": 390, "height": 844})
    with allure.step("Каталог → добавить товар в сравнение"):
        _open(page, catalog_url)
        note = ""
        btn = page.locator(f"{sel['compare_toggle']}:visible").first
        if btn.count():
            btn.click(timeout=8000)
        else:
            note = ("Кнопка «Сравнить» скрыта на ширине <768px "
                    "(CSS: .card-compare { display: none }) — добавлено программно")
            page.eval_on_selector(sel["compare_toggle"], "el => el.click()")
        page.wait_for_timeout(1500)

    with allure.step("Прокрутить вниз и проверить геометрию плашки и меню"):
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        page.wait_for_timeout(800)
        shot("retest_178.png")

        geo = page.evaluate("""([barSel, navSel]) => {
            const bar = document.querySelector(barSel);
            const nav = document.querySelector(navSel);
            const box = el => { if (!el) return null; const r = el.getBoundingClientRect();
                return {x:r.x, y:r.y, w:r.width, h:r.height}; };
            const b = box(bar), n = box(nav);
            const cs = bar ? getComputedStyle(bar) : null;
            const cn = nav ? getComputedStyle(nav) : null;
            let hit = null;
            if (b && b.w && b.h) {
                const el = document.elementFromPoint(b.x + b.w/2, b.y + b.h/2);
                hit = el ? (el.closest(navSel) ? 'bottom-nav' : 'ok') : 'none';
            }
            return {bar:b, nav:n, barDisplay: cs && cs.display, barZ: cs && cs.zIndex,
                    navZ: cn && cn.zIndex, hit,
                    overlap: !!(b && n && b.w && n.w && (b.y + b.h) > n.y)};
        }""", [sel["compare_bar"], sel["bottom_nav"]])

    with allure.step("PASSED #178: плашка не перекрыта нижним меню"):
        assert geo["barDisplay"] != "none" and geo["bar"], (
            "Плашка сравнения не отображается — сценарий недоступен"
        )
        assert not geo["overlap"], (
            f"Дефект #178 ВОСПРОИЗВЁЛСЯ: плашка {geo['bar']} перекрыта "
            f"нижним меню {geo['nav']}"
        )
        assert geo["hit"] == "ok", (
            f"Дефект #178 ВОСПРОИЗВЁЛСЯ: верхний элемент в центре плашки — {geo['hit']}"
        )
        if note:
            allure.attach(note, name="note", attachment_type=allure.attachment_type.TEXT)


# --------------------------------------------------------------------------
# #193 — иллюстрация баннера не обрезается (iPad)
# --------------------------------------------------------------------------
@pytest.mark.ui
@pytest.mark.parametrize("orientation, vp", [
    ("portrait", {"width": 820, "height": 1180}),
    ("landscape", {"width": 1180, "height": 820}),
])
def test_ipad_banner_not_cropped(page, app_url, sel, shot, orientation, vp):
    """Дефект #193: иллюстрация баннера не обрезается в обеих ориентациях."""
    page.set_viewport_size(vp)
    with allure.step(f"Главная, ориентация {orientation}"):
        _open(page, app_url)
        page.evaluate("window.scrollTo(0,0)")
        page.wait_for_timeout(400)
        shot(f"retest_193_{orientation}.png")

    with allure.step(f"PASSED #193 ({orientation}): иллюстрация не обрезана"):
        geo = page.evaluate("""([hSel, aSel]) => {
            const h = document.querySelector(hSel), a = document.querySelector(aSel);
            if (!h || !a) return null;
            const H = h.getBoundingClientRect(), A = a.getBoundingClientRect();
            const hs = getComputedStyle(h);
            return {hero:[H.x,H.y,H.width,H.height], art:[A.x,A.y,A.width,A.height],
                    overflow: hs.overflow,
                    clipped: A.bottom > H.bottom + 1 || A.right > H.right + 1
                          || A.top < H.top - 1 || A.left < H.left - 1,
                    artVisible: A.width > 0 && A.height > 0};
        }""", [sel["hero"], sel["hero_art"]])
        assert geo, "Блок баннера/иллюстрации не найден на странице"
        assert geo["artVisible"], "Иллюстрация баннера не отображается"
        assert not geo["clipped"], (
            f"Дефект #193 ВОСПРОИЗВЁЛСЯ ({orientation}): иллюстрация обрезана. "
            f"hero={geo['hero']}, art={geo['art']}, overflow={geo['overflow']}"
        )


# --------------------------------------------------------------------------
# #214 / #215 — прозрачный фон иконки «Глаз» (Android)
# --------------------------------------------------------------------------
def _eye_check(page, sel, defect_id, fill_selector):
    page.fill(fill_selector, "TestPass123!")
    page.wait_for_timeout(300)
    page.focus(fill_selector)
    page.mouse.move(2, 2)          # убираем курсор, чтобы не ловить стиль :hover
    page.wait_for_timeout(300)

    eye = page.locator(f"{sel['pass_toggle']}:visible").first
    assert eye.count(), "Иконка «Глаз» не найдена"
    before = eye.evaluate("el => getComputedStyle(el).backgroundColor")

    eye.evaluate("el => el.click()")
    page.wait_for_timeout(300)
    page.mouse.move(2, 2)
    after = eye.evaluate("el => getComputedStyle(el).backgroundColor")
    visible_type = page.eval_on_selector(fill_selector, "el => el.type")
    shot_name = f"retest_{defect_id}.png"
    return before, after, visible_type, shot_name


@pytest.mark.ui
@pytest.mark.parametrize("defect_id", ["214", "215"])
def test_android_eye_icon_transparent(page, app_url, config, sel, shot, defect_id):
    """Дефекты #214 («Вход») и #215 («Регистрация»): фон иконки «Глаз» прозрачный."""
    page.set_viewport_size({"width": 390, "height": 844})
    login_url = config["login_url"]
    register_url = config["register_url"]

    with allure.step(f"Дефект #{defect_id}: открыть форму и ввести пароль"):
        if defect_id == "214":
            _open(page, login_url)
            fill_sel = "#password"
        else:
            _open(page, register_url)
            fill_sel = "#password"
        before, after, input_type, shot_name = _eye_check(
            page, sel, defect_id, fill_sel)
        shot(shot_name)

    with allure.step(f"PASSED #{defect_id}: фон иконки прозрачный"):
        transparent = ("rgba(0, 0, 0, 0)", "transparent")
        assert before in transparent, (
            f"Дефект #{defect_id} ВОСПРОИЗВЁЛСЯ: фон иконки «Глаз» "
            f"непрозрачен при курсоре в поле ({before})"
        )
        assert after in transparent, (
            f"Дефект #{defect_id} ВОСПРОИЗВЁЛСЯ: после клика фон иконки "
            f"непрозрачен ({after})"
        )
        assert input_type == "text", "Иконка «Глаз» не показала пароль"

    with allure.step(f"Регресс #{defect_id}: маскировка пароля"):
        page.eval_on_selector(fill_sel, "el => el.focus()")
        page.locator(f"{sel['pass_toggle']}:visible").first.evaluate("el => el.click()")
        page.wait_for_timeout(200)
        assert page.eval_on_selector(fill_sel, "el => el.type") == "password"

    if defect_id == "214":
        with allure.step("Регресс #214: ошибка неверного пароля (связан дефект #213)"):
            page.click("form button[type='submit']")
            page.wait_for_timeout(1500)
            err = page.locator("[role='alert'], .form-error, .field-error, .error, "
                               ".auth-error, .kr-alert, .login-error")
            assert err.count() > 0, (
                "После отправки неверного пароля нет сообщения об ошибке"
            )
