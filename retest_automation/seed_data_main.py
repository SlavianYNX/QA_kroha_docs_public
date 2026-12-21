#!/usr/bin/env python3
"""Минимальное наполнение стенда через UI + results/seed_data.json."""
import json
import os
import re
import sys
import time
from pathlib import Path

from PIL import Image

import sweep_utils as su

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

OUT = su.OUT
RESULT = OUT / "seed_data.json"
TS = time.strftime("%Y%m%d%H%M%S")
BASE = su.CFG["base_url"].split("index.php")[0].rstrip("/")
FORM = su.CFG["base_url"].replace("index.php", "post_form.php") + "?fragment=1"
DESC = "Тестовое состояние хорошее, самовывоз, Москва. Создано для ретеста."

DATA = {
    "lots": [], "auctions": [], "free_lots": [], "searches": [],
    "messages": [], "complaints": [], "orders": [],
    "delete65": {}, "notes": [],
}


def save():
    RESULT.write_text(json.dumps(DATA, ensure_ascii=False, indent=2),
                      encoding="utf-8")
    print("[json]", RESULT, flush=True)


def note(text):
    DATA["notes"].append(text)
    print("[note]", text[:200], flush=True)


def watch(page, box):
    def on_response(r):
        if r.request.method != "GET":
            box.setdefault("responses", []).append(
                {"status": r.status, "url": r.url[:180],
                 "method": r.request.method})
    page.on("response", on_response)


def visible_errors(page):
    return su.err_texts(page)


def limited(page):
    txt = " ".join([su.body_text(page, 3000)] + visible_errors(page))
    return "Слишком много объявлений" in txt or "Слишком много регистраций" in txt


def photo():
    path = Path(os.environ.get("TEMP") or "D:/temp") / "seed_data_photo.jpg"
    Image.new("RGB", (320, 240), (110, 160, 200)).save(path, "JPEG")
    return path


def item_id(url):
    m = re.search(r"/item/(\d+)", url)
    return m.group(1) if m else ""


def fill_common(page, title, price, photo_path, kind="advert"):
    page.fill("#title", title)
    page.fill("#description", DESC)
    if kind == "auction":
        page.fill("#start_price", str(price))
        if su.has(page, "#bin_price"):
            page.fill("#bin_price", str(price * 3))
        if su.has(page, "#duration"):
            page.select_option("#duration", index=1)
    elif su.has(page, "#price"):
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
    if photo_path and su.has(page, "#photos"):
        page.set_input_files("#photos", str(photo_path))
        page.wait_for_timeout(350)


def publish_advert(page, title, price, photo_path, attempts=2):
    box = {}
    watch(page, box)
    for attempt in range(attempts):
        su.goto(page, FORM, 600)
        restart = page.locator("button:has-text('Начать заново')")
        if restart.count():
            restart.first.click(timeout=3000)
            page.wait_for_timeout(400)
        if not su.has(page, "#title"):
            return {"title": title, "url": "", "status": "ERROR",
                    "reason": "форма #title не открылась", "post_status": None}
        fill_common(page, title, price, photo_path)
        page.click("button.post-submit")
        page.wait_for_timeout(1800)
        txt = " ".join([su.body_text(page, 3000)] + visible_errors(page))
        url = page.url
        if "/item/" in url:
            return {"title": title, "url": url, "id": item_id(url),
                    "status": "CREATED", "post_status": box.get("responses", [])[-1]["status"] if box.get("responses") else None,
                    "price": price}
        if limited(page):
            note(f"лимит публикаций при «{title}» (попытка {attempt + 1})")
            if attempt + 1 < attempts:
                page.wait_for_timeout(2500)
                continue
            return {"title": title, "url": "", "status": "RATE_LIMITED",
                    "reason": txt[:300],
                    "post_status": box.get("responses", [])[-1]["status"] if box.get("responses") else None,
                    "price": price}
        return {"title": title, "url": "", "status": "FAILED",
                "reason": txt[:300], "post_status": box.get("responses", [])[-1]["status"] if box.get("responses") else None,
                "price": price}
    return {"title": title, "url": "", "status": "FAILED", "reason": "исчерпаны попытки"}


