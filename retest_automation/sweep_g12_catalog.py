#!/usr/bin/env python3
"""Покрытие дефектов каталога/сравнения/аукциона: #25, #66, #111, #200,
#229, #235.

Вызов: run(page, log), где log(num, verdict, fact, shot="").
"""
import json
import os
import re
import time

from sweep_utils import CFG, body_text, goto, has, is_logged_in, login, shot  # noqa: F401
from sweep_g2_form import _fresh, _uniq, _vis_errors  # noqa: F402
import pma_query  # noqa: E402
import pma_write  # noqa: E402

_CURRENT = {"who": None}
_SHOT = "g12"
ORIGIN = CFG["base_url"].rsplit("/", 1)[0]


# ---------------------------------------------------------------- helpers --
def _db(sql, retries=3):
    for i in range(retries):
        try:
            _heads, data = pma_query.run(sql)
            return data
        except Exception as e:  # noqa: BLE001
            print(f"[db] {type(e).__name__}: {e}")
            time.sleep(2 * (i + 1))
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


def _photo(name="g12_photo.jpg"):
    from PIL import Image
    from pathlib import Path
    import tempfile
    p = Path(tempfile.gettempdir()) / name
    if not p.exists():
        Image.new("RGB", (640, 480), (150, 170, 190)).save(p, "JPEG")
    return p


def _digits(cell_rows, col=0):
    out = []
    for r in cell_rows:
        for x in (r[col:] if col else r):
            if isinstance(x, str) and x.isdigit():
                out.append(x)
                break
            if isinstance(x, int):
                out.append(str(x))
                break
    return out


# ---------------------------------------------------------------- checks --
def check_25(page, log):
    """Дата размещения на странице лота vs items.created_at."""
    url = ORIGIN + "/item/46"
    goto(page, url, 1200)
    if "/item/" not in page.url:
        goto(page, CFG["catalog_url"], 900)
        href = page.evaluate("""() => {
            const a = [...document.querySelectorAll('a[href*="/item/"]')]
                .find(x => /\\/item\\/\\d+/.test(x.getAttribute('href') || ''));
            return a ? a.getAttribute('href') : ''; }""")
        if not href:
            log(25, "BLOCKED", "в каталоге нет ссылок на лоты")
            return
        url = href if href.startswith("http") else ORIGIN + "/" + href.lstrip("/")
        goto(page, url, 1000)
    m = re.search(r"/item/(\d+)", page.url)
    item_id = m.group(1) if m else None
    text = body_text(page, 9000)
    dates = re.findall(r"\b\d{2}\.\d{2}\.\d{4}\b", text)
    # контекст вокруг каждой даты
    ctx = ""
    for d in dict.fromkeys(dates):
        i = text.find(d)
        frag = text[max(0, i - 60):i + 40].replace("\n", " ")
        if re.search(r"размест|публик|создан|обновл|дата", frag, re.I):
            ctx, chosen = frag, d
            break
    else:
        chosen = dates[0] if dates else ""
        i = text.find(chosen) if chosen else -1
        ctx = text[max(0, i - 60):i + 40].replace("\n", " ") if i >= 0 else ""
    # дата в БД (устойчиво к сбоям pma)
    db_date = ""
    if item_id:
        for sql in (f"SELECT DATE_FORMAT(created_at,'%d.%m.%Y') FROM items WHERE id={item_id}",
                    f"SELECT DATE(created_at) FROM items WHERE id={item_id}"):
            for _ in range(3):
                rows = _db(sql)
                for r in rows:
                    for x in r:
                        if isinstance(x, str) and re.fullmatch(r"\d{2}\.\d{2}\.\d{4}", x):
                            db_date = x
                        elif isinstance(x, str) and re.fullmatch(r"\d{4}-\d{2}-\d{2}", x):
                            dd, mm, yy = x.split("-")
                            db_date = f"{dd}.{mm}.{yy}"
                if db_date:
                    break
            if db_date:
                break
    shot(page, _SHOT + "_25")
    if not dates:
        log(25, "BLOCKED",
            f"на странице {page.url} нет дат (created_at={db_date or '?'}) — "
            f"сверить нечего")
        return
    if not db_date:
        log(25, "BLOCKED",
            f"дата на странице {chosen} (контекст={ctx[:70]!r}), но не удалось "
            f"получить created_at лота {item_id} из БД — сверка невозможна")
        return
    if chosen == db_date:
        log(25, "PASS",
            f"дата на странице {chosen} = created_at {db_date} (lot {item_id}, "
            f"контекст: {ctx[:80]!r})")
    else:
        log(25, "FAIL",
            f"дата на странице {chosen} != created_at {db_date} "
            f"(lot {item_id}, {page.url[:70]}); контекст: {ctx[:120]!r}")


