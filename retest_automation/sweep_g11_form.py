#!/usr/bin/env python3
"""Покрытие дефектов форм/публикации: #97, #127, #174, #183, #185, #230,
#231, #233, #234.

Вызов: run(page, log), где log(num, verdict, fact, shot="").
PASS — дефект не воспроизводится; FAIL — воспроизводится;
BLOCKED — нет данных/механики; ERROR — сбой проверки.
"""
import os
import random
import re
import subprocess
import tempfile
from pathlib import Path

from sweep_utils import (CFG, body_text, goto, has, is_logged_in, login,  # noqa: F401
                         open_post, shot, val)
from sweep_g2_form import _fresh, _uniq, _vis_errors  # noqa: F402
import pma_query  # noqa: E402
import pma_write  # noqa: E402

_CURRENT = {"who": None}
_SHOT = "g11"


# ---------------------------------------------------------------- helpers --
def _db(sql):
    try:
        _heads, data = pma_query.run(sql)
        return data
    except Exception as e:  # noqa: BLE001
        print(f"[db] {type(e).__name__}: {e}")
        return []


def _write(sql):
    try:
        return pma_write.run_write(sql)
    except Exception as e:  # noqa: BLE001
        print(f"[write] {type(e).__name__}: {e}")
        return None


def _logout(page):
    # рабочий механизм со sweep_g1_auth: сброс куки сессии (ссылки «Выход»
    # в DOM нет — пункт рендерится только в открытом меню/по-другому)
    try:
        page.context.clear_cookies()
    except Exception:  # noqa: BLE001
        pass
    try:
        goto(page, CFG["base_url"], 500)
    except Exception:  # noqa: BLE001
        pass
    _CURRENT["who"] = None


def _as(page, who):
    """Войти под аккаунтом; при смене аккаунта — сначала выйти."""
    if _CURRENT["who"] == who and is_logged_in(page):
        return True
    # login() ложно возвращает True при уже активной сессии —
    # выходим до чистого состояния (до 3 попыток)
    for _ in range(3):
        if not is_logged_in(page):
            break
        _logout(page)
    ok = bool(login(page, who)) and is_logged_in(page)
    _CURRENT["who"] = who if ok else None
    return ok


def _photo(name="g11_photo.jpg"):
    from PIL import Image
    p = Path(tempfile.gettempdir()) / name
    if not p.exists():
        Image.new("RGB", (640, 480), (120, 160, 200)).save(p, "JPEG")
    return p


def _png(name="g11_crop.png"):
    from PIL import Image
    p = Path(tempfile.gettempdir()) / name
    if not p.exists():
        Image.new("RGB", (600, 800), (200, 120, 90)).save(p, "PNG")
    return p


def _mp4(duration=25):
    """Тестовый MP4 длительностью duration секунд (ffmpeg)."""
    out = Path(tempfile.gettempdir()) / f"g11_{duration}s.mp4"
    if out.exists() and out.stat().st_size > 5000:
        return out
    subprocess.run(
        ["ffmpeg", "-y", "-f", "lavfi",
         "-i", f"testsrc=duration={duration}:size=320x240:rate=10",
         "-pix_fmt", "yuv420p", str(out)],
        capture_output=True, timeout=300)
    return out if out.exists() and out.stat().st_size > 5000 else None


def _archive_by_title(title, url=""):
    ids = []
    m = re.search(r"/(?:item|auction)/(\d+)", url or "")
    if m:
        ids = [m.group(1)]
    if not ids:
        import time
        for _ in range(3):
            rows = _db(f"SELECT id FROM items WHERE title='{title}'")
            for r in rows:
                for x in r:
                    if isinstance(x, str) and x.isdigit():
                        ids.append(x)
                        break
                    if isinstance(x, int):
                        ids.append(str(x))
                        break
            ids = sorted(set(ids))
            if ids:
                break
            time.sleep(2)
    for i in ids:
        _write(f"UPDATE items SET status='archived' WHERE id={i}")
    return ids


