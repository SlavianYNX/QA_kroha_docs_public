#!/usr/bin/env python3
"""Дозаполнение seed_data.json: аукцион, поиски, удаление #65, сообщения."""
import json
import re
import sys

import sweep_utils as su

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

OUT = su.OUT
RESULT = OUT / "seed_data.json"
BASE = su.CFG["base_url"].split("index.php")[0].rstrip("/")
DATA = json.loads(RESULT.read_text(encoding="utf-8"))


def save():
    RESULT.write_text(json.dumps(DATA, ensure_ascii=False, indent=2),
                      encoding="utf-8")
    print("[json]", RESULT, flush=True)


def watch(page, box):
    def cb(r):
        if r.request.method != "GET":
            box.setdefault("responses", []).append(
                {"status": r.status, "url": r.url[:160], "method": r.request.method})
    page.on("response", cb)


def absurl(href):
    if not href:
        return ""
    if href.startswith("http"):
        return href
    return BASE + ("" if href.startswith("/") else "/") + href


def fix_auction(page):
    rec = DATA["auctions"][0]
    su.goto(page, su.CFG["catalog_url"], 600)
    href = page.evaluate("""(t) => {
        const a = [...document.querySelectorAll('a')]
            .find(e => (e.innerText||'').trim() === t);
        return a ? a.getAttribute('href') : null;
    }""", rec["title"])
    if not href:
        href = page.evaluate("""(t) => {
            const a = [...document.querySelectorAll('a')]
                .find(e => (e.innerText||'').includes(t));
            return a ? a.getAttribute('href') : null;
        }""", rec["title"])
    if href:
        m = re.search(r"/auction/(\d+)", href)
        rec.update({"status": "CREATED", "url": absurl(href),
                    "id": m.group(1) if m else "",
                    "reason": "", "note": "опубликован через форму аукциона; поле #city в форме отсутствует, город взят из профиля"})
        print("[auction]", rec["url"], flush=True)
    else:
        rec["note"] = "лот виден в каталоге, но ссылка не найдена"
    save()


def fix_searches(page):
    su.goto(page, su.CFG["account_url"] + "?tab=searches", 600)
    rows = page.evaluate("""() => [...document.querySelectorAll('main a')]
        .filter(e => (e.innerText||'').trim() === 'Открыть')
        .map(e => {
            const box = e.closest('.saved-search, .search-card, li, tr, article, div.sr-item')
                        || e.parentElement.parentElement;
            const nameA = [...(box ? box.querySelectorAll('a') : [])]
                .find(a => (a.innerText||'').trim() !== 'Открыть');
            return {name: nameA ? nameA.innerText.trim().slice(0,80) : '',
                    href: e.getAttribute('href') || '',
                    text: (box ? box.innerText : '').replace(/\\s+/g,' ').slice(0,160)};
        })""")
    print("[search rows]", rows, flush=True)
    for rec in DATA["searches"]:
        key = ("Москва" if "Москва" in rec["label"] else
               "Коляски" if "Коляски" in rec["label"] else "цена")
        match = next((r for r in rows if key.lower() in (r["name"] + r["text"]).lower()), None)
        if match:
            rec.update({"status": "CREATED", "name": match["name"],
                        "url": absurl(match["href"]), "found_in_account": True})
        else:
            rec["status"] = "UNCERTAIN"
    DATA["notes"].append(f"в разделе «Поиски» найдено {len(rows)} сохранённых поиска")
    save()