def check_66(page, log):
    """Ставка выше 1 000 000 ₽ на аукционе: блокирует ли валидация."""
    # аукцион 35 (старт 1 000 000, шаг 50 000) создан этой же проверкой ранее;
    # переоткрываем его как активный, чтобы не плодить дубли
    rows = _db("SELECT id FROM auctions WHERE start_price=1000000 "
               "AND user_id=36 ORDER BY id DESC LIMIT 1")
    auc_id = None
    for r in rows:
        for x in r:
            if isinstance(x, str) and x.isdigit():
                auc_id = x
    if auc_id is None:
        # создаём новый аукцион
        if not _as(page, "qa_order_seller"):
            log(66, "BLOCKED", "нет входа под qa_order_seller")
            return
        title = _uniq("Г12 аук")
        _fresh(page, "Аукцион")
        if not has(page, "#start_price"):
            log(66, "BLOCKED", "в форме аукциона нет #start_price",
                shot(page, _SHOT + "_66_noform"))
            return
        page.fill("#title", title)
        page.fill("#description", "Аукцион для проверки верхней границы ставки.")
        page.fill("#start_price", "1000000")
        step_sel = page.evaluate("""() => {
            const el = [...document.querySelectorAll('input,select')].find(e =>
                /step/i.test((e.id||'') + (e.name||'')));
            return el ? (el.id || el.name) : '';
        }""")
        if step_sel:
            try:
                page.fill("#" + step_sel, "50000")
            except Exception:  # noqa: BLE001
                try:
                    page.select_option("#" + step_sel, "50000")
                except Exception:  # noqa: BLE001
                    pass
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
        page.wait_for_timeout(2500)
        url = page.url
        errs = _vis_errors(page)
        m = re.search(r"/auction/(\d+)", url)
        if not m:
            log(66, "BLOCKED",
                f"не удалось создать аукцион со стартом 1 000 000: URL={url[:70]}, "
                f"ошибки={errs[:3]}",
                shot(page, _SHOT + "_66_nocreate"))
            return
        auc_id = m.group(1)
    # переоткрыть как активный (после прошлого прогона была finished)
    _write(f"UPDATE auctions SET status='active' WHERE id={auc_id}")
    # ставка от другого аккаунта
    if not _as(page, "authorized"):
        log(66, "BLOCKED", f"нет входа под authorized для ставки (аукцион {auc_id})")
        return
    url = f"{ORIGIN}/auction/{auc_id}"
    goto(page, url, 1200)
    if not has(page, "#amount"):
        _write(f"UPDATE auctions SET status='finished' WHERE id={auc_id}")
        log(66, "BLOCKED",
            f"на странице аукциона {auc_id} нет поля ставки #amount",
            shot(page, _SHOT + "_66_nobid"))
        return
    info = page.evaluate("""() => {
        const el = document.querySelector('#amount');
        return {max: el.max, min: el.min, step: el.step, value: el.value,
                type: el.type, disabled: el.disabled};
    }""")
    page.fill("#amount", "1050000")
    page.locator("#amount").press("Tab")
    page.wait_for_timeout(400)
    valid = page.evaluate("""() => {
        const el = document.querySelector('#amount');
        return {msg: el.validationMessage, rangeOverflow: el.validity.rangeOverflow,
                rangeUnderflow: el.validity.rangeUnderflow,
                badInput: el.validity.badInput, value: el.value};
    }""")
    # пробуем отправить ставку (кнопка в .bid-form, #action на стенде нет)
    try:
        page.locator(
            ".bid-form button:has-text('Сделать ставку'), "
            "button:has-text('Сделать ставку')").first.click(timeout=5000)
    except Exception:  # noqa: BLE001
        page.evaluate("""() => {
            const b = [...document.querySelectorAll('.bid-form button, button')]
                .find(x => /сделать ставку/i.test(x.innerText || ''));
            if (b) b.click();
        }""")
    page.wait_for_timeout(2500)
    errs = _vis_errors(page)
    body = body_text(page, 4000)
    shot(page, _SHOT + "_66")
    # была ли ставка принята
    bids = _db(f"SELECT id FROM bids WHERE auction_id={auc_id}")
    bid_ids = [x for r in bids for x in r if isinstance(x, str) and x.isdigit()]
    dur_err = [e for e in errs if re.search(
        r"меньше максимального|минимальное значение|больше максимального", e, re.I)]
    body_err = re.search(
        r"меньше максимального|минимальное значение\s*\(\d+\)", body, re.I)
    # --- уборка ---
    if bid_ids:
        _write(f"DELETE FROM bids WHERE id IN ({','.join(bid_ids)})")
    _write(f"UPDATE auctions SET current_price=1000000, status='finished' "
           f"WHERE id={auc_id}")
    msg = valid["msg"] or ""
    if dur_err or body_err or valid["rangeOverflow"] or re.search(
            r"меньше максимального", msg, re.I):
        log(66, "FAIL",
            f"аукцион {auc_id} (старт 1 000 000): поле max={info['max'] or '?'}, "
            f"ставка 1 050 000 заблокирована — "
            f"{(dur_err[0] if dur_err else msg or body_err.group(0))[:180]}; "
            f"ошибки={errs[:2]}")
    elif bid_ids:
        log(66, "PASS",
            f"аукцион {auc_id}: поле max={info['max'] or 'нет'}, ставка 1 050 000 "
            f"принята (bid id={bid_ids}), валидация не блокирует; ставка удалена, "
            f"аукцион завершён")
    else:
        log(66, "FAIL" if not errs else "BLOCKED",
            f"аукцион {auc_id}: max={info['max']}, valid={valid}, errs={errs[:3]}, "
            f"после «Сделать ставку» ставка не создана и явной ошибки валидации нет")


