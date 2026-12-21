#!/usr/bin/env python3
"""Автоматические проверки дефектов формы создания объявления/аукциона.

Вызов: run(page, log), где log(num, verdict, fact, shot="").
PASS    — дефект не воспроизводится;
FAIL    — дефект воспроизводится;
BLOCKED / ERROR — проверить невозможно.
"""
import os
import random
import re
import tempfile
import time
from collections import Counter
from pathlib import Path

from sweep_utils import goto, login, open_post, err_texts, shot, body_text, val, has, CFG

DESCRIPTION = "Описание лота для проверки формы, состояние хорошее, самовывоз."
_TMPDIR = None


# ---------------------------------------------------------------- helpers --
def _tmpdir():
    global _TMPDIR
    if _TMPDIR is None:
        _TMPDIR = Path(tempfile.mkdtemp(
            prefix="sweep_g2_", dir=os.environ.get("TEMP") or tempfile.gettempdir()))
    return _TMPDIR


def _images():
    """Готовит jfif/png/txt и 9 маленьких jpg для загрузки в форму."""
    from PIL import Image
    d = _tmpdir()
    jfif = d / "g2_only.jfif"
    png = d / "g2_only.png"
    txt = d / "g2_only.txt"
    Image.new("RGB", (240, 180), (90, 140, 190)).save(jfif, "JPEG")
    Image.new("RGB", (240, 180), (90, 190, 140)).save(png, "PNG")
    txt.write_text("not an image", encoding="utf-8")
    photos = []
    for i in range(1, 10):
        p = d / f"g2_photo_{i}.jpg"
        Image.new("RGB", (160 + i, 120 + i), (i * 23 % 255, 140, 190)).save(p, "JPEG")
        photos.append(p)
    return jfif, png, txt, photos


def _uniq(prefix):
    """Уникальный заголовок без цифр в словах.

    Валидатор требует слово из 3+ букв и не считает слово с цифрами
    («возраст207») буквенным. Поэтому цифры из префикса убираем, а
    уникальность даём буквенным суффиксом.
    """
    word = re.sub(r"\d+", "", prefix).strip() or "лот"
    suffix = "".join(random.choice("абвгдежзиклмнопрстуфхцчшщэюя")
                     for _ in range(6))
    return f"Г2 {word} {suffix}"


def _digits_title():
    return str(int(time.time())) + str(random.randint(100, 999))


def _fresh(page, kind="Объявление"):
    """Открыть чистую форму создания лота через «Разместить» → тип лота.

    На стенде `post.php` редиректит на главную; форма показывается на
    `index.php` после клика по ссылке в шапке и выбора типа.
    """
    for _ in range(3):
        goto(page, CFG["base_url"], 500)
        cta = page.locator("a.nav-cta")
        try:
            if cta.count() and cta.first.is_visible():
                cta.first.click(timeout=5000)
            elif cta.count():
                cta.first.evaluate("e => e.click()")
        except Exception:
            if cta.count():
                try:
                    cta.first.evaluate("e => e.click()")
                except Exception:
                    pass
        page.wait_for_timeout(500)
        card = page.locator(f".post-kind-card:has-text('{kind}')")
        if card.count() and card.first.is_visible():
            try:
                card.first.click(timeout=5000)
                page.wait_for_timeout(600)
            except Exception:
                pass
        restart = page.locator("button:has-text('Начать заново')")
        if restart.count() and restart.first.is_visible():
            try:
                restart.first.click(timeout=3000)
                page.wait_for_timeout(600)
            except Exception:
                pass
        if has(page, "#title"):
            return
    raise RuntimeError(f"форма создания лота не открылась (URL={page.url})")


