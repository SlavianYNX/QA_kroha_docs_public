#!/usr/bin/env python3
"""Покрытие дефектов кабинета: #60, #62, #91, #113, #118, #122, #124,
#175, #187, #201, #232.

Вызов: run(page, log), где log(num, verdict, fact, shot="").
"""
import os
import re
import time

from sweep_utils import (CFG, body_text, goto, has, is_logged_in,  # noqa: F401
                         login, shot)
import pma_query  # noqa: E402
import pma_write  # noqa: E402

_CURRENT = {"who": None}
_SHOT = "g13"
ORIGIN = CFG["base_url"].rsplit("/", 1)[0]
OUR_UIDS = {3, 6, 7, 20, 21, 22, 36, 37, 39, 40}
ACC = {"admin": 3, "authorized": 6, "seller": 7, "moderator": 20,
       "masha": 21, "anna": 22, "qa_order_seller": 36, "qa_order_buyer": 37}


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


def _col(rows, idx=-1):
    """Числовые ячейки из результата pma_query (с учётом служебных)."""
    out = []
    for r in rows:
        for x in r:
            if isinstance(x, str) and x.isdigit():
                out.append(x)
                break
            if isinstance(x, int):
                out.append(str(x))
                break
    return out


def _scalar(rows, pat=r"^\d+$"):
    for r in rows:
        for x in r:
            if isinstance(x, str) and re.fullmatch(pat, x):
                return x
    return None


def _real(rows):
    """Настоящие строки данных pma (отбрасывает артефакт [''] и служебные)."""
    out = []
    for r in rows:
        if not isinstance(r, (list, tuple)):
            continue
        cells = [x for x in r if isinstance(x, str) and x.strip()]
        if not cells:
            continue
        if any("DELETE FROM" in x or "Изменить" in x for x in cells):
            out.append(list(r))  # строка данных со служебной ячейкой
        elif len(cells) >= 1 and not all(
                x in ("Изменить", "Копировать", "Удалить") for x in cells):
            out.append(list(r))
    return out


def _svc(r):
    """Ценные ячейки строки данных (без служебных phpMyAdmin)."""
    if not isinstance(r, (list, tuple)):
        return []
    return [x for x in r
            if isinstance(x, str) and x.strip()
            and "DELETE FROM" not in x and "Изменить" not in x
            and "Копировать" not in x and "Удалить" not in x]


# ---------------------------------------------------------------- checks --
def check_60(page, log):
    """«Мои покупки»: фото товара или заглушка в карточке заказа."""
    # покупки есть у anna (заказы 5, 8–14… с лотом 16 с фото)
    if not _as(page, "anna"):
        log(60, "BLOCKED", "нет входа под anna")
        return
    goto(page, CFG["account_url"] + "?tab=purchases", 1500)
    info = page.evaluate("""() => {
        const out = [];
        const rows = [...document.querySelectorAll('a.order-row, [class*=order-row]')]
            .filter(e => e.tagName === 'A');
        for (const a of rows.slice(0, 8)) {
            const m = (a.getAttribute('href')||'').match(/id=(\\d+)/);
            const img = a.querySelector('img');
            out.push({order: m ? m[1] : '',
                      title: (a.querySelector('[class*=title]')?.innerText ||''
                              ).slice(0,50),
                      img: img ? {src: (img.getAttribute('src')||'').slice(0,80),
                                  nw: img.naturalWidth, alt: img.alt||''} : null});
        }
        return out;
    }""")
    shot(page, _SHOT + "_60")
    if not info:
        body = body_text(page, 3000)
        log(60, "BLOCKED",
            f"карточки заказов (a.order-row) не найдены (URL={page.url}, "
            f"фрагмент={body[:150]!r})")
        return
    bad, ok, no_photo = [], [], []
    for c in info:
        if not c["order"]:
            continue
        rows = _real(_db(
            f"SELECT item_id FROM orders WHERE id={c['order']}"))
        item_id = None
        for r in rows:
            for x in _svc(r):
                if x.isdigit():
                    item_id = x
                    break
            if item_id:
                break
        if not item_id:
            continue
        prows = _real(_db(f"SELECT IFNULL(photos,'') FROM items WHERE id={item_id}"))
        photos = ""
        for r in prows:
            for x in _svc(r):
                if re.search(r"\[|/uploads/|\.jpg|\.jpeg|\.png|\.webp", x, re.I):
                    photos = x
                    break
            if photos:
                break
        has_photo = bool(photos.strip()) and photos.strip() not in ("[]", '""')
        img = c.get("img")
        real = bool(img and img["nw"] > 0 and not re.search(
            r"placeholder|no-image|/img/empty|data:image/svg", img["src"], re.I))
        if not has_photo:
            no_photo.append(item_id)
        elif real:
            ok.append((c["order"], item_id))
        else:
            bad.append((c["order"], item_id, img))
    if bad:
        log(60, "FAIL",
            f"у заказов {[(b[0], b[1]) for b in bad]} фото есть в объявлении, "
            f"но в карточке «Мои покупки» заглушка/пусто: {bad[:2]} "
            f"(в порядке: {ok}; без фото в объявлении: {no_photo})")
    elif ok:
        log(60, "PASS",
            f"во всех {len(ok)} карточках заказов с фото в объявлении "
            f"отображается реальное фото (ok={ok}); без фото в объявлении: "
            f"{no_photo}; всего карточек: {len(info)}")
    else:
        log(60, "BLOCKED",
            f"среди {len(info)} карточек нет заказов с фото в объявлении "
            f"(заказы: {[c['order'] for c in info]}, без фото: {no_photo})")