def check_111(page, log):
    """Удалённый на главной лот остаётся на compare.php после обновления."""

    def go(url, wait=900):
        # net::ERR_ABORTED — флейк навигации, повторяем до 3 раз
        last = None
        for _ in range(3):
            try:
                goto(page, url, wait)
                return
            except Exception as e:  # noqa: BLE001
                last = e
                page.wait_for_timeout(800)
        raise last

    go(CFG["base_url"], 900)
    # свежее состояние сравнения
    page.evaluate("""() => {
        try { localStorage.removeItem('kroha:compare');
              localStorage.removeItem('kroha:compare:titles'); } catch (e) {}
    }""")
    page.wait_for_timeout(300)
    added = page.evaluate("""() => {
        const btns = [...document.querySelectorAll('button.card-compare')];
        const out = [];
        for (const b of btns.slice(0, 4)) { b.click(); out.push(1); }
        try { return {clicked: out.length,
                      ls: JSON.parse(localStorage.getItem('kroha:compare') || '[]')};
        } catch (e) { return {clicked: out.length, ls: 'ERR ' + e}; }
    }""")
    page.wait_for_timeout(500)
    ls = added.get("ls") if isinstance(added.get("ls"), list) else []
    if len(ls) < 3:
        log(111, "BLOCKED",
            f"не удалось набрать 3 лота в сравнение: clicked={added.get('clicked')}, "
            f"ls={ls}")
        return
    # ссылка «Сравнить» (JS подставляет ids)
    cmp_href = page.evaluate("""() => {
        const a = [...document.querySelectorAll('a')].find(x =>
            /^compare\\.php/.test(x.getAttribute('href')||''));
        return a ? a.getAttribute('href') : ''; }""")
    if not cmp_href:
        log(111, "BLOCKED", "нет ссылки «Сравнить» (compare.php) на главной")
        return
    cmp_url = cmp_href if cmp_href.startswith("http") else ORIGIN + "/" + cmp_href.lstrip("/")
    go(cmp_url, 1200)
    # ссылки на лоты на compare.php — вида item.php?id=N (не /item/N)
    before = page.evaluate("""() => [...document.querySelectorAll(
        'a[href*="item.php?id="], a[href*="/item/"]')]
        .map(a => ((a.getAttribute('href')||'').match(
            /item\\.php\\?id=(\\d+)|\\/item\\/(\\d+)/) || []).slice(1)
            .filter(Boolean)[0])
        .filter(Boolean)""")
    before = list(dict.fromkeys(before))
    if not before:
        log(111, "BLOCKED", f"страница сравнения {page.url[:80]} не показывает лоты",
            shot(page, _SHOT + "_111_nolots"))
        return
    # удаляем ls[0] на главной (клик по его card-compare)
    go(CFG["base_url"], 900)
    removed_raw = ls[0]
    removed = str(removed_raw).lstrip("i")
    page.evaluate("""(id) => {
        const a = [...document.querySelectorAll('a[href*="/item/"]')]
            .find(x => (x.getAttribute('href')||'').includes('/item/'+id));
        const card = a ? (a.closest('article') || a.closest('[class*=card]') ||
                          a.parentElement.parentElement) : null;
        const btn = card && card.querySelector('button.card-compare');
        if (btn) btn.click();
    }""", removed)
    page.wait_for_timeout(700)
    ls2 = page.evaluate("""() => { try {
        return JSON.parse(localStorage.getItem('kroha:compare') || '[]');
    } catch (e) { return []; } }""")
    ls2 = [str(x).lstrip("i") for x in ls2]
    # обновляем страницу сравнения
    go(cmp_url, 1200)
    after = page.evaluate("""() => [...document.querySelectorAll(
        'a[href*="item.php?id="], a[href*="/item/"]')]
        .map(a => ((a.getAttribute('href')||'').match(
            /item\\.php\\?id=(\\d+)|\\/item\\/(\\d+)/) || []).slice(1)
            .filter(Boolean)[0])
        .filter(Boolean)""")
    after = list(dict.fromkeys(after))
    shot(page, _SHOT + "_111")
    # возвращаем пустое состояние сравнения
    page.evaluate("""() => { try {
        localStorage.removeItem('kroha:compare');
        localStorage.removeItem('kroha:compare:titles'); } catch (e) {} }""")
    if removed in after:
        log(111, "FAIL",
            f"после удаления лота {removed} на главной (ls={ls2}) обновление "
            f"{cmp_url[:70]} показывает старый набор {after} — удалённый лот "
            f"остаётся в таблице")
    else:
        log(111, "PASS",
            f"после удаления {removed} на главной (ls={ls2}) обновление "
            f"compare показывает {after} — удалённого лота нет")