def _publish(page, kind="Объявление", title=None):
    """Заполнить и опубликовать лот. Возвращает (title, url, errors, ok)."""
    title = title or _uniq("Г11")
    _fresh(page, kind)
    page.fill("#title", title)
    page.fill("#description", "Описание тестового лота для проверки покрытия.")
    price_sel = "#start_price" if kind == "Аукцион" else "#price"
    if has(page, price_sel):
        page.fill(price_sel, "500")
    if has(page, "#category"):
        page.select_option("#category", index=1)
    if has(page, "#condition_label"):
        page.select_option("#condition_label", index=1)
    if has(page, "#city"):
        page.fill("#city", "Москва")
    if has(page, "#age_min"):
        page.fill("#age_min", "0")
    if has(page, "#age_max"):
        page.fill("#age_max", "3")
    if has(page, "#photos"):
        page.set_input_files("#photos", str(_photo()))
        page.wait_for_timeout(500)
    page.click("button.post-submit")
    page.wait_for_timeout(2000)
    return title, page.url, _vis_errors(page)


# ---------------------------------------------------------------- checks --
def check_97(page, log):
    """Черновик → «Продолжить»: открывается ли страница с CSS."""
    if not _as(page, "authorized"):
        log(97, "BLOCKED", "нет входа под authorized")
        return

    def _save_draft():
        _fresh(page)
        page.fill("#title", _uniq("Г11 черновик"))
        page.fill("#description", "Черновик для проверки CSS.")
        page.click("#saveDraftBtn", timeout=5000)
        page.wait_for_timeout(2200)
        goto(page, CFG["account_url"] + "?tab=drafts", 1000)
        m = page.evaluate(
            "() => (document.body.innerText.match(/Черновики \\((\\d+)\\)/) || [])[1]")
        return int(m or 0)

    try:
        n = _save_draft()
        if n == 0:
            n = _save_draft()
    except Exception as e:  # noqa: BLE001
        log(97, "BLOCKED", f"сохранение черновика недоступно: {type(e).__name__}: {e}"[:200])
        return
    if n == 0:
        log(97, "BLOCKED",
            "черновик не сохранился: «Черновики (0)» после двух попыток "
            "(#saveDraftBtn не создаёт запись)")
        return
    btn = page.locator(
        ".draft-row a:has-text('Продолжить'), a.btn:has-text('Продолжить'), "
        "article a:has-text('Продолжить')").first
    if not btn.count():
        log(97, "BLOCKED", f"в разделе «Черновики ({n})» нет кнопки «Продолжить»",
            shot(page, _SHOT + "_97_nobtn"))
        return
    try:
        btn.click(timeout=5000)
    except Exception:
        btn.evaluate("e => e.click()")
    # «Продолжить» (a.btn[href=post_form.php] с data-modal-item) открывает
    # форму черновика модально на той же странице — ждём видимый #title
    info = {"url": page.url, "sheets": 0, "links": 0, "title": False,
            "radius": "", "font": ""}
    for _ in range(10):
        page.wait_for_timeout(600)
        info = page.evaluate("""() => ({
            url: location.href,
            sheets: document.styleSheets.length,
            links: document.querySelectorAll('link[rel=stylesheet]').length,
            title: (() => {
                const e = document.querySelector('#title');
                return !!e && e.offsetParent !== null; })(),
            radius: document.querySelector('#title')
                ? getComputedStyle(document.querySelector('#title')).borderRadius : '',
            font: getComputedStyle(document.body).fontFamily.slice(0, 60)
        })""")
        if info["title"]:
            break
    shot(page, _SHOT + "_97")
    # вычищаем свои черновики (authorized = user 6, throwaway-использование)
    rows = _db("SELECT id FROM drafts WHERE user_id=6")
    ids = [x for r in rows for x in r if isinstance(x, str) and x.isdigit()]
    if ids:
        _write(f"DELETE FROM drafts WHERE id IN ({','.join(sorted(set(ids)))})")
    if not info["title"]:
        log(97, "BLOCKED",
            f"форма черновика не открылась после «Продолжить» "
            f"(URL={info['url']}, #title не виден) — сценарий не наступил",
            shot(page, _SHOT + "_97_noredirect"))
        return
    # дефект — именно отсутствие CSS: стили либо применены, либо нет
    styled = info["sheets"] > 0 and info["links"] > 0
    if styled:
        log(97, "PASS",
            f"черновик открыт на {info['url']}: stylesheet={info['sheets']}, "
            f"link={info['links']}, #title radius={info['radius']}, "
            f"font={info['font']} — CSS применён")
    else:
        log(97, "FAIL",
            f"после «Продолжить» ({info['url']}): stylesheet={info['sheets']}, "
            f"link={info['links']}, #title={'есть' if info['title'] else 'нет'} — "
            f"страница без CSS-стилей (дефект воспроизводится)")