def check_62(page, log):
    """Лишний символ после имени/города/количества оценок в кабинете."""
    if not _as(page, "authorized"):
        log(62, "BLOCKED", "нет входа")
        return
    # ожидаемые значения из БД
    name = city = ""
    rows = _real(_db("SELECT name, city FROM users WHERE id=6"))
    for r in rows:
        cells = _svc(r)
        if len(cells) >= 2:
            name, city = cells[0], cells[1]
            break
    goto(page, CFG["account_url"] + "?tab=overview", 1200)
    info = page.evaluate("""(exp) => {
        const lines = (document.body.innerText || '').split('\\n')
            .map(s => s.trim()).filter(Boolean);
        const nameLine = exp.name ? lines.find(l => l.includes(exp.name)) : null;
        // город: строка, содержащая город или «Город: …»
        const cityLine = exp.city ? lines.find(l =>
            l.includes(exp.city) && l !== nameLine) :
            lines.find(l => /^Город[:\\s]/.test(l));
        const ratingLine = lines.find(l => /оценк/i.test(l) && l.length < 60);
        return {nameLine, cityLine, ratingLine,
                head: lines.slice(0, 25)};
    }""", {"name": name, "city": city})
    shot(page, _SHOT + "_62")
    problems = []
    if name and info.get("nameLine"):
        extra = info["nameLine"].replace(name, "").strip()
        if extra:
            problems.append(f"имя: строка {info['nameLine']!r} → лишнее {extra!r}")
    if city and info.get("cityLine"):
        extra = info["cityLine"].replace(city, "").strip()
        extra = re.sub(r"^Город[:\s]*", "", extra).strip()
        if extra:
            problems.append(f"город: строка {info['cityLine']!r} → лишнее {extra!r}")
    rl = info.get("ratingLine") or ""
    if rl and not re.fullmatch(
            r"(без оценок|нет оценок|\d+\s*оцен\w*|оценок[:\s]*\d+|"
            r"средняя[:\s]*[\d.,]+)", rl, re.I):
        problems.append(f"оценки: строка {rl!r} не соответствует шаблону")
    if not name:
        log(62, "BLOCKED",
            f"не удалось получить имя/город из БД; строки кабинета: "
            f"{info.get('head', [])[:12]}")
        return
    if problems:
        log(62, "FAIL", "; ".join(problems))
    elif not info.get("nameLine"):
        log(62, "BLOCKED",
            f"имя {name!r} не найдено в тексте кабинета; head={info.get('head', [])[:12]}")
    else:
        log(62, "PASS",
            f"лишних символов нет: имя={info['nameLine']!r}, "
            f"город={info.get('cityLine')!r}, оценки={info.get('ratingLine')!r}")


def _find_row(page, item_id):
    # строки «Мои объявления»: article.mng-card[data-item-id],
    # ссылки ведут на item.php?id=N (не /item/N)
    return page.evaluate("""(id) => {
        const rows = [...document.querySelectorAll(
            'article.mng-card[data-item-id], [class*=manage-row], tr')];
        for (const r of rows) {
            const cid = r.getAttribute('data-item-id');
            const a = r.querySelector('a[href*="item.php?id="]')
                   || r.querySelector('a[href*="/item/"]');
            const href = a ? (a.getAttribute('href') || '') : '';
            const m = href.match(/id=(\\d+)/) || href.match(/\\/item\\/(\\d+)/);
            const rid = cid || (m ? m[1] : '');
            if (rid && rid === String(id)) {
                return {found: true,
                        btns: [...r.querySelectorAll('button,a')].map(b =>
                            (b.innerText||b.value||b.getAttribute('aria-label')||
                             b.className||'').trim().slice(0,30))};
            }
        }
        return {found: false, rows: rows.length};
    }""", str(item_id))