def _fill(page, title, photo=None, age_max="3", kind="advert",
          description=DESCRIPTION):
    page.fill("#title", title)
    page.fill("#description", description)
    price_sel = "#start_price" if kind == "auction" else "#price"
    if has(page, price_sel):
        page.fill(price_sel, "500")
    if has(page, "#category"):
        page.select_option("#category", index=1)
    if has(page, "#condition_label"):
        page.select_option("#condition_label", index=1)
    if has(page, "#city"):
        page.fill("#city", "Москва")
    page.fill("#age_min", "0")
    if age_max is not None:
        page.fill("#age_max", age_max)
    if photo is not None:
        page.set_input_files("#photos", str(photo))
        page.wait_for_timeout(400)


def _submit(page, wait=1200):
    page.click("button.post-submit")
    page.wait_for_timeout(wait)


def _vis_errors(page):
    return page.evaluate("""() => [...document.querySelectorAll(
        '.field-error,.alert,[role=alert],.photo-dropzone-error,'
        + '[id*=error],[class*=error-text]')]
        .filter(e => e.getBoundingClientRect().width && e.innerText.trim())
        .map(e => e.innerText.trim())""")


def _all_text(page):
    try:
        return " ".join([body_text(page)] + err_texts(page) + _vis_errors(page))
    except Exception:
        return body_text(page)


def _rate_limited(page):
    return "Слишком много объявлений" in _all_text(page)


def _limit_state(page, selector, limit_id):
    """Состояние поля и подсказки счётчика символов."""
    return page.evaluate("""([sel, id]) => {
        const e = document.querySelector(sel);
        const l = document.getElementById('char-limit-' + id);
        const s = e ? getComputedStyle(e) : null;
        return {
            len: e ? String(e.value).length : 0,
            aria: e ? e.getAttribute('aria-invalid') : null,
            border: s ? s.borderColor : '',
            bg: s ? s.backgroundColor : '',
            limit: l ? l.innerText.trim() : '',
            cls: l ? l.className : '',
            color: l ? getComputedStyle(l).color : ''
        };
    }""", [selector, limit_id])


def _limit_after(page, selector, limit_id, length):
    """Заполняет поле ровно заданным числом символов и возвращает состояние."""
    page.fill(selector, "")
    page.fill(selector, "X" * length)
    page.wait_for_timeout(300)
    return _limit_state(page, selector, limit_id)


def _visual_red(state):
    """Красная рамка поля (атрибут aria-invalid сам по себе не подсветка)."""
    m = re.search(r"rgb\((\d+),\s*(\d+),\s*(\d+)\)", state.get("border", ""))
    return bool(m and int(m.group(1)) > 150
                and int(m.group(2)) < 110 and int(m.group(3)) < 110)


def _state_fact(prefix, state):
    return (f"{prefix}: len={state['len']}, aria={state['aria']}, "
            f"border={state['border']}, hint='{state['limit']}' "
            f"({state['cls']})")


def _photo_nums(page):
    return page.evaluate("""() => [...document.querySelectorAll(
        '#photoPreviews .photo-preview')].map(e => ({
            num: e.querySelector('.photo-preview-num')
                   ? e.querySelector('.photo-preview-num').innerText.trim() : '',
            first: e.classList.contains('is-first'),
            cover: e.querySelector('.photo-preview-cover')
                   ? e.querySelector('.photo-preview-cover').innerText.trim() : ''
        }))""")


def _photo_count(page):
    return page.evaluate("""() => {
        const e = document.querySelector('#photoCount');
        return e ? e.innerText.trim() : '';
    }""")