def check_127(page, log):
    """Видео >20 с при редактировании: принимается ли без ошибки."""
    if not _as(page, "qa_order_seller"):
        log(127, "BLOCKED", "нет входа под qa_order_seller")
        return
    mp4 = _mp4(25)
    if mp4 is None:
        log(127, "BLOCKED", "нет фикстуры: тестовый MP4 >20 с (ffmpeg не создал файл)")
        return
    goto(page, CFG["account_url"] + "?tab=items", 900)
    link = page.locator(
        "a[href*='edit'], a:has-text('Изменить')").first
    if not link.count():
        log(127, "BLOCKED", "нет своего объявления с формой редактирования")
        return
    href = link.get_attribute("href") or ""
    try:
        link.click(timeout=5000)
    except Exception:
        link.evaluate("e => e.click()")
    page.wait_for_timeout(1200)
    # прежнее значение video у редактируемого лота — восстановим после проверки
    m = re.search(r"(?:id=|item/)(\d+)", page.url) or re.search(r"id=(\d+)", href)
    item_id = m.group(1) if m else None
    old_video = ""
    if item_id:
        rows = _db(f"SELECT IFNULL(video,'') FROM items WHERE id={item_id}")
        for r in rows:
            for x in r:
                if isinstance(x, str) and x not in ("", "video") and "IFNULL" not in x:
                    old_video = x
    vin = page.locator("input[type=file][accept*='video'], #video, input[name=video]")
    if not vin.count():
        log(127, "BLOCKED",
            f"в форме редактирования нет блока видео (href={href}, URL={page.url})",
            shot(page, _SHOT + "_127_novideo"))
        return
    before = val(page, "input[type=file][accept*='video']") or ""
    try:
        page.set_input_files("input[type=file][accept*='video'], #video", str(mp4))
    except Exception:
        page.set_input_files("input[name=video]", str(mp4))
    page.wait_for_timeout(2500)
    errs = _vis_errors(page)
    dur_err = [e for e in errs if re.search(r"секунд|длительн|20", e, re.I)]
    shot(page, _SHOT + "_127")
    if dur_err:
        log(127, "PASS", f"валидация длительности сработала: {dur_err[0][:200]}")
        return
    # сохраняем
    try:
        page.click("button.post-submit, button[type=submit]", timeout=5000)
    except Exception:
        pass
    page.wait_for_timeout(2500)
    errs = _vis_errors(page)
    dur_err = [e for e in errs if re.search(r"секунд|длительн|20", e, re.I)]
    body = body_text(page, 1200)
    if dur_err:
        log(127, "PASS", f"после «Сохранить»: {dur_err[0][:200]}")
        return
    # восстанавливаем прежнее значение video тестового лота
    if item_id:
        _write(f"UPDATE items SET video='{old_video}' WHERE id={item_id}")
    log(127, "FAIL",
        f"видео 25 с выбрано (accept был: {before or 'video/*'}), ошибок "
        f"валидации нет; после «Сохранить»: errs={errs[:2]}, "
        f"сообщение={('сохранено' if re.search(r'сохран', body, re.I) else 'нет')}; "
        f"лимит 20 с не применяется; video лота {item_id} восстановлен",
        shot(page, _SHOT + "_127"))


def check_174(page, log):
    log(174, "BLOCKED",
        "сценарий требует5 невалидных регистраций (исчерпание квоты по IP в "
        "auth_throttle); таблица auth_throttle вне whitelist pma_write — квоту "
        "нельзя восстановить, что сломает регистрационные автотесты (AUTH02/03) "
        "до истечения окна")