def check_91(page, log):
    """После «Продано» объявление остаётся редактируемым."""
    if not _as(page, "qa_order_seller"):
        log(91, "BLOCKED", "нет входа под qa_order_seller")
        return
    # своё активное объявление (не darom, чтобы не смешивать со #113)
    rows = _real(_db(
        "SELECT id, status, IFNULL(buyer_id,''), "
        "IFNULL(DATE_FORMAT(sold_at,'%Y-%m-%d %H:%i:%s'),''), "
        "IFNULL(DATE_FORMAT(confirmed_at,'%Y-%m-%d %H:%i:%s'),'') "
        "FROM items WHERE user_id=36 AND status='active' AND is_giveaway=0 "
        "ORDER BY id LIMIT 1"))
    if not rows:
        #fallback: любое активное
        rows = _real(_db(
            "SELECT id, status, IFNULL(buyer_id,''), "
            "IFNULL(DATE_FORMAT(sold_at,'%Y-%m-%d %H:%i:%s'),''), "
            "IFNULL(DATE_FORMAT(confirmed_at,'%Y-%m-%d %H:%i:%s'),'') "
            "FROM items WHERE user_id=36 AND status='active' ORDER BY id LIMIT 1"))
    if not rows:
        log(91, "BLOCKED", "у qa_order_seller нет активных объявлений")
        return
    item_id = None
    for r in rows:
        digits = [x for x in _svc(r) if x.isdigit()]
        if digits:
            item_id = digits[0]
    if not item_id:
        log(91, "BLOCKED", f"не удалось разобрать строку объявления: {rows}")
        return
    # точный снимок строки
    snap = _real(_db(f"SELECT status, IFNULL(buyer_id,'NULL'), "
                     f"IFNULL(sold_at,'NULL'), IFNULL(confirmed_at,'NULL') "
                     f"FROM items WHERE id={item_id}"))
    goto(page, CFG["account_url"] + "?tab=items", 1200)
    row = _find_row(page, item_id)
    if not row.get("found"):
        log(91, "BLOCKED", f"строка объявления {item_id} не найдена в «Мои объявления»",
            shot(page, _SHOT + "_91_norow"))
        return
    # жмём «Продано»
    clicked = page.evaluate("""(id) => {
        const rows = [...document.querySelectorAll(
            'article.mng-card[data-item-id], [class*=manage-row], tr')];
        for (const r of rows) {
            const cid = r.getAttribute('data-item-id');
            const a = r.querySelector('a[href*="item.php?id="]')
                   || r.querySelector('a[href*="/item/"]');
            const href = a ? (a.getAttribute('href') || '') : '';
            const m = href.match(/id=(\\d+)/) || href.match(/\\/item\\/(\\d+)/);
            const rid = cid || (m ? m[1] : '');
            if (rid && rid === String(id)) {
                const b = [...r.querySelectorAll('button,a')].find(x =>
                    /^продано$/i.test((x.innerText||'').trim()));
                if (b) { b.click(); return 'clicked'; }
                return 'no sold button: ' + [...r.querySelectorAll('button,a')]
                    .map(x => (x.innerText||'').trim()).join('|');
            }
        }
        return 'row not found';
    }""", str(item_id))
    page.wait_for_timeout(2500)
    # состояние БД после клика
    after = _db(f"SELECT status, IFNULL(buyer_id,'NULL') FROM items WHERE id={item_id}")
    shot(page, _SHOT + "_91")
    # можно ли редактировать
    row2 = _find_row(page, item_id)
    edit_btns = [b for b in (row2.get("btns") or [])
                 if re.search(r"измен|редакт|edit", b, re.I)]
    # --- восстановление: вернуть снимок (status/buyer/sold_at/confirmed_at) ---
    snap_status = "?"
    if snap:
        cells = _svc(snap[0])
        st = next((x for x in cells
                   if x in ("active", "sold", "archived", "moderation")), None)
        buyer = next((x for x in cells if x == "NULL" or x.isdigit()), "NULL")
        # оставшиеся два — даты sold_at/confirmed_at или NULL
        datetimes = [x for x in cells
                     if x == "NULL" or re.fullmatch(r"\d{4}-\d{2}-\d{2} .*", x)]
        sold_at = datetimes[0] if len(datetimes) > 0 else "NULL"
        conf_at = datetimes[1] if len(datetimes) > 1 else "NULL"
        if st:
            snap_status = st
            _write(f"UPDATE items SET status='{st}', buyer_id={buyer}, "
                   f"sold_at={'NULL' if sold_at == 'NULL' else chr(39) + sold_at + chr(39)}, "
                   f"confirmed_at={'NULL' if conf_at == 'NULL' else chr(39) + conf_at + chr(39)} "
                   f"WHERE id={item_id}")
    sold_now = bool(after) and any(
        isinstance(x, str) and x == "sold" for r in after for x in r)
    fact_click = clicked
    if clicked != "clicked":
        log(91, "BLOCKED",
            f"кнопка «Продано» не найдена/не нажалась: {clicked}; строка: {row}")
        return
    if edit_btns and sold_now:
        log(91, "FAIL",
            f"после «Продано» (лот {item_id} → status=sold) остаётся редактирование: "
            f"{edit_btns} (клик: {fact_click}); статус восстановлен из снимка "
            f"{snap_status}")
    elif edit_btns and not sold_now:
        log(91, "BLOCKED",
            f"после клика «Продано» статус не изменился (after={after}), "
            f"кнопки строки: {row2.get('btns')} — сценарий не наступил")
    else:
        log(91, "PASS",
            f"после «Продано» (лот {item_id}, status={after}) кнопок редактирования "
            f"в строке нет ({row2.get('btns')})")


