#!/usr/bin/env python3
"""Дозаполнение стенда: поиски, история, админка, продвижение, заявка.

Создаёт/обновляет только results/seed_data2.json. Не трогает config.yaml,
sweep_*.py, probe*.py, отчёты и results/sweep_results.json.
"""
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlencode

import sweep_utils as su

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

OUT = su.OUT
RESULT = OUT / "seed_data2.json"
BASE = su.CFG["base_url"].split("/index.php")[0].rstrip("/")
FORM = su.CFG["base_url"].replace("index.php", "post_form.php") + "?fragment=1"
CATALOG = su.CFG["catalog_url"]
ADMIN = BASE + "/admin.php"
ACCOUNT = su.CFG["account_url"]
PHOTO = OUT / "test_lot_photo.jpg"
TS = time.strftime("%Y%m%d%H%M%S")
START = time.monotonic()
DEADLINE = START + 14 * 60

try:
    DATA = json.loads(RESULT.read_text(encoding="utf-8"))
except Exception:
    DATA = {}
for key, default in (("searches", {}), ("history", {}), ("admin_page2", {}),
                     ("promoted", []), ("site_review", {}),
                     ("free_lot_buttons", []), ("notes", [])):
    DATA.setdefault(key, default)


def save():
    RESULT.write_text(json.dumps(DATA, ensure_ascii=False, indent=2),
                      encoding="utf-8")
    print("[json]", "t=", int(time.monotonic() - START), flush=True)


def note(text):
    DATA["notes"].append(text)
    print("[note]", text[:220], flush=True)
    save()


def left():
    return DEADLINE - time.monotonic()


def go(page, url, wait=450):
    """Устойчивый переход: перезапуск при «navigation interrupted»."""
    for attempt in range(4):
        try:
            su.goto(page, url, wait)
            return True
        except Exception as exc:
            msg = str(exc)[:110]
            print("[go] retry", attempt + 1, msg, flush=True)
            page.wait_for_timeout(1000 + attempt * 700)
    return False


def js_click(page, selector):
    return page.locator(selector).first.evaluate("e => { e.click(); return true; }")


def login_retry(page, who):
    for attempt in range(3):
        try:
            page.set_default_timeout(20000)
            if su.login(page, who):
                return True
        except Exception as exc:
            print("[login]", type(exc).__name__, str(exc)[:120], flush=True)
        page.wait_for_timeout(2000)
    return False


def limited(page):
    txt = " ".join([su.body_text(page, 3500)] + su.err_texts(page))
    return ("Слишком много объявлений" in txt or
            ("Слишком много" in txt and "час" in txt))


def wait_limit(page, reason):
    secs = min(20, max(0, int(left() - 10)))
    print("[limit]", reason, "пауза", secs, "с", flush=True)
    if secs > 0:
        page.wait_for_timeout(secs * 1000)


# ------------------------------------------------------------------ helpers --
def saved_search_cards(page):
    go(page, ACCOUNT + "?tab=searches", 500)
    return page.evaluate("""() => [...document.querySelectorAll('main .ss-card')].map(c => ({
        name:(c.querySelector('h3 a')||{}).getAttribute('title') ||
             (c.querySelector('h3 a')||{}).innerText || (c.innerText||'').split('\\n')[0],
        href:(c.querySelector('h3 a')||{}).getAttribute('href') || '',
        text:(c.innerText||'').replace(/\\s+/g,' ').slice(0,150)
    }))""")