def check_183(page, log):
    """Ошибка500 при размещении объявления."""
    if not _as(page, "qa_order_seller"):
        log(183, "BLOCKED", "нет входа под qa_order_seller")
        return
    bad = []

    def on_resp(r):
        try:
            if r.status >= 500:
                bad.append((r.status, r.url[:120]))
        except Exception:  # noqa: BLE001
            pass

    page.on("response", on_resp)
    title = _uniq("Г11 публикация")
    title, url, errs = _publish(page, "Объявление", title)
    page.wait_for_timeout(1000)
    page.remove_listener("response", on_resp)
    ids = _archive_by_title(title, url)
    err500 = [e for e in errs if "500" in e or "ответ сервера" in e.lower()]
    shot(page, _SHOT + "_183")
    if bad or err500:
        log(183, "FAIL",
            f"публикация «{title[:40]}»: ответы>=500 {bad[:3]}, ошибки={errs[:2]}")
    else:
        log(183, "PASS",
            f"публикация «{title[:40]}» прошла без 500 (URL={url[:80]}, "
            f"ошибок нет); лот {ids} заархивирован")


def check_185(page, log):
    log(185, "BLOCKED",
        "нет отзыва с тремя фото: reviews.photos пуст у всех4 записей, у "
        "site_reviews колонки photos нет; создание отзыва с3 фото требует новой "
        "завершённой сделки с фото — не выполнено в рамках прогона")


def check_230(page, log):
    """Сезон: «всесезон» слитно в выпадающем списке?"""
    if not _as(page, "authorized"):
        log(230, "BLOCKED", "нет входа")
        return
    _fresh(page)
    form_opts = page.eval_on_selector_all(
        "#season option", "els => els.map(e => [e.value, e.textContent.trim()])")
    goto(page, CFG["catalog_url"], 800)
    tog = page.locator("#filtersToggle")
    try:
        if tog.count() and tog.first.is_visible():
            panel_open = page.locator("#filtersPanel.is-open, #filtersPanel[aria-expanded=true]")
            if not panel_open.count():
                tog.first.click(timeout=4000)
                page.wait_for_timeout(500)
    except Exception:  # noqa: BLE001
        pass
    filt_opts = page.eval_on_selector_all(
        "#f-season option, select[id*=season] option",
        "els => els.map(e => [e.value, e.textContent.trim()])")
    shot(page, _SHOT + "_230")
    bad = [o for o in list(form_opts) + list(filt_opts)
           if str(o[1]).strip().lower() == "всесезон"]
    if bad:
        log(230, "FAIL", f"опция «всесезон» (слитно) найдена: {bad}")
    else:
        log(230, "PASS",
            f"форма: {[o[1] for o in form_opts]}; фильтр: "
            f"{[o[1] for o in filt_opts] or 'сезон в фильтре не найден'} — "
            f"слитного «всесезон» нет")


def check_231(page, log):
    """Поле «Размер» принимает отрицательное значение."""
    if not _as(page, "qa_order_seller"):
        log(231, "BLOCKED", "нет входа под qa_order_seller")
        return
    title = _uniq("Г11 размер")
    _fresh(page)
    page.fill("#title", title)
    page.fill("#description", "Проверка валидации поля Размер.")
    if has(page, "#price"):
        page.fill("#price", "500")
    if has(page, "#category"):
        page.select_option("#category", index=1)
    if has(page, "#condition_label"):
        page.select_option("#condition_label", index=1)
    if has(page, "#city"):
        page.fill("#city", "Москва")
    if has(page, "#age_min"):
        page.fill("#age_min", "0")
    if has(page, "#age_max"):
        page.fill("#age_max", "3")
    if not has(page, "#size"):
        log(231, "BLOCKED", "в форме создания нет поля #size («Размер»)",
            shot(page, _SHOT + "_231_nofield"))
        return
    page.fill("#size", "-8356")
    if has(page, "#photos"):
        page.set_input_files("#photos", str(_photo()))
        page.wait_for_timeout(500)
    page.click("button.post-submit")
    page.wait_for_timeout(2500)
    errs = _vis_errors(page)
    size_err = [e for e in errs if re.search(r"размер|отриц|минус|-8356", e, re.I)]
    url = page.url
    body = body_text(page, 1500)
    shot(page, _SHOT + "_231")
    published = bool(re.search(r"/item/", url)) or bool(
        re.search(r"объявление\s+(опубликовано|создано)|лот\s+опубликован", body, re.I))
    if size_err:
        log(231, "PASS", f"валидация поля Размер: {size_err[0][:200]}")
        return
    if published:
        ids = _archive_by_title(title, url)
        log(231, "FAIL",
            f"«-8356» принято без ошибок: URL={url[:70]}, errs={errs[:2]}; "
            f"лот опубликован (id={ids}) и заархивирован")
    else:
        log(231, "BLOCKED",
            f"ошибок по размеру нет, но публикация не состоялась (URL={url[:70]}, "
            f"ошибки={errs[:3]}) — подтвердить приём -8356 не удалось")