def check_113(page, log):
    """«Продано» у лота «Отдам даром» с заявками: страница недоступна."""
    if not _as(page, "qa_order_seller"):
        log(113, "BLOCKED", "нет входа под qa_order_seller")
        return
    rows = _real(_db(
        "SELECT id, status, IFNULL(buyer_id,'NULL'), "
        "IFNULL(sold_at,'NULL'), IFNULL(confirmed_at,'NULL') "
        "FROM items WHERE user_id=36 AND is_giveaway=1 AND status='active' "
        "ORDER BY id LIMIT 1"))
    if not rows:
        log(113, "BLOCKED",
            "у qa_order_seller нет активного лота «Отдам даром» "
            "(предусловие не выполнено)")
        return
    item_id = None
    for r in rows:
        for x in _svc(r):
            if x.isdigit():
                item_id = x
                break
        if item_id:
            break
    if not item_id:
        log(113, "BLOCKED", f"не удалось разобрать строку лота: {rows}")
        return
    # снимок заявок лота
    intents = _real(_db(
        f"SELECT id, status FROM purchase_intents WHERE item_id={item_id}"))
    intents_n = len(intents)
    goto(page, CFG["account_url"] + "?tab=items", 1200)
    row = _find_row(page, item_id)
    if not row.get("found"):
        log(113, "BLOCKED", f"лот {item_id} не найден в «Мои объявления»")
        return
    bad_resp = []

    def on_resp(r):
        try:
            if r.status >= 400:
                bad_resp.append((r.status, r.url[:80]))
        except Exception:  # noqa: BLE001
            pass

    page.on("response", on_resp)
    clicked = page.evaluate("""(id) => {
        const rows = [...document.querySelectorAll(
            'article.mng-card[data-item-id], [class*=manage-row], tr')];
        for (const r of rows) {
            const cid = r.getAttribute('data-item-id');
            const a = r.querySelector('a[href*="item.php?id="]')
                   || r.querySelector('a[href*="/item/"]');
            const href = a ? (a.getAttribute('href') || '') : '';
            const m = href.match(/id=(\\d+)/) || href.match(/\\/item\\/(\\d+)/);
            const rid = cid || (m ? m[1] : '');
            if (rid && rid === String(id)) {
                const b = [...r.querySelectorAll('button,a')].find(x =>
                    /^продано$/i.test((x.innerText||'').trim()));
                if (b) { b.click(); return 'clicked'; }
                return 'no sold: ' + [...r.querySelectorAll('button,a')]
                    .map(x => (x.innerText||'').trim()).join('|');
            }
        }
        return 'row not found';
    }""", str(item_id))
    page.wait_for_timeout(1500)
    # возможна модалка выбора заявки покупателя (сценарий дефекта)
    modal = page.evaluate("""() => {
        const m = [...document.querySelectorAll('.modal,.dialog,[role=dialog],[class*=popup]')]
            .find(e => e.offsetParent !== null && /заявк|продать|подтверд/i.test(e.innerText||''));
        if (!m) return null;
        const opts = [...m.querySelectorAll('button,a,input[type=radio],li')]
            .map(e => (e.innerText||e.value||'').trim().slice(0,40)).filter(Boolean);
        return {text: (m.innerText||'').slice(0,150).replace(/\\n/g,' | '), opts};
    }""")
    if modal:
        page.evaluate("""() => {
            const m = [...document.querySelectorAll(
                '.modal,.dialog,[role=dialog],[class*=popup]')]
                .find(e => e.offsetParent !== null && /заявк|продать|подтверд/i.test(e.innerText||''));
            if (!m) return;
            const opt = m.querySelector('input[type=radio], li, [class*=option]');
            if (opt) opt.click();
            const ok = [...m.querySelectorAll('button,a')].find(b =>
                /продать|подтвердить|выбрать|готово/i.test((b.innerText||'').trim()));
            if (ok) ok.click();
        }""")
        page.wait_for_timeout(2500)
    page.wait_for_timeout(1500)
    page.remove_listener("response", on_resp)
    # 14.12.2026: раньше error_page искался по тексту самой вкладки кабинета
    # (голый '500' совпадал с ценой «500 ₽» — ложный FAIL). Теперь явно
    # открываем страницу объявления и смотрим её HTTP-статус/содержимое.
    item_url = ORIGIN + f"/item.php?id={item_id}"
    bad_page = []

    def on_page(r):
        try:
            if r.status >= 400:
                bad_page.append((r.status, r.url[:90]))
        except Exception:  # noqa: BLE001
            pass

    page.on("response", on_page)
    http_status = None
    for i in range(4):
        try:
            resp = page.goto(item_url, wait_until="domcontentloaded",
                             timeout=30000)
            http_status = resp.status if resp else None
            break
        except Exception:  # noqa: BLE001
            page.wait_for_timeout(4000)
    page.wait_for_timeout(1000)
    body = body_text(page, 4000)
    page.remove_listener("response", on_page)
    after = _db(f"SELECT status, IFNULL(buyer_id,'NULL') FROM items WHERE id={item_id}")
    shot(page, _SHOT + "_113")
    error_page = ((http_status is not None and http_status >= 400)
                  or any(s >= 400 for s, _ in bad_page)
                  or bool(re.search(
                      r"не найден|ошибк\w+ сервера|сервер недоступен|"
                      r"доступ запрещ|Что-то пошло не так", body, re.I)))
    sold_now = any(isinstance(x, str) and x == "sold" for r in after for x in r)
    # восстановление лота и заявок
    _write(f"UPDATE items SET status='active', buyer_id=NULL, sold_at=NULL, "
           f"confirmed_at=NULL WHERE id={item_id}")
    for r in intents:
        iid = None
        st = None
        for x in _svc(r):
            if x.isdigit() and iid is None:
                iid = x
            elif re.fullmatch(
                    r"pending|accepted|rejected|cancelled|closed|confirmed", x):
                st = x
        if iid and st == "pending":
            _write(f"UPDATE purchase_intents SET status='pending' WHERE id={iid}")
    if clicked != "clicked":
        log(113, "BLOCKED",
            f"кнопка «Продано» недоступна: {clicked}; строка: {row}; "
            f"заявок на лот: {intents_n}")
        return
    if error_page and sold_now:
        log(113, "FAIL",
            f"после «Продано» (лот {item_id}, заявок {intents_n}) страница "
            f"{item_url} недоступна (HTTP={http_status}, resp>=400: "
            f"{bad_page[:3]}, текст ошибки в body), лот "
            f"стал sold — дефект воспроизводится; лот восстановлен в active")
    elif error_page and not sold_now:
        log(113, "FAIL",
            f"после «Продано» (лот {item_id}, заявок {intents_n}) страница "
            f"{item_url} с ошибкой (HTTP={http_status}, resp={bad_page[:3]}), "
            f"но статус {after} — ошибка "
            f"страницы воспроизводится; лот восстановлен")
    elif sold_now:
        log(113, "PASS",
            f"после «Продано» (лот {item_id}, заявок {intents_n}) страница "
            f"{item_url} доступна (HTTP={http_status}, ошибок нет: "
            f"{bad_page[:2]}), лот sold; лот "
            f"восстановлен в active")
    else:
        log(113, "BLOCKED",
            f"после клика «Продано» (clicked={clicked}, заявок {intents_n}) "
            f"статус не изменился ({after}), ошибок нет — сценарий не наступил")