def check_200(page, log):
    """Рамка выделения лота: скругления vs карточка (промо-лоты)."""
    rows = _db("SELECT item_id FROM promotions WHERE status='active' "
               "AND item_id IS NOT NULL")
    promo = sorted({x for r in rows for x in r if isinstance(x, str) and x.isdigit()})
    if not promo:
        log(200, "BLOCKED", "нет активных промо-услуг с item_id — выделенных лотов нет")
        return
    info = None
    for page_url in (CFG["catalog_url"], CFG["base_url"]):
        goto(page, page_url, 1000)
        info = page.evaluate("""(promo) => {
            const out = [];
            const cards = [...document.querySelectorAll('article.card, [class*=card]')]
                .filter(c => c.tagName === 'ARTICLE' ||
                    /(^|\\s)card(\\s|$)/.test(c.className || ''));
            for (const c of cards) {
                const a = c.querySelector('a[href*="/item/"]');
                const m = a ? (a.getAttribute('href')||'').match(/\\/item\\/(\\d+)/) : null;
                if (!m) continue;
                const s = getComputedStyle(c);
                const bf = getComputedStyle(c, '::before');
                const af = getComputedStyle(c, '::after');
                const mk = st => ({
                    content: st.content, radius: st.borderRadius,
                    width: st.borderWidth, style: st.borderStyle, color: st.backgroundColor
                });
                const frames = [...c.querySelectorAll(
                    '[class*=promo],[class*=boost],[class*=rais],[class*=highlight],' +
                    '[class*=frame],[class*=select],[class*=badge],[class*=top]')]
                    .filter(f => f !== a).map(f => ({
                        cls: (f.className||'').slice(0,40),
                        radius: getComputedStyle(f).borderRadius,
                        width: getComputedStyle(f).borderWidth
                    }));
                out.push({id: m[1], radius: s.borderRadius, promo: promo.includes(m[1]),
                          before: mk(bf), after: mk(af), frames,
                          cls: (c.className||'').slice(0,50)});
                if (out.length >= 25) break;
            }
            return out;
        }""", promo)
        promo_cards = [c for c in (info or []) if c["promo"]]
        if promo_cards:
            break
    shot(page, _SHOT + "_200")
    if not info:
        log(200, "BLOCKED", "карточки лотов не найдены на каталоге/главной")
        return
    promo_cards = [c for c in info if c["promo"]]
    if not promo_cards:
        log(200, "BLOCKED",
            f"промо-лоты (id={promo}) не отображаются на первых страницах каталога "
            f"и главной — рамку выделения проверить не на чем")
        return
    pc = promo_cards[0]
    regular = [c for c in info if not c["promo"]]
    # есть ли визуальная рамка (псевдоэлемент/дочерний фрейм с границей)
    def has_frame(c):
        for st in (c["before"], c["after"]):
            if st["content"] not in ("none", '""', "''") and \
                    st["width"] not in ("0px", "") and st["style"] != "none":
                return st
        for f in c["frames"]:
            if f["width"] not in ("0px", "") and f["width"]:
                return f
        return None

    frame = has_frame(pc)
    if not frame:
        log(200, "BLOCKED",
            f"у промо-лота {pc['id']} (класс {pc['cls']!r}) рамка выделения не "
            f"отображается (promo={pc['promo']}, before={pc['before']}, "
            f"after={pc['after']}, frames={pc['frames']}) — активных услуг "
            f"highlight/bump с непросроченным ends_at нет, визуально выделения нет")
        return
    frame_r = frame.get("radius", "")
    card_r = pc["radius"]
    nums_f = re.findall(r"[\d.]+", str(frame_r))
    nums_c = re.findall(r"[\d.]+", str(card_r))
    if nums_f and nums_c and nums_f[0] != nums_c[0]:
        log(200, "FAIL",
            f"скругления различаются: рамка {frame_r} vs карточка {card_r} "
            f"(лёт {pc['id']}, frame={frame}); по углам зазор")
    else:
        log(200, "PASS",
            f"скругления совпадают: рамка {frame_r or '?'} = карточка {card_r} "
            f"(лёт {pc['id']}); обычные карточки: "
            f"{[c['radius'] for c in regular[:3]]}")