def publish_auction(page, title, photo_path):
    box = {}
    watch(page, box)
    su.goto(page, su.CFG["base_url"], 500)
    page.click("a.nav-cta")
    page.wait_for_timeout(450)
    card = page.locator(".post-kind-card:has-text('Аукцион')")
    if card.count():
        card.first.click()
    page.wait_for_timeout(650)
    if not su.has(page, "#start_price"):
        return {"title": title, "url": "", "status": "FAILED",
                "reason": "форма аукциона не открылась", "post_status": None}
    fill_common(page, title, 500, photo_path, kind="auction")
    had_city = su.has(page, "#city")
    page.click("button.post-submit")
    page.wait_for_timeout(1900)
    txt = " ".join([su.body_text(page, 3000)] + visible_errors(page))
    if "/item/" in page.url:
        return {"title": title, "url": page.url, "id": item_id(page.url),
                "status": "CREATED", "city_field": had_city,
                "post_status": box.get("responses", [])[-1]["status"] if box.get("responses") else None,
                "start_price": 500}
    if limited(page):
        note(f"лимит публикаций при аукционе «{title}»")
        return {"title": title, "url": "", "status": "RATE_LIMITED",
                "reason": txt[:300],
                "post_status": box.get("responses", [])[-1]["status"] if box.get("responses") else None}
    return {"title": title, "url": "", "status": "FAILED", "reason": txt[:300],
            "city_field": had_city,
            "post_status": box.get("responses", [])[-1]["status"] if box.get("responses") else None}


def delete_own_lot(page, rec):
    """Удаление своего тестового лота через кабинет (#65)."""
    box = {}
    watch(page, box)
    title = rec.get("title", "")
    out = {"title": title, "lot_url": rec.get("url", ""), "status": "NOT_FOUND"}
    if rec.get("url"):
        su.goto(page, rec["url"], 500)
        info = page.evaluate("""() => [...document.querySelectorAll('main button,main a')]
            .filter(e => /удалить|hide|delete|скрыть/i.test((e.innerText||'')
                + ' ' + (e.className||'') + ' ' + (e.getAttribute('href')||'')))
            .map(e => ({text:(e.innerText||'').trim().slice(0,60),
                        cls:String(e.className||'').slice(0,60),
                        href:e.getAttribute('href')||'', tag:e.tagName.toLowerCase()}))
            .slice(0,20)""")
        out["item_controls"] = info
    su.goto(page, su.CFG["account_url"] + "?tab=items", 700)
    title_found = title in su.body_text(page, 8000)
    out["found_in_account"] = title_found
    row = page.evaluate("""(t) => {
        const leaf = [...document.querySelectorAll('main *')].find(e =>
            !e.children.length && (e.innerText||'').includes(t));
        if (!leaf) return null;
        let el = leaf;
        for (let i = 0; i < 6 && el && el !== document.body; i++) {
            if (el.querySelectorAll('button,a').length) break;
            el = el.parentElement;
        }
        if (!el || el === document.body) return null;
        return {text: el.innerText.slice(0,300),
                controls: [...el.querySelectorAll('button,a')].map(e => ({
                    text:(e.innerText||'').trim().slice(0,60),
                    cls:String(e.className||'').slice(0,60),
                    href:e.getAttribute('href')||'',
                    type:e.getAttribute('type')||'',
                    tag:e.tagName.toLowerCase()}))};
    }""", title)
    out["account_row"] = row
    candidates = []
    if row:
        candidates = [c for c in row["controls"]
                      if re.search(r"удал|delete|скрыт|hide", (c["text"] + " " + c["cls"] + " " + c["href"]), re.I)]
    if candidates:
        c = candidates[0]
        try:
            def on_dialog(d):
                try:
                    d.accept()
                except Exception:
                    pass
            page.on("dialog", on_dialog)
            sel = f"main a[href='{c['href']}']" if c["href"] else f"main button:has-text('{c['text'][:20]}')"
            page.locator(sel).first.click(force=True, timeout=4000)
            page.wait_for_timeout(1200)
            page.remove_listener("dialog", on_dialog)
            out["clicked"] = c
            out["http_status"] = box["responses"][-1]["status"] if box.get("responses") else None
            out["responses"] = box.get("responses", [])[-5:]
            su.goto(page, su.CFG["account_url"] + "?tab=items", 500)
            out["still_present"] = title in su.body_text(page, 8000)
            out["status"] = "DELETED" if not out["still_present"] else "STILL_PRESENT"
        except Exception as exc:
            out["status"] = "ERROR"
            out["reason"] = str(exc)[:300]
    else:
        out["status"] = "NO_DELETE_UI"
        out["reason"] = "в кабинете нет кнопки удаления своего лота"
    return out