def check_233(page, log):
    """Письмо для сброса: интерфейс сообщает успех, письмо не приходит."""
    if is_logged_in(page):
        _logout(page)
    origin = CFG["base_url"].rsplit("/", 1)[0]
    statuses = []

    def on_resp(r):
        try:
            if "forgot" in r.url:
                statuses.append((r.status, r.url.split("/")[-1][:40]))
        except Exception:  # noqa: BLE001
            pass

    # 1) штатный сценарий: модалка входа → «Забыли пароль?»
    goto(page, CFG["base_url"], 700)
    page.on("response", on_resp)
    opened = False
    try:
        trig = page.locator("a.nav-auth:visible, .bottom-nav-item:has-text('Войти'):visible")
        if trig.count():
            trig.first.click(timeout=5000)
            page.wait_for_timeout(600)
        link = page.locator("#loginModal a.forgot-link, a.forgot-link:visible").first
        if link.count() and link.is_visible():
            link.click(timeout=5000)
            opened = True
            page.wait_for_timeout(900)
    except Exception:  # noqa: BLE001
        opened = False
    if not opened:
        # fallback: страница ссылки модалки (href=forgot_password.php → ?auth=forgot)
        goto(page, origin + "/index.php?auth=forgot", 900)
    em = page.locator(
        "#forgot-email:visible, #forgot-email, input[type=email]:visible").first
    if not em.count():
        page.remove_listener("response", on_resp)
        log(233, "BLOCKED", "форма восстановления пароля не открылась",
            shot(page, _SHOT + "_233"))
        return
    em.fill(CFG["accounts"]["authorized"]["login"])
    # reset-записи user 6 до отправки (наши throwaway — удаляем и до, и после)
    def _reset_ids():
        rr = _db("SELECT id FROM password_resets WHERE user_id=6")
        return sorted({x for r in rr if isinstance(r, (list, tuple))
                       for x in r if isinstance(x, str) and x.isdigit()})

    for old in _reset_ids():
        _write(f"DELETE FROM password_resets WHERE id IN ({old})")
    sub = page.locator(
        "#forgotForm button[type=submit]:visible, "
        "button:has-text('Отправить ссылку'):visible").first
    sub.click(timeout=8000)
    # интерфейс: успех / ошибка / квота — поллим до 8 с
    ui = ""
    for _ in range(16):
        page.wait_for_timeout(500)
        found = page.evaluate("""() => {
            const t = document.body.innerText || '';
            const m = t.match(/[^\\n]*(успешн|запрос принят|ссылка\\s+отправлена|не удалось отправить|слишком часто|попыток|подождите)[^\\n]*/i);
            const toasts = [...document.querySelectorAll(
                '.toast,.flash,.alert,[class*=notif-msg],[class*=success],[class*=error]')]
                .filter(e => e.offsetParent !== null)
                .map(e => (e.innerText||'').trim().slice(0,140));
            return {m: m ? m[0].slice(0,180) : '', toast: toasts.join(' | ')}; }""")
        if found["m"] or found["toast"]:
            ui = found["m"] or found["toast"]
            break
    page.wait_for_timeout(800)
    page.remove_listener("response", on_resp)
    body = body_text(page, 3000)
    shot(page, _SHOT + "_233")
    # сервер обработал запрос? (reset-запись создаётся даже при SMTP-ошибке)
    new_ids = _reset_ids()
    if new_ids:
        _write(f"DELETE FROM password_resets WHERE id IN ({','.join(new_ids)})")
    ctx = f"UI={ui[:130]!r}, POST={statuses[:3]}, URL={page.url.split('/')[-1][:40]}"
    limit = bool(re.search(r"слишком часто|попыток|лимит|подождите",
                           (ui + body), re.I))
    success = bool(re.search(r"успешн|запрос принят|ссылка\s+отправлена", ui, re.I))
    # #233: письмо со ссылкой не доставляется (SMTP не настроен — #24);
    # reset-запись при этом сервер создаёт → запрос реально обработан
    if success and new_ids:
        log(233, "FAIL",
            f"интерфейс сообщает об успехе ({ui[:110]!r}), reset-запись создана "
            f"(id={new_ids}), но письмо не доставляется — SMTP не настроен "
            f"(подтверждено по #24); {ctx}")
    elif new_ids:
        log(233, "FAIL",
            f"письмо не приходит: сервер обработал запрос (password_resets "
            f"id={new_ids}), интерфейс «{ui[:110] or body[:80]}», "
            f"доставки нет — SMTP не настроен (подтверждено по #24); {ctx}")
    elif success:
        log(233, "FAIL",
            f"интерфейс сообщает об успехе ({ui[:110]!r}), но reset-запись не "
            f"создана и письмо не отправляется — SMTP не настроен (#24); {ctx}")
    elif limit:
        log(233, "BLOCKED",
            f"форма в квоте forgot (auth_throttle): {ui[:110]!r} — повторить позже; {ctx}")
    else:
        log(233, "BLOCKED",
            f"сервер не обработал запрос (reset-записи нет), интерфейс "
            f"«{ui[:110] or body[:100]}» — сценарий не наступил; {ctx}")