def fix_delete(page):
    rec = DATA["delete65"]
    lot_id = re.search(r"id=(\d+)", rec.get("lot_url", "")) or re.search(r"/item/(\d+)", rec.get("lot_url", ""))
    lot_id = lot_id.group(1) if lot_id else "18"
    box = {}
    watch(page, box)
    su.goto(page, su.CFG["account_url"] + "?tab=items", 700)
    controls = page.evaluate("""(id) => {
        const art = document.querySelector('article.mng-card[data-item-id="' + id + '"]');
        if (!art) return [];
        return [...art.querySelectorAll('button,a,input[type=submit]')].map((e,i) => ({
            i, tag:e.tagName.toLowerCase(), text:(e.innerText||'').trim().slice(0,50),
            title:e.getAttribute('title')||'', aria:e.getAttribute('aria-label')||'',
            cls:String(e.className||'').slice(0,50), value:e.getAttribute('value')||'',
            href:e.getAttribute('href')||'', html:e.outerHTML.slice(0,180)
        }));
    }""", lot_id)
    rec["controls"] = controls
    cand = [c for c in controls if re.search(r"удал|delete|скрыт|hide",
            " ".join([c["text"], c["title"], c["aria"], c["cls"], c["value"], c["href"], c["html"]]), re.I)]
    rec["candidates"] = cand
    print("[delete candidates]", cand, flush=True)
    if not cand:
        rec.update({"status": "NO_DELETE_UI",
                    "reason": "в карточке своего лота нет кнопки удаления/скрытия"})
        save()
        return
    idx = cand[0]["i"]

    def on_dialog(d):
        try:
            d.accept()
        except Exception:
            pass
    page.on("dialog", on_dialog)
    clicked = page.evaluate("""([id, idx]) => {
        const art = document.querySelector('article.mng-card[data-item-id="' + id + '"]');
        const els = [...art.querySelectorAll('button,a,input[type=submit]')];
        const e = els[idx];
        if (!e) return null;
        e.click();
        return e.outerHTML.slice(0,250);
    }""", [lot_id, idx])
    page.wait_for_timeout(1400)
    page.remove_listener("dialog", on_dialog)
    rec["clicked"] = clicked
    rec["http_status"] = box["responses"][-1]["status"] if box.get("responses") else None
    rec["responses"] = box.get("responses", [])[-5:]
    txt = su.body_text(page, 4000)
    rec["page_text"] = txt[-400:]
    su.goto(page, su.CFG["account_url"] + "?tab=items", 700)
    still = rec["title"] in su.body_text(page, 8000)
    rec["still_present"] = still
    rec["status"] = "DELETED" if not still else "STILL_PRESENT"
    if still:
        rec["reason"] = "кнопка нажата, но лот остался в списке (см. page_text)"
    print("[delete]", rec["status"], "http", rec["http_status"], flush=True)
    save()


def fix_messages(page):
    masha_lot = next((r for r in DATA["lots"]
                      if r.get("status") == "CREATED" and r.get("url")), None)
    if not masha_lot:
        return
    dialog = absurl("message.php?to=21&item=" + masha_lot.get("id", "16"))
    texts = [
        f"Здравствуйте! Уточните, пожалуйста, состояние лота. Тест {su.CFG['accounts']['masha']['login']}",
        "Подскажите, возможна ли встреча в Москве?",
        "Спасибо, это проверка времени сообщений в переписке.",
    ]
    out = []
    for text in texts:
        box = {}
        watch(page, box)
        su.goto(page, dialog, 650)
        if not su.has(page, "#msgText"):
            out.append({"status": "NO_UI", "text": text, "dialog_url": dialog,
                        "reason": "нет поля #msgText"})
            continue
        page.fill("#msgText", text)
        send = page.locator("button.chat-send")
        if not send.count():
            out.append({"status": "NO_UI", "text": text, "dialog_url": dialog,
                        "reason": "нет кнопки button.chat-send"})
            continue
        send.first.click(timeout=4000)
        page.wait_for_timeout(1200)
        body = su.body_text(page, 8000)
        out.append({"status": "SENT" if text[:25] in body else "UNCERTAIN",
                    "text": text, "dialog_url": dialog,
                    "http_status": box["responses"][-1]["status"] if box.get("responses") else None,
                    "visible": text[:25] in body})
    su.goto(page, dialog, 600)
    final = su.body_text(page, 5000)
    out.append({"dialog_url": dialog, "final_text": final[-900:]})
    DATA["messages"] = out
    print("[messages]", [m.get("status") for m in out], flush=True)
    save()


def main():
    p, browser = su.launch()
    try:
        mctx = browser.new_context(ignore_https_errors=True)
        page = mctx.new_page()
        page.set_default_timeout(12000)
        print("masha login:", su.login(page, "masha"), flush=True)
        fix_auction(page)
        fix_searches(page)
        fix_delete(page)
        mctx.close()

        actx = browser.new_context(ignore_https_errors=True)
        ap = actx.new_page()
        ap.set_default_timeout(12000)
        print("anna login:", su.login(ap, "anna"), flush=True)
        fix_messages(ap)
        actx.close()
    except Exception as exc:
        DATA["notes"].append(f"fix fatal: {type(exc).__name__}: {str(exc)[:300]}")
        print("fatal:", str(exc)[:300], flush=True)
    finally:
        save()
        try:
            browser.close()
        finally:
            p.stop()


if __name__ == "__main__":
    main()