def save_search(page, label, filter_fn):
    box = {}
    watch(page, box)
    su.goto(page, su.CFG["catalog_url"], 600)
    try:
        toggle = page.locator("#filtersToggle")
        if toggle.count() and toggle.first.is_visible():
            toggle.first.click(timeout=3000)
            page.wait_for_timeout(300)
        filter_fn(page)
        apply = page.locator("#filtersForm button[type='submit']")
        if apply.count():
            apply.first.click(timeout=3000)
            page.wait_for_timeout(700)
        btn = page.locator("#saveSearchBtn, .save-search-btn, button:has-text('Сохранить поиск')")
        if not btn.count():
            return {"label": label, "status": "NO_UI", "url": page.url,
                    "reason": "кнопки «Сохранить поиск» нет"}
        btn.first.click(force=True, timeout=4000)
        page.wait_for_timeout(900)
        txt = " ".join([su.body_text(page, 2000)] + visible_errors(page))
        http = box["responses"][-1]["status"] if box.get("responses") else None
        su.goto(page, su.CFG["account_url"] + "?tab=searches", 600)
        found = label in su.body_text(page, 5000)
        return {"label": label, "status": "CREATED" if found else "UNCERTAIN",
                "url_after_apply": page.url, "http_status": http,
                "found_in_account": found, "text": txt[:220]}
    except Exception as exc:
        return {"label": label, "status": "ERROR", "reason": str(exc)[:300]}


def send_messages(page, lot_url, texts):
    box = {}
    watch(page, box)
    out = []
    try:
        su.goto(page, lot_url, 600)
        link = page.locator("a:has-text('Написать продавцу'), a[href*='message.php']")
        if not link.count():
            return [{"status": "NO_UI", "reason": "на лоте нет кнопки «Написать продавцу»"}]
        href = link.first.get_attribute("href") or ""
        dialog_url = href if href.startswith("http") else BASE + "/" + href.lstrip("/")
        su.goto(page, dialog_url, 700)
        for text in texts:
            if not su.has(page, "#msgText"):
                out.append({"status": "NO_UI", "text": text,
                            "reason": "нет поля #msgText", "dialog_url": dialog_url})
                break
            page.fill("#msgText", text)
            page.locator("button.chat-send, form button[type='submit']").first.click(timeout=4000)
            page.wait_for_timeout(1000)
            http = box["responses"][-1]["status"] if box.get("responses") else None
            out.append({"status": "SENT" if text[:20] in su.body_text(page, 6000) else "UNCERTAIN",
                        "text": text, "dialog_url": dialog_url, "http_status": http})
        out.append({"dialog_url": dialog_url,
                    "visible": su.body_text(page, 3000)[:500]})
    except Exception as exc:
        out.append({"status": "ERROR", "reason": str(exc)[:300]})
    return out


def complain(page, lot_url):
    box = {}
    watch(page, box)
    title = "Тест жалобы ретест " + TS
    text = ("Тестовая жалоба для ретеста раздела «Жалобы»: лот создан специально "
            "для проверки модерации, описание не соответствует правилам площадки. " * 2)
    try:
        su.goto(page, lot_url, 600)
        btn = page.locator("button.btn-report, button:has-text('Пожаловаться')")
        if not btn.count():
            return {"status": "NO_UI", "reason": "кнопки «Пожаловаться» нет"}
        btn.first.click(timeout=4000)
        page.wait_for_timeout(450)
        sel = page.locator("select[name=reason]")
        if sel.count():
            sel.first.select_option(index=1)
        ta = page.locator("textarea[name=comment]")
        if not ta.count():
            return {"status": "NO_UI", "reason": "нет поля комментария жалобы"}
        ta.first.fill(text)
        page.locator("button:has-text('Отправить жалобу')").first.click(timeout=4000)
        page.wait_for_timeout(1000)
        http = box["responses"][-1]["status"] if box.get("responses") else None
        body = su.body_text(page, 4000)
        return {"status": "SENT" if ("жалоб" in body.lower() and "Минимум" not in body) else "UNCERTAIN",
                "title": title, "lot_url": lot_url, "reason": "Спам",
                "comment": text[:220], "http_status": http,
                "text": body[-500:]}
    except Exception as exc:
        return {"status": "ERROR", "reason": str(exc)[:300], "lot_url": lot_url}


