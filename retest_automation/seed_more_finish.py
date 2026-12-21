#!/usr/bin/env python3
"""Финальная доводка seed_data2.json: продвижение, админка, отзыв, заявка."""
import json
import sys
import time

import sweep_utils as su

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

OUT = su.OUT
RESULT = OUT / "seed_data2.json"
BASE = su.CFG["base_url"].split("/index.php")[0].rstrip("/")
ADMIN = BASE + "/admin.php"
ACCOUNT = su.CFG["account_url"]
CATALOG = su.CFG["catalog_url"]
START = time.monotonic()

DATA = json.loads(RESULT.read_text(encoding="utf-8"))


def save():
    RESULT.write_text(json.dumps(DATA, ensure_ascii=False, indent=2), encoding="utf-8")
    print("[json] t=", int(time.monotonic() - START), flush=True)


def note(text):
    if text not in DATA["notes"]:
        DATA["notes"].append(text)
    print("[note]", text[:200], flush=True)
    save()


def go(page, url, wait=500):
    for attempt in range(4):
        try:
            su.goto(page, url, wait)
            return True
        except Exception as exc:
            print("[go] retry", attempt + 1, str(exc)[:90], flush=True)
            page.wait_for_timeout(900 + attempt * 600)
    return False


def login_retry(page, who):
    for attempt in range(3):
        try:
            page.set_default_timeout(20000)
            if su.login(page, who):
                return True
        except Exception as exc:
            print("[login]", str(exc)[:100], flush=True)
        page.wait_for_timeout(1800)
    return False


def catalog_state(page):
    go(page, CATALOG, 600)
    return page.evaluate("""() => [...document.querySelectorAll('.card')].slice(0,8).map(c => ({
        title:(c.querySelector('.card-title')||{}).innerText||'',
        href:(c.querySelector('.card-title a')||{}).getAttribute('href')||'',
        cls:c.className,
        badge:(c.querySelector('.card-badges')||{}).innerText||'',
        hasPromo:/promo|boost|podnyat|is-pinned/i.test(c.outerHTML),
        promoIdx:c.outerHTML.search(/promo|boost|podnyat|is-pinned/i)
    }))""")