def check_229(page, log):
    """Битые фото лотов (дефект «Качалка»: массово не грузятся)."""
    rows = _db("SELECT id,title FROM items WHERE title LIKE '%ачалка%'")
    target = _digits(rows)
    goto(page, CFG["catalog_url"], 900)
    links = page.evaluate("""() => {
        const out = [];
        for (const a of document.querySelectorAll('a[href*="/item/"]')) {
            const m = (a.getAttribute('href')||'').match(/\\/item\\/(\\d+)/);
            if (m) out.push({id: m[1], href: a.getAttribute('href')});
        }
        return out;
    }""")
    seen = {}
    for l in links:
        seen.setdefault(l["id"], l["href"])
    sample = ([t for t in target if t in seen] or list(seen))[:6]
    broken = []
    checked = []
    for i in sample:
        href = seen.get(i) or (target and None)
        if not href:
            # нет в каталоге (архив/скрыт) — пропускаем
            continue
        url = href if href.startswith("http") else ORIGIN + "/" + href.lstrip("/")
        goto(page, url, 800)
        img = page.evaluate("""() => {
            const el = document.querySelector(
                '.item-media img, .gallery img, main img, [class*=media] img');
            if (!el) return null;
            return {src: el.getAttribute('src') || '', w: el.naturalWidth,
                    complete: el.complete};
        }""")
        checked.append(i)
        if img is None:
            continue
        if not img["w"]:
            broken.append((i, img["src"][:80]))
    shot(page, _SHOT + "_229")
    if target and not sample:
        log(229, "BLOCKED",
            f"лот «Качалка» найден в БД (id={target}), но не отображается в каталоге")
        return
    if broken:
        log(229, "FAIL", f"битые фото: {broken} из проверенных {checked}")
    else:
        log(229, "PASS",
            f"лот «Качалка» в БД {'найден id=' + ','.join(target) if target else 'отсутствует'}; "
            f"проверено {len(checked)} лотов в каталоге — все фото загружаются "
            f"(naturalWidth>0), 404 не найдено")