def main():
    save()
    pic = photo()
    p, browser = su.launch()
    try:
        # ---------------- Masha: лоты ----------------
        mctx = browser.new_context(ignore_https_errors=True,
                                   viewport={"width": 1280, "height": 900})
        mp = mctx.new_page()
        mp.set_default_timeout(12000)
        print("masha login:", su.login(mp, "masha"), flush=True)

        specs = [
            ("lots", f"Развивающий коврик ретест {TS}", 500),
            ("free_lots", f"Тест даром ретест {TS}", 0),
            ("delete65", f"Удалить тест 65 {TS}", 350),
        ]
        created = {}
        for key, title, price in specs:
            rec = publish_advert(mp, title, price, pic)
            created[key] = rec
            if key == "delete65":
                DATA["delete65"] = rec
            else:
                DATA[key].append(rec)
            print(f"[lot {key}] {rec['status']} {rec.get('url','')}", flush=True)
            save()

        auction = publish_auction(mp, f"Тест аукцион ретест {TS}", pic)
        DATA["auctions"].append(auction)
        print("[auction]", auction["status"], auction.get("url", ""), flush=True)
        save()

        # ---------------- Masha: сохранённые поиски ----------------
        filters = [
            ("Москва " + TS, lambda pg: pg.fill("#f-city", "Москва") if su.has(pg, "#f-city") else None),
            ("Коляски " + TS, lambda pg: pg.select_option("#f-category", index=1) if su.has(pg, "#f-category") else pg.fill("#f-q", "Коляска") if su.has(pg, "#f-q") else None),
            ("До 1000 " + TS, lambda pg: pg.fill("#f-price-max", "1000") if su.has(pg, "#f-price-max") else pg.fill("#f-price-min", "1") if su.has(pg, "#f-price-min") else None),
        ]
        for label, fn in filters:
            rec = save_search(mp, label, fn)
            DATA["searches"].append(rec)
            print("[search]", rec["status"], label, flush=True)
            save()

        # ---------------- delete #65 ----------------
        if created["delete65"].get("url"):
            DATA["delete65"] = delete_own_lot(mp, created["delete65"])
            print("[delete65]", DATA["delete65"]["status"], flush=True)
            save()
        else:
            DATA["delete65"]["status"] = "SKIPPED_NO_LOT"
            note("лот для проверки #65 не опубликован — удаление не выполнялось")
            save()
        mctx.close()

        # ---------------- Anna: лоты, сообщения, жалоба ----------------
        actx = browser.new_context(ignore_https_errors=True,
                                   viewport={"width": 1280, "height": 900})
        ap = actx.new_page()
        ap.set_default_timeout(12000)
        print("anna login:", su.login(ap, "anna"), flush=True)
        for i in range(2):
            rec = publish_advert(ap, f"Анна сравнение ретест {TS}-{i + 1}", 600 + i * 50, pic)
            DATA["lots"].append(rec)
            print(f"[anna lot] {rec['status']} {rec.get('url','')}", flush=True)
            save()

        masha_lot = next((r for r in DATA["lots"]
                          if r.get("status") == "CREATED" and r.get("url")), None)
        if masha_lot:
            msgs = send_messages(ap, masha_lot["url"], [
                f"Здравствуйте! Уточните, пожалуйста, состояние лота. Тест {TS}",
                "Подскажите, возможна ли встреча в Москве?",
                "Спасибо, это проверка времени сообщений в переписке.",
            ])
            DATA["messages"] = msgs
            print("[messages]", [m.get("status") for m in msgs], flush=True)
            save()
            comp = complain(ap, masha_lot["url"])
            DATA["complaints"].append(comp)
            print("[complaint]", comp["status"], flush=True)
            save()
        else:
            note("нет опубликованного лота masha — диалог и жалоба не создавались")

        note("заказы/отзывы не создавались: по просьбе завершить 작업 в ближайшее время "
             "и избежать изменения статусов чужих сделок")
        actx.close()
    except Exception as exc:
        note(f"fatal: {type(exc).__name__}: {str(exc)[:400]}")
    finally:
        save()
        try:
            browser.close()
        finally:
            p.stop()
    print("ИТОГ:", RESULT, flush=True)


if __name__ == "__main__":
    main()