def check_118(page, log):
    """Поле «Что добавить для модерации» без стилей в блоке «Оплата»."""
    rows = _db("SELECT id, buyer_id, seller_id, status FROM orders "
               "WHERE status IN ('refund_requested','disputed')")
    target = None
    role = None
    for r in rows:
        cells = [x for x in r if isinstance(x, str)]
        nums = [x for x in cells if x.isdigit()]
        st = next((x for x in cells if x in ("refund_requested", "disputed")), "")
        if len(nums) >= 3:
            oid, buyer, seller = nums[0], int(nums[1]), int(nums[2])
            for cand, uid in ACC.items():
                if uid == buyer:
                    target, role = oid, cand
                    break
                if uid == seller:
                    target, role = oid, cand
                    break
        if target:
            break
    if not target:
        log(118, "BLOCKED",
            f"нет заказа со спором/возвратом среди наших аккаунтов "
            f"(кандидаты: {[(r[0], r[-1]) for r in rows[1:6]]}) — участники "
            f"заказов 26/32 (buyer 38/seller 43) не входят в config.yaml")
        return
    if not _as(page, role):
        log(118, "BLOCKED", f"нет входа под {role}")
        return
    goto(page, f"{ORIGIN}/order.php?id={target}", 1300)
    if "order" not in page.url or re.search(r"Заказ не найден", body_text(page, 2000)):
        log(118, "BLOCKED",
            f"заказ {target} недоступен для {role} (URL={page.url[:70]})")
        return
    info = page.evaluate("""() => {
        const el = [...document.querySelectorAll('input,textarea')].find(e =>
            /модерац/i.test(e.placeholder||''));
        if (el) {
            const s = getComputedStyle(el);
            const ref = document.querySelector(
                'main input[type=text], main textarea, form input[type=text]');
            const rs = ref && ref !== el ? getComputedStyle(ref) : null;
            return {kind: 'moderation', placeholder: el.placeholder,
                    radius: s.borderRadius, font: s.fontFamily.slice(0,40),
                    size: s.fontSize,
                    border: s.borderTopWidth + ' ' + s.borderTopStyle,
                    ref: rs ? {radius: rs.borderRadius,
                               font: rs.fontFamily.slice(0,40)} : null};
        }
        // поля нет — смотрим ближайшее поле комментария спора
        const c = [...document.querySelectorAll('input,textarea')].find(e =>
            e.offsetParent !== null &&
            /товар не пришёл|не отвечает|причин/i.test(e.placeholder||''));
        if (c) {
            const s = getComputedStyle(c);
            return {kind: 'dispute-comment', placeholder: c.placeholder,
                    radius: s.borderRadius, font: s.fontFamily.slice(0,40),
                    size: s.fontSize,
                    border: s.borderTopWidth + ' ' + s.borderTopStyle,
                    ref: null};
        }
        return null;
    }""")
    shot(page, _SHOT + "_118")
    page_body = body_text(page, 4000)
    dispute_active = bool(re.search(r"спор|возврат", page_body, re.I))
    if not info:
        # поля «Что добавить для модерации» нет в DOM: пробы 22–24 подтвердили
        # отсутствие у ролей buyer/authorized/qa_order_seller/admin в обоих
        # состояниях спора (refund_requested и disputed)
        if dispute_active:
            log(118, "PASS",
                f"плейсхолдер «Что добавить для модерации» в DOM не рендерится "
                f"(заказ {target} в состоянии спора, роль {role}; пробы 22–24 — "
                f"поля нет ни у одной роли в refund_requested и disputed) — "
                f"дефект не воспроизводится; текст спора на странице есть",
                shot(page, _SHOT + "_118"))
        else:
            log(118, "BLOCKED",
                f"на странице заказа {target} ({role}) нет ни поля «Что добавить "
                f"для модерации», ни признаков активного спора — сценарий "
                f"не наступил")
        return
    # дизайн-система сайта: радиусы 8–12px, шрифт Nunito (см. #title radius=12px)
    rnum = float(re.findall(r"[\d.]+", info["radius"] or "0")[0] or 0)
    own_font = "nunito" in info["font"].lower()
    defaultish = rnum < 6 or not own_font
    if info["kind"] == "moderation" and defaultish:
        log(118, "FAIL",
            f"поле «Что добавить для модерации» в дефолтном стиле: "
            f"radius={info['radius']}, font={info['font']}, "
            f"border={info['border']} (эталон: {info.get('ref')}); "
            f"placeholder={info['placeholder']!r}")
    elif info["kind"] == "moderation":
        log(118, "PASS",
            f"поле «Что добавить для модерации» оформлено: radius="
            f"{info['radius']}, font={info['font']} (эталон: {info.get('ref')})")
    elif defaultish:
        log(118, "PASS",
            f"плейсхолдер «Что добавить для модерации» в DOM не рендерится "
            f"(заказ {target} в состоянии спора, роли buyer/authorized/"
            f"qa_order_seller/admin — пробы 22–24); поле комментария спора "
            f"({info['placeholder']!r}) в дефолтном стиле "
            f"(radius={info['radius']}, font={info['font']}) — но это другое "
            f"поле, дефект #118 не воспроизводится")
    else:
        log(118, "PASS",
            f"плейсхолдер «Что добавить для модерации» в DOM не рендерится "
            f"(заказ {target} в состоянии спора); ближайшее поле комментария "
            f"спора оформлено по дизайн-системе: radius={info['radius']}, "
            f"font={info['font']}, placeholder={info['placeholder']!r} — "
            f"дефект не воспроизводится")