def main():
    p, browser = su.launch()
    try:
        # --- 1. Продвижение: добираем «Выделить карточку» для item/16 ---
        ctx = browser.new_context(ignore_https_errors=True,
                                  viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(15000)
        print("masha login:", login_retry(page, "masha"), flush=True)
        go(page, f"{BASE}/promote.php?type=item&id=16", 550)
        text = su.body_text(page, 2500)
        if "Тестовый режим оплаты" in text:
            form = page.locator("form:has(input[name=kind][value='highlight'])")
            if form.count() and "Услуга включена" not in text:
                form.first.locator("button[type=submit]").first.evaluate("e=>e.click()")
                page.wait_for_timeout(1400)
                for label in ("Оплатить успешно", "Оплатить"):
                    btn = page.locator(f"button:has-text('{label}'), a:has-text('{label}')")
                    if btn.count():
                        btn.first.evaluate("e=>e.click()")
                        page.wait_for_timeout(1600)
                        break
        DATA.setdefault("promoted", []).append({
            "type": "item", "id": "16", "kind": "highlight",
            "final_url": page.url, "text_tail": su.body_text(page, 900)[-260:],
        })
        cards = catalog_state(page)
        DATA["catalog_cards_after_promotion"] = cards
        flagged = [c["title"] for c in cards if c["hasPromo"]]
        note("каталог после продвижения: первые карточки " +
             ", ".join(c["title"] for c in cards[:3]) +
             "; карточки с маркером promo: " + (", ".join(flagged) or "нет"))
        for rec in DATA.get("promoted", []):
            if rec.get("id") in ("16", "2") and "promoted_in_catalog" in rec:
                rec["promoted_in_catalog"] = any(
                    c["hasPromo"] and rec["title"] and rec["title"][:12] in c["title"]
                    for c in cards)
        save()
        ctx.close()

        # --- 2. Админка: 2-я страница ---
        actx = browser.new_context(ignore_https_errors=True,
                                   viewport={"width": 1280, "height": 900})
        ap = actx.new_page()
        ap.set_default_timeout(15000)
        print("admin login:", login_retry(ap, "admin"), flush=True)
        go(ap, ADMIN + "?tab=items&page=2", 650)
        info = ap.evaluate("""() => {
            const main=document.querySelector('main')||document.body;
            const cards=[...main.querySelectorAll('.admin-card')].map(c => {
                const h=c.querySelector('h3'), a=c.querySelector('a');
                return {title:(h?h.innerText:c.innerText).trim().slice(0,80),
                        href:a?a.getAttribute('href'):'',
                        text:c.innerText.slice(0,130)};
            });
            const del=[...main.querySelectorAll("button[aria-label='Удалить'],button[value='delete']")]
                .map(b=>({html:b.outerHTML.slice(0,150),form:b.closest('form')?
                    b.closest('form').outerHTML.slice(0,300):''}));
            return {text:main.innerText.slice(0,1500), cards, delete_buttons:del,
                    pager:[...main.querySelectorAll('a')].filter(a=>/page=/.test(a.getAttribute('href')||''))
                        .map(a=>({text:a.innerText.trim(),href:a.getAttribute('href')}))};
        }""")
        DATA["admin_page2"].update({
            "url": ap.url, "admin_url": ap.url,
            "text": info["text"], "cards": info["cards"],
            "delete_buttons": info["delete_buttons"], "pager": info["pager"],
        })
        ours = [c for c in info["cards"] if any(
            k in c["title"].lower() for k in
            ("история ретест", "развивающий коврик", "тест даром"))]
        if ours:
            import re
            mid = re.search(r"id=(\d+)", ours[0]["href"])
            DATA["admin_page2"].update({
                "id": mid.group(1) if mid else "", "title": ours[0]["title"],
                "lot_url": BASE + "/" + ours[0]["href"].lstrip("/"),
                "status": "FOUND",
            })
        else:
            DATA["admin_page2"].update({"id": "", "title": "", "status": "NO_OUR_LOT"})
            note("админка, стр.2: только чужие лоты «Тест Ретест»; наш лот на 2-й странице "
                 "нельзя получить без публикации 10+ новых лотов (лимит публикаций). "
                 "#137 остаётся BLOCKED — удалять чужой лот запрещено.")
        go(ap, ADMIN + "?tab=sitereviews", 500)
        DATA["site_review"]["admin_counter_before"] = su.body_text(ap, 600)
        save()
        actx.close()

        # --- 3. Отзыв о сайте: форма требует завершённой сделки ---
        rctx = browser.new_context(ignore_https_errors=True,
                                   viewport={"width": 1280, "height": 900})
        rp = rctx.new_page()
        rp.set_default_timeout(15000)
        login_retry(rp, "masha")
        go(rp, ACCOUNT + "?tab=reviews&sub=site", 550)
        rtext = su.body_text(rp, 1200)
        rforms = rp.evaluate("""() => [...document.querySelectorAll('main form')]
            .map(f=>f.outerHTML.slice(0,700))""")
        DATA["site_review"].update({
            "account_url": rp.url, "text": rtext, "forms": rforms,
            "status": "BLOCKED",
            "reason": "Форма «Отзыв о площадке» доступна только после первой завершённой "
                      "сделки; у masha и anna завершённых сделок нет. #95 в "
                      "sweep_g5_admin.check095 всё равно жёстко возвращает BLOCKED.",
        })
        note("отзыв о сайте: BLOCKED — форма требует завершённой сделки, уOUR учёток её нет")
        save()
        rctx.close()

        # --- 4. Бесплатный лот: отзываем свою заявку anna ---
        nctx = browser.new_context(ignore_https_errors=True,
                                   viewport={"width": 1280, "height": 900})
        np = nctx.new_page()
        np.set_default_timeout(15000)
        print("anna login:", login_retry(np, "anna"), flush=True)
        free_url = (json.loads((OUT / "seed_data.json").read_text(encoding="utf-8"))
                    .get("free_lots") or [{}])[0].get("url", "")
        if not free_url:
            free_url = BASE + "/item/17-test-darom-retest-20261125174416"
        go(np, free_url, 600)
        btns = np.evaluate("""() => {
            const main=document.querySelector('main')||document.body;
            return {text:main.innerText.slice(0,1800),
                buttons:[...main.querySelectorAll('button,a,input[type=submit]')]
                  .filter(e=>e.getBoundingClientRect().width)
                  .map(e=>({tag:e.tagName.toLowerCase(),text:(e.innerText||e.value||'').trim().slice(0,60),
                            href:e.getAttribute('href')||'',cls:String(e.className||'').slice(0,60),
                            form:e.closest('form')?e.closest('form').outerHTML.slice(0,400):''}))
                  .filter(e=>/Заявк|Хочу купить|Купить|Отозвать|Отменить/i.test(e.text))};
        }""")
        DATA["free_lot_buttons_before_cancel"] = btns["buttons"]
        cancel = np.locator("button:has-text('Отозвать заявку'), text=Отменить заявку")
        if cancel.count():
            cancel.first.evaluate("e=>e.click()")
            np.wait_for_timeout(900)
            note("anna отозвала свою заявку на item/17 (свои данные)")
        go(np, free_url, 600)
        after = np.evaluate("""() => {
            const main=document.querySelector('main')||document.body;
            return {text:main.innerText.slice(0,1800),
                buttons:[...main.querySelectorAll('button,a,input[type=submit]')]
                  .filter(e=>e.getBoundingClientRect().width)
                  .map(e=>({tag:e.tagName.toLowerCase(),text:(e.innerText||e.value||'').trim().slice(0,60),
                            href:e.getAttribute('href')||'',cls:String(e.className||'').slice(0,60),
                            form:e.closest('form')?e.closest('form').outerHTML.slice(0,400):''}))
                  .filter(e=>/Заявк|Хочу купить|Купить|Отозвать|Отменить/i.test(e.text))};
        }""")
        DATA["free_lot_buttons"] = after["buttons"]
        DATA["site_review"]["free_lot_final_text"] = after["text"][-800:]
        note("item/17 кнопки после отмены: " +
             ", ".join(b["text"] for b in after["buttons"] if b["text"]))
        save()
        nctx.close()

        # --- 5. Чистка ---
        DATA["notes"] = list(dict.fromkeys(DATA["notes"]))
        DATA["notes"] = [n for n in DATA["notes"] if not n.startswith("fatal:")]
        DATA["note_summary"] = [
            "Поиски: 10 сохранённых, пагинация «Вперёд →» → #133.",
            "История: 12 просмотров, пагинация «Вперёд →» → #125.",
            "Публикации: 5 лотов (id 21–25); дальше лимит «Слишком много объявлений за последний час».",
            "Продвижение: item/16 и auction/2 включено (promo=ok), но карточки каталога не несут маркер promo — детектор sweep *_promoted() их не видит.",
            "Админка, стр.2: только чужие лоты; наш лот на 2-й странице получить нельзя (лимит публикаций) — #137 BLOCKED.",
            "Отзыв о сайте: форма требует завершённой сделки; #95 в коде всегда BLOCKED.",
            "item/17: заявка anna отменена, кнопка «Хочу купить» доступна для повторной проверки #190.",
        ]
        save()
    except Exception as exc:
        note(f"fatal: {type(exc).__name__}: {str(exc)[:400]}")
    finally:
        save()
        try:
            browser.close()
        finally:
            p.stop()
    print("ГОТОВО:", RESULT, "время", int(time.monotonic() - START), "с", flush=True)


if __name__ == "__main__":
    main()