def create_search(page, label, params, before_names):
    url = CATALOG + "&" + urlencode(params)
    try:
        if not go(page, url, 450):
            return {"label": label, "status": "NAV_FAIL", "url": url}
        toggle = page.locator("#filtersToggle")
        if toggle.count() and not page.locator("#filtersPanel").is_visible():
            js_click(page, "#filtersToggle")
            page.wait_for_timeout(250)
        if page.locator("#filtersForm button[type='submit']").count():
            js_click(page, "#filtersForm button[type='submit']")
            page.wait_for_timeout(650)
        btn = page.locator("#saveSearchBtn, .save-search-btn, button:has-text('Сохранить поиск')")
        if not btn.count():
            return {"label": label, "status": "NO_UI", "url": page.url}
        clicked = btn.first.evaluate("e => { e.click(); return e.outerHTML.slice(0,160); }")
        page.wait_for_timeout(1800)
        after = saved_search_cards(page)
        fresh = [c for c in after if c["name"] not in before_names]
        rec = {"label": label, "status": "CREATED" if fresh else "UNCERTAIN",
               "filter_url": url, "count_after": len(after),
               "created": fresh[:1], "clicked": clicked}
        if not fresh and len(after) > len(before_names):
            rec["status"] = "CREATED"
            rec["created"] = after[-1:]
        print("[search]", rec["status"], label, "->",
              (rec.get("created") or [{}])[0].get("name", ""), flush=True)
        return rec
    except Exception as exc:
        return {"label": label, "status": "ERROR",
                "reason": f"{type(exc).__name__}: {str(exc)[:180]}", "url": url}


def fill_lot(page, title, price):
    page.fill("#title", title)
    page.fill("#description", "История ретеста: тестовое состояние хорошее, самовывоз, Москва.")
    page.fill("#price", str(price))
    if su.has(page, "#category"):
        page.select_option("#category", index=1)
    if su.has(page, "#condition_label"):
        page.select_option("#condition_label", index=1)
    if su.has(page, "#city"):
        page.fill("#city", "Москва")
    if su.has(page, "#age_min"):
        page.fill("#age_min", "0")
    if su.has(page, "#age_max"):
        page.fill("#age_max", "3")
    if su.has(page, "#photos"):
        page.set_input_files("#photos", str(PHOTO))
        page.wait_for_timeout(250)


def publish(page, title, price):
    for attempt in range(8):
        if left() < 90:
            break
        if not go(page, FORM, 450):
            continue
        restart = page.locator("button:has-text('Начать заново')")
        if restart.count():
            js_click(page, "button:has-text('Начать заново')")
            page.wait_for_timeout(300)
        if not su.has(page, "#title"):
            if limited(page):
                wait_limit(page, "форма не открылась")
                continue
            return {"title": title, "status": "ERROR", "reason": "нет #title", "url": page.url}
        fill_lot(page, title, price)
        if page.locator("button.post-submit").count():
            js_click(page, "button.post-submit")
        else:
            js_click(page, "form button[type=submit]")
        page.wait_for_timeout(1500)
        if "/item/" in page.url:
            m = re.search(r"/item/(\d+)", page.url)
            return {"title": title, "url": page.url, "id": m.group(1) if m else "",
                    "status": "CREATED", "price": price}
        if limited(page):
            note(f"лимит публикаций при «{title}», попытка {attempt + 1}")
            wait_limit(page, title)
            continue
        return {"title": title, "status": "FAILED", "url": page.url,
                "reason": " ".join([su.body_text(page, 1500)] + su.err_texts(page))[-260:],
                "price": price}
    return {"title": title, "status": "RATE_LIMITED", "url": "", "price": price}


def history_state(page):
    go(page, ACCOUNT + "?tab=history", 550)
    return page.evaluate("""() => {
        const main = document.querySelector('main')||document.body;
        const txt = main.innerText;
        const m = txt.match(/История\\s*\\((\\d+)\\)/);
        return {count: m ? Number(m[1]) : -1,
                rows: document.querySelectorAll('main .manage-row').length,
                heading: txt.slice(0, 120).replace(/\\s+/g,' '),
                forward: [...main.querySelectorAll('a,button')].filter(e =>
                    /Вперед|Вперёд|next|page=/i.test((e.innerText||'')+' '+
                    (e.getAttribute('href')||'')+' '+(e.className||'')))
                    .map(e=>({text:(e.innerText||'').trim().slice(0,30),
                              href:e.getAttribute('href')||'',
                              cls:String(e.className||'').slice(0,60),
                              html:e.outerHTML.slice(0,280)}))};
    }""")