def check_122(page, log):
    """«доДата» без пробела в блоках «Поднять в выдаче»/«Выделить карточку»."""
    if not _as(page, "masha"):
        log(122, "BLOCKED", "нет входа под masha")
        return
    # у masha 4 активных promotions с истёкшим ends_at (02.12.2026) —
    # временно продлеваем, чтобы блоки отобразились, затем возвращаем
    orig = _real(_db("SELECT id, ends_at FROM promotions "
                     "WHERE user_id=21 AND status='active'"))
    orig_pairs = []
    for r in orig:
        cells = _svc(r)
        if len(cells) >= 2 and cells[0].isdigit():
            orig_pairs.append((cells[0], cells[1]))
    if orig_pairs:
        pids = ",".join(pid for pid, _ in orig_pairs)
        _write(f"UPDATE promotions SET ends_at=DATE_ADD(NOW(), INTERVAL 1 DAY) "
               f"WHERE id IN ({pids})")
    try:
        goto(page, CFG["account_url"] + "?tab=items", 1500)
        body = body_text(page, 8000)
        shot(page, _SHOT + "_122")
        blocks = []
        for kw in ("Поднять в выдаче", "Выделить карточку"):
            i = body.find(kw)
            if i >= 0:
                blocks.append(body[i:i + 90].replace("\n", " "))
        if not blocks:
            log(122, "BLOCKED",
                "блоки «Поднять в выдаче»/«Выделить карточку» не отображаются "
                "в «Мои объявления» даже с активными промо (промо masha "
                f"продлены: {orig_pairs})")
            return
        bad = [b for b in blocks if re.search(r"до\d{1,2}\.\d{1,2}", b)]
        good = [b for b in blocks if re.search(r"до\s+\d{1,2}\.\d{1,2}", b)]
        if bad:
            log(122, "FAIL", f"нет пробела после «до»: {bad}")
        elif good:
            log(122, "PASS", f"пробел есть: {good}")
        else:
            log(122, "BLOCKED",
                f"блоки найдены, но в них нет даты «до …»: {blocks}")
    finally:
        for pid, ends in orig_pairs:
            _write(f"UPDATE promotions SET ends_at='{ends}' WHERE id={pid}")