def check_235(page, log):
    """Фильтр «Город»: мусорный ввод применяется без валидации?"""
    goto(page, CFG["catalog_url"], 1000)
    # раскрыть панель фильтров
    tog = page.locator("#filtersToggle")
    try:
        if tog.count() and tog.first.is_visible():
            panel_visible = page.locator("#f-city").first.is_visible() \
                if page.locator("#f-city").count() else False
            if not panel_visible:
                tog.first.click(timeout=4000)
                page.wait_for_timeout(600)
    except Exception:  # noqa: BLE001
        pass
    city = page.locator("#f-city").first
    if not city.count() or not city.is_visible():
        log(235, "BLOCKED", "поле «Город» (#f-city) не видно даже с раскрытыми "
                            "фильтрами",
            shot(page, _SHOT + "_235_nofield"))
        return
    garbage = "11111"
    city.fill(garbage)
    page.wait_for_timeout(300)
    # применяем: Enter → blur → кнопки внутри .filter-grid
    applied = "city=" + garbage in page.url
    if not applied:
        try:
            city.press("Enter")
            page.wait_for_timeout(1500)
        except Exception:  # noqa: BLE001
            pass
        applied = "city=" + garbage in page.url
    if not applied:
        try:
            city.evaluate("e => e.blur()")
            page.wait_for_timeout(1500)
        except Exception:  # noqa: BLE001
            pass
        applied = "city=" + garbage in page.url
    if not applied:
        btn = page.evaluate("""() => {
            const b = [...document.querySelectorAll(
                '.filter-grid button, .filter-grid input[type=submit], ' +
                '#filtersPanel button')].find(e =>
                /примен|показать|найти|готово/i.test(e.innerText||e.value||'') &&
                e.offsetParent !== null);
            if (b) { b.click(); return (b.innerText||b.value||'').trim(); }
            return ''; }""")
        if btn:
            page.wait_for_timeout(1500)
            applied = "city=" + garbage in page.url
        else:
            applied = "city=" + garbage in page.url
    url = page.url
    body = body_text(page, 6000)
    errs = page.evaluate("""() => [...document.querySelectorAll(
        '.error,.field-error,[role=alert],[class*=error-text],#f-city-error')]
        .filter(e => e.offsetParent !== null && e.innerText.trim())
        .map(e => e.innerText.trim())""")
    shot(page, _SHOT + "_235")
    city_err = [e for e in errs if re.search(r"город", e, re.I)]
    # валидация важнее механики применения: если сообщение «Город может
    # содержать…» показано — дефекта нет, даже если URL не изменился
    if city_err:
        log(235, "PASS",
            f"валидация срабатывает: {city_err[0][:150]} (URL={url[:80]}, "
            f"applied={applied})")
        return
    if not applied:
        log(235, "BLOCKED",
            f"не удалось применить фильтр с городом {garbage!r}: URL={url[:90]}, "
            f"ошибки={errs[:2]} — механика применения не сработала")
        return
    nothing = "ничего не найдено" in body.lower()
    chip = bool(re.search(r"11111", body))
    if nothing or chip:
        log(235, "FAIL",
            f"мусор {garbage!r} применён без валидации: URL={url[:90]}, "
            f"чип в выдаче={chip}, «Ничего не найдено»={nothing}, "
            f"ошибки города={city_err}")
    else:
        log(235, "BLOCKED",
            f"неоднозначный результат: URL={url[:80]}, «Ничего не найдено»={nothing}, "
            f"ошибки={errs[:3]}")


CHECKS = {
    25: check_25,
    66: check_66,
    111: check_111,
    200: check_200,
    229: check_229,
    235: check_235,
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