def promote_lot(page, kind, ident, title):
    url = f"{BASE}/promote.php?type={kind}&id={ident}"
    rec = {"type": kind, "id": ident, "title": title, "url": url}
    if not go(page, url, 500):
        rec.update(status="NAV_FAIL")
        return rec
    text = su.body_text(page, 2500)
    if "Тестовый режим оплаты" not in text:
        rec.update(status="NO_FORM", reason=text[-250:])
        return rec
    form = page.locator(f"form:has(input[name=kind][value='bump'])")
    if not form.count():
        rec.update(status="NO_BUMP_FORM")
        return rec
    rec["form_html"] = form.first.evaluate("(f) => f.outerHTML.slice(0,400)")
    form.first.locator("button[type=submit]").first.evaluate("e => e.click()")
    page.wait_for_timeout(1600)
    rec["after_submit_url"] = page.url
    rec["after_submit_text"] = su.body_text(page, 1600)[-500:]
    for label in ("Оплатить успешно", "Подтвердить", "Оплатить"):
        pay = page.locator(f"button:has-text('{label}'), a:has-text('{label}')")
        if pay.count():
            pay.first.evaluate("e => e.click()")
            page.wait_for_timeout(1800)
            break
    rec["final_url"] = page.url
    rec["final_text"] = su.body_text(page, 2200)[-600:]
    txt = rec["after_submit_text"] + " " + rec["final_text"]
    rec["status"] = ("PROMOTED" if re.search(
        r"поднят|включ|оплач|активн|готово|успешно", txt, re.I) else "UNCERTAIN")
    go(page, CATALOG, 500)
    cards = page.evaluate("""(t) => [...document.querySelectorAll('.card')].map(c=>({
        title:(c.querySelector('.card-title')||{}).innerText||'',
        href:(c.querySelector('.card-title a')||{}).getAttribute('href')||'',
        cls:c.className||'',
        promoted:/promo|boost|podnyat|is-pinned/i.test(c.outerHTML.slice(0,1200)),
        html:c.outerHTML.slice(0,260)
    })).filter(c => c.title.includes(t.slice(0,14)) || c.promoted).slice(0,8)""", title)
    rec["catalog_cards"] = cards
    rec["promoted_in_catalog"] = any(c["promoted"] for c in cards)
    return rec


def free_lot_state(page, url):
    go(page, url, 550)
    return page.evaluate("""() => {
        const main=document.querySelector('main')||document.body;
        const btns=[...main.querySelectorAll('button,a,input[type=submit]')]
            .filter(e=>e.getBoundingClientRect().width)
            .map(e=>({tag:e.tagName.toLowerCase(),text:(e.innerText||e.value||'').trim().slice(0,60),
                      href:e.getAttribute('href')||'',type:e.getAttribute('type')||'',
                      name:e.getAttribute('name')||'',value:e.getAttribute('value')||'',
                      cls:String(e.className||'').slice(0,60),
                      form_action:e.closest('form') ? e.closest('form').getAttribute('action') : '',
                      form_html:e.closest('form') ? e.closest('form').outerHTML.slice(0,450) : ''}))
            .filter(e=>/Заявк|Хочу купить|Купить|Отозвать|Написать|Снять с публикации/i.test(e.text))
            .slice(0,20);
        return {text:(main.innerText||'').slice(0,1800), buttons:btns};
    }""")


def seed_url():
    try:
        return json.loads((OUT / "seed_data.json").read_text(encoding="utf-8"))
    except Exception:
        return {}