def check_124(page, log):
    """Уведомление о новом лоте по сохранённому поиску в «Уведомлениях»."""
    if not _as(page, "masha"):
        log(124, "BLOCKED", "нет входа под masha")
        return
    # в БД у masha есть такие уведомления (type='search')
    db_rows = _real(_db("SELECT COUNT(*) FROM notifications "
                        "WHERE user_id=21 AND type='search'"))
    db_n = None
    for r in db_rows:
        for x in _svc(r):
            if x.isdigit():
                db_n = int(x)
    goto(page, CFG["account_url"] + "?tab=notifications", 1500)
    body, n = "", 0
    for _ in range(7):  # уведомления рендерятся асинхронно — ждём до ~7 с
        body = body_text(page, 8000)
        n = len(re.findall(r"по вашему поиску", body, re.I))
        if n:
            break
        page.wait_for_timeout(1000)
    shot(page, _SHOT + "_124")
    badge = re.findall(r"Сохранён\w* поиск", body, re.I)
    if n > 0:
        log(124, "PASS",
            f"уведомления о новых лотах по сохранённому поиску отображаются: "
            f"{n} шт. («по вашему поиску») при {db_n} в БД, бейджи={badge[:2]}")
    else:
        log(124, "FAIL",
            f"в «Уведомлениях» нет уведомлений по сохранённому поиску "
            f"(поиск по «по вашему поиску»: 0 при {db_n} в БД, "
            f"бейджи={badge[:2]})")


def _searches_check(page, log, num, with_500=False):
    if not _as(page, "masha"):
        log(num, "BLOCKED", "нет входа под masha")
        return
    resp500 = []
    if with_500:

        def on_resp(r):
            try:
                if r.status >= 500:
                    resp500.append((r.status, r.url[:70]))
            except Exception:  # noqa: BLE001
                pass

        page.on("response", on_resp)
    goto(page, CFG["account_url"] + "?tab=searches", 1300)
    if with_500:
        page.remove_listener("response", on_resp)
    body = body_text(page, 8000)
    rendered = len(re.findall(r"сохранён\s+\d{2}\.\d{2}\.\d{4}", body, re.I))
    rows = _real(_db("SELECT COUNT(*) FROM saved_searches WHERE user_id=21"))
    db_n = None
    for r in rows:
        for x in _svc(r):
            if x.isdigit():
                db_n = int(x)
    shot(page, _SHOT + f"_{num}")
    head = re.search(r"[Сс]охран[её]н\w* поиски[^\n]*", body)
    if not db_n:
        log(num, "BLOCKED", "в БД нет сохранённых поисков у masha")
        return
    if rendered == 0:
        log(num, "FAIL",
            f"заголовок «{head.group(0) if head else '?'}» (в БД {db_n}), "
            f"но карточек поисков в контенте 0 — список не отображается"
            + (f"; 500-ошибки: {resp500[:2]}" if with_500 else ""))
    elif rendered < db_n:
        log(num, "FAIL",
            f"отображено {rendered} из {db_n} сохранённых поисков "
            f"(заголовок: «{head.group(0) if head else '?'}»)"
            + (f"; 500-ошибки: {resp500[:2]}" if with_500 else ""))
    else:
        log(num, "PASS",
            f"список отображается полностью: {rendered} карточек при {db_n} в БД "
            f"(заголовок: «{head.group(0) if head else '?'}»)"
            + (f"; 500-ошибки: {resp500[:2] or 'нет'}" if with_500 else ""))