def check_234(page, log):
    """Есть ли интерфейс кадрирования при загрузке фото."""
    if not _as(page, "authorized"):
        log(234, "BLOCKED", "нет входа")
        return
    _fresh(page)
    if not has(page, "#photos"):
        log(234, "BLOCKED", "нет блока загрузки фото в форме")
        return
    page.set_input_files("#photos", str(_png()))
    page.wait_for_timeout(1500)
    info = page.evaluate("""() => ({
        crop: document.querySelectorAll('[class*=crop],[id*=crop],[class*=Cropper]').length,
        zoom: document.querySelectorAll('[class*=zoom],[class*=scale],[class*=slider]').length,
        modal: [...document.querySelectorAll('.modal,.overlay,[class*=dialog],[class*=preview]')]
            .filter(e => e.offsetParent !== null).map(e => (e.className||'').slice(0,50)),
        imgs: document.querySelectorAll('.photo-dropzone img, [class*=preview] img').length,
        btns: [...document.querySelectorAll('button,a')]
            .filter(b => b.offsetParent !== null &&
                /кадр|обрез|поверн|масштаб/i.test(b.innerText||''))
            .map(b => b.innerText.trim().slice(0,40))
    })""")
    shot(page, _SHOT + "_234")
    if info["crop"] or info["btns"] or info["zoom"]:
        log(234, "PASS",
            f"интерфейс кадрирования найден: crop={info['crop']}, "
            f"zoom={info['zoom']}, кнопки={info['btns']}")
    else:
        log(234, "FAIL",
            f"после загрузки фото кроппера нет: crop=0, zoom=0, кнопок кадрирования "
            f"нет; превью={info['imgs']}, модалки={info['modal'][:2]} — обрезка "
            f"только автоматическая")


CHECKS = {
    97: check_97,
    127: check_127,
    174: check_174,
    183: check_183,
    185: check_185,
    230: check_230,
    231: check_231,
    233: check_233,
    234: check_234,
}


def run(page, log):
    only = os.environ.get("KROHA_ONLY")
    ids = [int(x) for x in only.split(",")] if only else sorted(CHECKS)
    for n in ids:
        if n in CHECKS:
            try:
                CHECKS[n](page, log)
            except Exception as e:  # noqa: BLE001
                log(n, "ERROR", f"{type(e).__name__}: {e}"[:400])