# --------------------------------------------------------------------- main --
def main():
    DATA["notes"] = [n for n in DATA["notes"] if not str(n).startswith("fatal:")]
    save()
    p, browser = su.launch()
    try:
        seed = seed_url()
        # ----- 1. Сохранённые поиски -----
        mctx = browser.new_context(ignore_https_errors=True,
                                   viewport={"width": 1280, "height": 900})
        mp = mctx.new_page()
        mp.set_default_timeout(15000)
        print("masha login:", login_retry(mp, "masha"), flush=True)

        cards0 = saved_search_cards(mp)
        DATA["searches"]["before_count"] = len(cards0)
        done = DATA["searches"].get("created", [])
        before_names = {c["name"] for c in cards0}
        for rec in done:
            if rec.get("created"):
                before_names.add(rec["created"][0]["name"])
        combos = [
            ("Москва до 100 " + TS, {"city": "Москва", "price_max": "100", "type": "all"}),
            ("Санкт-Петербург " + TS, {"city": "Санкт-Петербург", "type": "all"}),
            ("Казань " + TS, {"city": "Казань", "type": "all"}),
            ("Коляски до 300 " + TS, {"category": "Коляски", "price_max": "300", "type": "all"}),
            ("Игрушки от 50 " + TS, {"category": "Игрушки", "price_min": "50", "type": "all"}),
            ("Размер 92 " + TS, {"size": "92", "type": "all"}),
            ("Москва размер 86 " + TS, {"city": "Москва", "size": "86", "type": "all"}),
            ("Новое до 150 " + TS, {"condition": "Новое с биркой", "price_max": "150", "type": "all"}),
            ("Хорошее Москва " + TS, {"condition": "Хорошее", "city": "Москва", "type": "all"}),
            ("Возраст 1-3 " + TS, {"age_min": "1", "age_max": "3", "type": "all"}),
            ("Цена 100-400 " + TS, {"price_min": "100", "price_max": "400", "type": "all"}),
        ]
        # сохраняем уже сделанные записи и добавляем только новые
        DATA["searches"]["created"] = [r for r in done if r.get("status") == "CREATED"]
        made = len(DATA["searches"]["created"])
        for label, params in combos:
            if made >= 10 or left() < 480:
                break
            rec = create_search(mp, label, params, before_names)
            DATA["searches"]["created"].append(rec)
            if rec.get("created"):
                before_names.add(rec["created"][0]["name"])
                made += 1
            save()
        final_cards = saved_search_cards(mp)
        DATA["searches"]["after_count"] = len(final_cards)
        DATA["searches"]["all"] = final_cards
        DATA["searches"]["pagination"] = mp.evaluate("""() => [...document.querySelectorAll(
            'main a,main button')].filter(e => /pagination|pager|page=|Вперед|Вперёд/i.test(
            (e.className||'')+' '+(e.getAttribute('href')||'')+' '+(e.innerText||'')))
            .map(e=>({text:(e.innerText||'').trim().slice(0,30),
                      href:e.getAttribute('href')||'',cls:String(e.className||'').slice(0,60)}))""")
        print("[searches]", DATA["searches"]["after_count"],
              "pager:", DATA["searches"]["pagination"], flush=True)
        save()

        # ----- 2. Публикация дешёвых лотов -----
        DATA["history"]["lots"] = []
        for i in range(1, 12):
            if left() < 420:
                note("не хватило времени на все публикации истории")
                break
            title = f"История ретест {TS} {i}"
            rec = publish(mp, title, 10 + i)
            DATA["history"]["lots"].append(rec)
            print(f"[lot {i}]", rec["status"], rec.get("url", ""), flush=True)
            save()

        # ----- 3. История просмотров >10 и кнопка «Вперед» -----
        state = history_state(mp)
        DATA["history"]["after_publish"] = state
        save()
        urls = []
        for lot in seed.get("lots", []):
            if lot.get("url"):
                urls.append(lot["url"])
        for free in seed.get("free_lots", []):
            if free.get("url"):
                urls.append(free["url"])
        urls += [f"{BASE}/item/{i}" for i in (15, 14, 13, 12, 11, 10, 9, 8, 7, 6)]
        urls += [r["url"] for r in DATA["history"]["lots"]
                 if r.get("status") == "CREATED" and r.get("url")]
        seen = set()
        for url in urls:
            if url in seen:
                continue
            seen.add(url)
            state = history_state(mp)
            if state["count"] >= 12 and state["forward"]:
                break
            if left() < 180:
                break
            go(mp, url, 300)
        state = history_state(mp)
        DATA["history"]["final"] = state
        DATA["history"]["entries"] = [
            {"title": r.get("title", ""), "url": r.get("url", "")}
            for r in DATA["history"]["lots"] if r.get("status") == "CREATED"]
        DATA["history"]["forward_url"] = (
            state["forward"][0].get("href") if state["forward"] else "")
        print("[history]", state["count"], "строк", state["rows"],
              "Вперед:", state["forward"][:2], flush=True)
        save()

        # ----- 4. Продвижение item/16 и auction/2 -----
        DATA["promoted"] = []
        title_item = (seed.get("lots") or [{}])[0].get("title", "Развивающий коврик ретест")
        title_auction = (seed.get("auctions") or [{}])[0].get("title", "Тест аукцион ретест")
        for kind, ident, title in (("item", "16", title_item),
                                   ("auction", "2", title_auction)):
            rec = promote_lot(mp, kind, ident, title)
            DATA["promoted"].append(rec)
            print("[promote]", kind, ident, rec["status"], rec.get("final_url", ""), flush=True)
            save()
        mctx.close()

        # ----- 5. Админка: 2-я страница -----
        actx = browser.new_context(ignore_https_errors=True,
                                   viewport={"width": 1280, "height": 900})
        ap = actx.new_page()
        ap.set_default_timeout(15000)
        print("admin login:", login_retry(ap, "admin"), flush=True)
        go(ap, ADMIN + "?tab=items", 600)
        pager = ap.evaluate("""() => [...document.querySelectorAll('main a.admin-pager-btn,main .pagination a,main a[href*='page=']')]
            .map(e=>({text:(e.innerText||'').trim(),href:e.getAttribute('href')||''}))""")
        DATA["admin_page2"]["pager"] = pager
        url2 = ""
        for e in pager:
            if "page=2" in e["href"]:
                url2 = e["href"] if e["href"].startswith("http") else BASE + "/" + e["href"].lstrip("/")
                break
        if not url2:
            url2 = ADMIN + "?tab=items&page=2"
        go(ap, url2, 600)
        cards = ap.evaluate("""() => [...document.querySelectorAll('main .admin-card,main article,main tr')].map(c=>({
            title:(c.querySelector('h3')||c).innerText.split('\\n')[0].trim(),
            href:(c.querySelector('a')||{}).getAttribute('href')||'',
            text:c.innerText.replace(/\\s+/g,' ').slice(0,140),
            html:c.outerHTML.slice(0,300)}))""")
        DATA["admin_page2"]["cards"] = cards
        target = None
        for needle in ("История ретест", "Развивающий коврик ретест", "Тест даром ретест", "ретест"):
            target = next((c for c in cards if needle.lower() in c["title"].lower()), None)
            if target:
                break
        if target:
            mid = re.search(r"id=(\d+)", target["href"])
            DATA["admin_page2"].update({
                "admin_url": url2, "url": url2,
                "id": mid.group(1) if mid else "",
                "title": target["title"],
                "lot_url": BASE + "/" + target["href"].lstrip("/") if target["href"] else "",
                "status": "FOUND",
            })
        else:
            DATA["admin_page2"].update({"admin_url": url2, "url": url2,
                                        "status": "NOT_FOUND_OUR_LOT"})
        print("[admin page2]", DATA["admin_page2"].get("status"),
              DATA["admin_page2"].get("title", ""), flush=True)
        save()

        go(ap, ADMIN + "?tab=sitereviews", 500)
        DATA["site_review"]["admin_counter_before"] = su.body_text(ap, 500)
        save()
        actx.close()

        # ----- 6. Отзыв о сайте (если форма доступна) -----
        rctx = browser.new_context(ignore_https_errors=True,
                                   viewport={"width": 1280, "height": 900})
        rp = rctx.new_page()
        rp.set_default_timeout(15000)
        login_retry(rp, "masha")
        go(rp, ACCOUNT + "?tab=reviews&sub=site", 600)
        text = su.body_text(rp, 1800)
        forms = rp.evaluate("""() => [...document.querySelectorAll('main form')]
            .map(f=>f.outerHTML.slice(0,900))""")
        DATA["site_review"]["masha_form"] = {
            "text": text, "forms": forms,
            "available": "Отзыв о площадке можно оставить после первой завершённой сделки" not in text,
        }
        if forms:
            try:
                if rp.locator("input[name=rating][value='5']").count():
                    rp.locator("input[name=rating][value='5']").first.evaluate("e=>e.click()")
                if rp.locator("textarea[name=text]").count():
                    rp.locator("textarea[name=text]").first.fill(
                        "Площадка понятная, оплата работает. Тест ретеста #95.")
                btn = rp.locator("form.form-card button[type=submit], main form button[type=submit]")
                if btn.count():
                    btn.first.evaluate("e=>e.click()")
                    rp.wait_for_timeout(1800)
                DATA["site_review"]["status"] = "SUBMITTED"
                DATA["site_review"]["after_text"] = su.body_text(rp, 900)
            except Exception as exc:
                DATA["site_review"]["status"] = "ERROR"
                DATA["site_review"]["reason"] = str(exc)[:200]
        else:
            DATA["site_review"]["status"] = "BLOCKED"
            DATA["site_review"]["reason"] = (
                "У masha нет завершённой сделки — форма отзыва о площадке не открывается. "
                "#95 в sweep_g5_admin.check095 всё равно жёстко BLOCKED.")
        note("отзыв о сайте: " + DATA["site_review"]["status"])
        save()
        rctx.close()

        # ----- 7. Бесплатный лот: отмена своей заявки anna -----
        nctx = browser.new_context(ignore_https_errors=True,
                                   viewport={"width": 1280, "height": 900})
        np = nctx.new_page()
        np.set_default_timeout(15000)
        print("anna login:", login_retry(np, "anna"), flush=True)
        free_url = (seed.get("free_lots") or [{}])[0].get(
            "url", BASE + "/item/17-test-darom-retest-20261125174416")
        before = free_lot_state(np, free_url)
        DATA["free_lot_buttons_before_cancel"] = before["buttons"]
        DATA["site_review"]["free_lot_before"] = before["text"][-700:]
        cancel = np.locator("button:has-text('Отозвать заявку'), text=Отменить заявку")
        if cancel.count():
            cancel.first.evaluate("e => e.click()")
            np.wait_for_timeout(900)
            note("anna отозвала свою тестовую заявку на item/17")
        else:
            note("активной заявки anna на item/17 не было")
        after = free_lot_state(np, free_url)
        DATA["free_lot_buttons"] = after["buttons"]
        DATA["site_review"]["free_lot_after"] = after["text"][-700:]
        note("кнопки item/17 после отмены: " +
             ", ".join(b["text"] for b in after["buttons"] if b["text"]))
        save()
        nctx.close()
    except Exception as exc:
        note(f"fatal: {type(exc).__name__}: {str(exc)[:400]}")
    finally:
        save()
        try:
            browser.close()
        finally:
            p.stop()
    print("ИТОГ:", RESULT, "время", int(time.monotonic() - START), "с", flush=True)


if __name__ == "__main__":
    main()