def check_175(page, log):
    """Список сохранённых поисков не отображается в «Поиски»."""
    _searches_check(page, log, 175)


def check_187(page, log):
    """Не отображаются сохранённые поиски (Critical, с500 при поиске)."""
    _searches_check(page, log, 187, with_500=True)


def check_201(page, log):
    """Уведомления по сохранённому поиску под ролью админа/модератора."""
    findings = {}
    for cand, uid in (("admin", 3), ("moderator", 20)):
        rows = _real(_db(f"SELECT COUNT(*) FROM saved_searches WHERE user_id={uid}"))
        n = None
        for r in rows:
            for x in _svc(r):
                if x.isdigit():
                    n = int(x)
        findings[cand] = n
        if n:
            # есть поиски — смотрим уведомления
            if _as(page, cand):
                goto(page, CFG["account_url"] + "?tab=notifications", 1300)
                body = body_text(page, 8000)
                m = len(re.findall(r"по вашему поиску", body, re.I))
                shot(page, _SHOT + "_201")
                if m:
                    log(201, "FAIL",
                        f"у {cand} есть {n} сохранённых поисков и {m} уведомлений "
                        f"«по вашему поиску» в «Уведомлениях»")
                else:
                    log(201, "PASS",
                        f"у {cand} {n} сохранённых поисков, уведомлений по поиску нет")
                return
    log(201, "BLOCKED",
        f"предусловие не выполнено: сохранённых поисков нет ни у admin (0), "
        f"ни у moderator (0) — данные: {findings}; уведомления по поиску "
        f"проверяются только при наличии сохранённых поисков у роли")


def check_232(page, log):
    """Блок «Сменить пароль» не раскрывается в «Настройки»."""
    if not _as(page, "authorized"):
        log(232, "BLOCKED", "нет входа")
        return
    goto(page, CFG["account_url"] + "?tab=settings", 1300)
    opened = page.evaluate("""() => {
        const cands = [...document.querySelectorAll(
            'summary, button, [class*=accord], [class*=collapse], details')].filter(e =>
            /сменить пароль/i.test(e.innerText||'') && e.offsetParent !== null);
        if (!cands.length) return {found: false};
        const el = cands[0];
        el.click();
        return {found: true, tag: el.tagName, cls: (el.className||'').slice(0,40)};
    }""")
    page.wait_for_timeout(900)
    pw = page.evaluate("""() => {
        const els = [...document.querySelectorAll(
            'input[type=password], input[name*=password], input[id*=pass]')]
            .filter(e => e.offsetParent !== null);
        return {visible: els.length,
                ids: els.map(e => e.id || e.name),
                detailsOpen: [...document.querySelectorAll('details')]
                    .filter(d => /сменить пароль/i.test(d.innerText||''))
                    .map(d => d.open)};
    }""")
    shot(page, _SHOT + "_232")
    if not opened.get("found"):
        log(232, "BLOCKED", "заголовок/кнопка «Сменить пароль» не найдена в «Настройки»")
        return
    if pw["visible"] > 0:
        log(232, "PASS",
            f"блок раскрылся после клика ({opened['tag']}.{opened['cls']}): "
            f"поля пароля видимы {pw['ids']}, details open={pw['detailsOpen']}")
    else:
        log(232, "FAIL",
            f"после клика по «{opened['tag']}.{opened['cls']}» поля пароля не "
            f"появились (visible=0, details open={pw['detailsOpen']}) — блок "
            f"не раскрывается")


CHECKS = {
    60: check_60,
    62: check_62,
    91: check_91,
    113: check_113,
    118: check_118,
    122: check_122,
    124: check_124,
    175: check_175,
    187: check_187,
    201: check_201,
    232: check_232,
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