# ------------------------------------------------------------------- run ---
def run(page, log):
    page.set_default_timeout(15000)
    jfif = png = txt = None
    photos = []

    def check(num, fn):
        verdict, fact = "ERROR", ""
        for attempt in range(2):
            try:
                verdict, fact = fn()
                fact = str(fact)[:400]
                break
            except Exception as exc:
                verdict = "ERROR"
                fact = f"{type(exc).__name__}: {exc}"[:400]
                if attempt == 0:
                    # Стенд иногда не открывает форму создания лота с первого раза.
                    try:
                        login(page)
                    except Exception:
                        pass
                    page.wait_for_timeout(600)
        try:
            s = shot(page, f"g2_{num}")
        except Exception:
            s = ""
        log(num, verdict, fact, s)

    try:
        if not login(page):
            for n in (9, 10, 14, 15, 16, 119, 152, 153, 154, 155, 179, 180,
                      205, 206, 207, 210, 211, 216, 226, 228):
                log(n, "BLOCKED", "не удалось авторизоваться")
            return
    except Exception as exc:
        for n in (9, 10, 14, 15, 16, 119, 152, 153, 154, 155, 179, 180,
                  205, 206, 207, 210, 211, 216, 226, 228):
            log(n, "BLOCKED", f"ошибка входа: {type(exc).__name__}: {exc}"[:300])
        return

    try:
        jfif, png, txt, photos = _images()
    except Exception as exc:
        # Проверки, которым нужны файлы, сами сообщат BLOCKED.
        jfif = png = txt = None
        photos = []
        _IMG_ERROR = f"{type(exc).__name__}: {exc}"
    else:
        _IMG_ERROR = None

    # ----- #9: «Возраст, до» -------------------------------------------
    def c9():
        _fresh(page)
        required = page.evaluate("""() => {
            const e = document.querySelector('#age_max');
            return !!(e && (e.required || e.hasAttribute('required')));
        }""")
        label = page.locator("label[for=age_max]").first.inner_text().strip()
        if required:
            # Поле помечено обязательным — сценарий «необязательного поля» недоступен,
            # лишний лот публиковать не нужно.
            return "PASS", (f"поле '{label}' помечено обязательным, "
                            "дефект 'необязательное поле блокирует публикацию' не воспроизводится")
        _fill(page, _uniq("возраст9"), photo=photos[0] if photos else None,
              age_max=None)
        _submit(page, 1500)
        text = _all_text(page)
        age_err = "Укажите возраст" in text
        published = "/item/" in page.url
        if age_err:
            verdict = "FAIL"
        elif published:
            verdict = "PASS"
        else:
            verdict = "BLOCKED"
        return verdict, (f"поле '{label}', required={required}, "
                         f"опубликовано={published}, ошибка 'Укажите возраст'={age_err}")
    check(9, c9)

    # ----- #10: описание 5000 символов ---------------------------------
    def c10():
        _fresh(page)
        page.fill("#description", "О" * 5000)
        page.wait_for_timeout(250)
        n = len(val(page, "#description"))
        limit = _limit_state(page, "#description", 8)["limit"]
        return ("PASS" if n == 5000 else "FAIL",
                f"введено 5000, в поле {n} символов; подсказка='{limit}'")
    check(10, c10)

    # ----- #14: jfif принимается / txt отклоняется ----------------------
    def c14():
        if not jfif or not txt:
            return "BLOCKED", f"не удалось подготовить файлы: {_IMG_ERROR}"
        _fresh(page)
        page.set_input_files("#photos", str(jfif))
        page.wait_for_timeout(900)
        jfif_previews = len(_photo_nums(page))
        jfif_errs = _vis_errors(page)
        _fresh(page)
        page.set_input_files("#photos", str(txt))
        page.wait_for_timeout(900)
        txt_previews = len(_photo_nums(page))
        txt_errs = _vis_errors(page)
        txt_rejected = txt_previews == 0 and any(
            "формат" in e.lower() or "файл" in e.lower() for e in txt_errs)
        if not txt_rejected:
            verdict = "FAIL"
        elif jfif_previews > 0:
            verdict = "FAIL"   # jfif принят — дефект воспроизводится
        else:
            verdict = "PASS"
        return verdict, (f"jfif: превью={jfif_previews}, ошибки={jfif_errs}; "
                         f"txt: превью={txt_previews}, ошибки={txt_errs}")
    check(14, c14)

    # ----- #15: сохранение черновика ------------------------------------
    def c15():
        _fresh(page)
        title = _uniq("черновик15")
        _fill(page, title)
        page.click("#saveDraftBtn")
        page.wait_for_timeout(1800)
        text = _all_text(page)
        save_err = "Не удалось сохранить черновик" in text
        goto(page, CFG["account_url"] + "?tab=drafts", 900)
        found = title in body_text(page)
        if save_err or not found:
            return "FAIL", f"ошибка сохранения={save_err}, черновик в списке={found}"
        return "PASS", f"черновик '{title}' найден в кабинете; ошибок сохранения нет"
    check(15, c15)

    # ----- #16: аукцион без фотографий ----------------------------------
    def c16():
        _fresh(page, "Аукцион")
        label = page.locator("label[for=photos]").first.inner_text().strip()
        _fill(page, _uniq("аукцион16"), kind="auction")
        _submit(page, 2000)
        text = _all_text(page)
        blocked = "Добавьте хотя бы одну фотографию." in text
        published = "/item/" in page.url
        if published:
            verdict = "FAIL"
        elif blocked and "*" in label:
            verdict = "PASS"
        else:
            verdict = "BLOCKED"
        return verdict, (f"метка='{label}', без фото публикация заблокирована={blocked}, "
                         f"лот опубликован={published}")
    check(16, c16)

    # ----- #119: нет ошибки «Не удалось получить ответ сервера» ----------
    def c119():
        _fresh(page)
        _fill(page, _uniq("проверка119"), photo=photos[0] if photos else None)
        _submit(page, 2500)
        text = _all_text(page)
        server_err = "Не удалось получить ответ сервера" in text
        published = "/item/" in page.url
        limited = "Слишком много объявлений" in text
        form_ok = page.locator("form").count() > 0
        if server_err:
            verdict = "FAIL"
        elif published:
            verdict = "PASS"
        elif limited and form_ok:
            # Публикация заблокирована лимитом стенда, но ajax-ошибки сервера нет.
            verdict = "PASS"
        else:
            verdict = "BLOCKED"
        return verdict, (f"серверная ошибка={server_err}, лот опубликован={published}, "
                         f"лимит публикаций={limited}, URL={page.url[-60:]}")
    check(119, c119)

    # ----- #152: дублирование сообщения валидации ------------------------
    def c152():
        _fresh(page)
        page.fill("#title", "abc")   # короче минимума в 5 символов
        page.wait_for_timeout(350)
        errs = _vis_errors(page)
        norm = [re.sub(r"\s+", " ", e).strip() for e in errs]
        dups = {k: v for k, v in Counter(norm).items() if v > 1}
        if not errs:
            return "BLOCKED", "сообщение валидации не появилось"
        return ("FAIL" if dups else "PASS",
                f"ошибки={norm}, дубли={dups}")
    check(152, c152)

    # ----- #153: нумерация главного фото после ошибки валидации ----------
    def c153():
        if len(photos) < 3:
            return "BLOCKED", f"нет фото: {_IMG_ERROR}"
        _fresh(page)
        page.set_input_files("#photos", [str(photos[0]), str(photos[1])])
        page.wait_for_timeout(700)
        page.fill("#title", "abc")
        _submit(page, 900)
        before = _photo_nums(page)
        page.set_input_files("#photos", str(photos[2]))
        page.wait_for_timeout(700)
        after = _photo_nums(page)
        ok = ([p["num"] for p in before] == ["1", "2"]
              and [p["num"] for p in after] == ["1", "2", "3"]
              and after[0]["first"] and "ЛАВНАЯ" in after[0]["cover"])
        return ("PASS" if ok else "FAIL",
                f"после ошибки={before}, после добавления={after}, счётчик={_photo_count(page)}")
    check(153, c153)

    # ----- #154: лимит 8 фото после ошибки валидации ---------------------
    def c154():
        if len(photos) < 9:
            return "BLOCKED", f"нет фото: {_IMG_ERROR}"
        _fresh(page)
        page.set_input_files("#photos", [str(p) for p in photos[:8]])
        page.wait_for_timeout(900)
        before = _photo_nums(page)
        page.fill("#title", "abc")
        _submit(page, 900)
        after_error = _photo_nums(page)
        page.locator("#photoPreviews .photo-preview-remove").first.click()
        page.wait_for_timeout(400)
        after_delete = _photo_nums(page)
        page.set_input_files("#photos", str(photos[8]))
        page.wait_for_timeout(800)
        after_add = _photo_nums(page)
        ok = (len(before) == 8 and len(after_error) == 8
              and len(after_delete) == 7 and len(after_add) == 8
              and [p["num"] for p in after_add] == [str(i) for i in range(1, 9)])
        return ("PASS" if ok else "FAIL",
                f"до={len(before)}, после ошибки={len(after_error)}, "
                f"после удаления={len(after_delete)}, после 9-го файла={len(after_add)}, "
                f"счётчик={_photo_count(page)}")
    check(154, c154)

    # ----- #155/#179/#180: ровно лимит — поле не выделяется -------------
    def c155():
        _fresh(page)
        # Счётчик поля берём из его aria-describedby (char-limit-N), а не
        # хардкодом: у #title это char-limit-6.
        lid = page.evaluate("""() => {
            const e = document.querySelector('#title');
            const d = (e.getAttribute('aria-describedby') || '').split(/\\s+/)[0] || '';
            return d.replace('char-limit-', '') || '6';
        }""")
        # Настоящий набор с клавиатуры длиннее лимита. Текст — без
        # 5-кратных повторов одного символа: иначе срабатывает отдельное
        # правило валидации («Не повторяйте один символ пять и более раз»)
        # и поле краснеет не из-за лимита (ложный FAIL 07.12.2026).
        page.click("#title")
        page.keyboard.type("Кроха обьявление тест ретест лимит заголовка номер "
                           "два три четыре пять " * 4)
        page.wait_for_timeout(350)
        s = _limit_state(page, "#title", lid)
        err = page.evaluate("""() =>
            (document.getElementById('listing-title-error-1') || {}).innerText || ''""")
        ok = (s["len"] == 200 and not _visual_red(s) and not err.strip())
        return ("PASS" if ok else "FAIL",
                _state_fact("заголовок: набор длиннее лимита", s)
                + f"; ошибка поля={err.strip()[:60]!r}")
    check(155, c155)

    def c179():
        _fresh(page)
        s = _limit_after(page, "#size", 6, 20)
        return ("PASS" if s["len"] == 20 and not _visual_red(s) else "FAIL",
                _state_fact("размер 20", s))
    check(179, c179)

    def c180():
        _fresh(page)
        s = _limit_after(page, "#description", 8, 5000)
        return ("PASS" if s["len"] == 5000 and not _visual_red(s) else "FAIL",
                _state_fact("описание 5000", s))
    check(180, c180)

    # ----- #205/#206/#210/#211/#216: лимит+1 — поле выделяется ---------
    def c205():
        _fresh(page)
        s = _limit_after(page, "#title", 5, 201)
        red = _visual_red(s)
        return ("PASS" if red else "FAIL",
                _state_fact("заголовок 201 (красная рамка=%s)" % red, s))
    check(205, c205)

    def c206():
        _fresh(page)
        s = _limit_after(page, "#size", 6, 21)
        red = _visual_red(s)
        return ("PASS" if red else "FAIL",
                _state_fact("размер 21 (красная рамка=%s)" % red, s))
    check(206, c206)

    # ----- #207: несколько нулей в «Возраст, от» ------------------------
    def c207():
        _fresh(page)
        _fill(page, _uniq("возраст207"), photo=photos[0] if photos else None,
              age_max="3")
        page.fill("#age_min", "000")
        _submit(page, 1800)
        errs = _vis_errors(page)
        if not errs and "/item/" not in page.url:
            page.wait_for_timeout(1200)
            errs = _vis_errors(page)
        s = _limit_state(page, "#age_min", 0)  # счётчика нет, состояние поля есть
        age_err = any("Возраст" in e for e in errs)
        published = "/item/" in page.url
        marked = s["aria"] == "true" or _visual_red(s)
        limited = "Слишком много объявлений" in " ".join(errs)
        if limited:
            verdict = "BLOCKED"
        elif published or not age_err or not marked:
            verdict = "FAIL"
        else:
            verdict = "PASS"
        return verdict, (f"ошибки={errs}, field aria={s['aria']}, "
                         f"рамка={s['border']}, опубликовано={published}, "
                         f"лимит публикаций={limited}")
    check(207, c207)

    def c210():
        _fresh(page)
        s = _limit_after(page, "#description", 8, 5001)
        red = _visual_red(s)
        return ("PASS" if red else "FAIL",
                _state_fact("описание 5001 (красная рамка=%s)" % red, s))
    check(210, c210)

    def c211():
        _fresh(page)
        s100 = _limit_after(page, "#city", 7, 100)
        s101 = _limit_after(page, "#city", 7, 101)
        red = _visual_red(s101)
        ok = s100["len"] == 100 and red
        return ("PASS" if ok else "FAIL",
                _state_fact("город 100", s100) + " | " +
                _state_fact("город 101 (красная рамка=%s)" % red, s101))
    check(211, c211)

    def c216():
        _fresh(page)
        if not has(page, "#farewell_enabled"):
            return "BLOCKED", "нет чекбокса открытки «Имя ребёнка»"
        page.check("#farewell_enabled")
        s60 = _limit_after(page, "#farewell_child_name", 9, 60)
        page.fill("#farewell_child_name", "И" * 61)
        page.wait_for_timeout(250)
        s61 = _limit_state(page, "#farewell_child_name", 9)
        red = _visual_red(s61)
        ok = s60["len"] == 60 and red
        return ("PASS" if ok else "FAIL",
                _state_fact("имя ребёнка 60", s60) + " | " +
                _state_fact("имя ребёнка 61 (красная рамка=%s)" % red, s61))
    check(216, c216)

    # ----- #226/#228: только цифры и спецсимволы -------------------------
    def c226():
        _fresh(page)
        page.fill("#title", _uniq("описание226"))
        page.fill("#description", "1234567890!@#$%^&*()")
        page.wait_for_timeout(350)
        errs = _vis_errors(page)
        # Дефект: описание из цифр/спецсимволов принимается. Любая ошибка
        # валидации описания означает, что значение отклонено.
        desc_err = [e for e in errs if any(w in e.lower() for w in
                    ("букв", "знак", "описан"))]
        return ("PASS" if desc_err else "FAIL",
                f"ошибки валидации={errs}, ошибка описания={desc_err}")
    check(226, c226)

    def c228():
        _fresh(page)
        page.fill("#title", "?((:%№;%:?*(*?:%;№.")
        page.wait_for_timeout(300)
        special_errs = _vis_errors(page)
        digits = _digits_title()
        page.fill("#title", digits)
        page.wait_for_timeout(300)
        digit_errs = _vis_errors(page)
        if not special_errs:
            verdict = "BLOCKED"
        elif not digit_errs:
            verdict = "FAIL"   # одни цифры принимаются без ошибки
        else:
            verdict = "PASS"
        return verdict, (f"спецсимволы -> {special_errs}; "
                         f"только цифры ('{digits}') -> {digit_errs}")
    check(228, c228)

    if _TMPDIR is not None:
        try:
            for p in _TMPDIR.glob("*"):
                p.unlink(missing_ok=True)
            _TMPDIR.rmdir()
        except Exception:
            pass
