#!/usr/bin/env python3
"""#113: два скриншота одного объявления — «Продано» и недоступная страница.

Заказчик просит: скриншот объявления со статусом «Продано» и скриншот
сообщения о недоступности после перехода — для одного и того же лота.
После проверки лот восстанавливается в active (как в check_113).
"""
import json
import re
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_utils import CFG, body_text, goto, launch  # noqa: E402
import sweep_g13_account as g13  # noqa: E402

OUT = Path(__file__).resolve().parent / "results" / "evidence_1212"


def banner(page, lines):
    page.evaluate("""(lines) => {
        let b = document.getElementById('qa-ev-banner');
        if (!b) {
            b = document.createElement('div');
            b.id = 'qa-ev-banner';
            b.style.cssText = 'position:fixed;left:8px;top:8px;'
                + 'z-index:2147483647;background:rgba(0,0,0,.88);color:#fff;'
                + 'font:13px/1.5 monospace;padding:10px 14px;border-radius:8px;'
                + 'max-width:94vw;white-space:pre-wrap;pointer-events:none;';
            document.body.appendChild(b);
        }
        b.textContent = lines.join('\\n');
    }""", lines)


def main():
    p, b = launch()
    log = {}
    try:
        ctx = b.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(45000)
        if not g13._as(page, "qa_order_seller"):
            print("нет входа под qa_order_seller")
            return
        rows = g13._real(g13._db(
            "SELECT id, title, status FROM items WHERE user_id=36 "
            "AND is_giveaway=1 AND status='active' ORDER BY id LIMIT 1"))
        if not rows:
            print("нет активного giveaway-лота у qa_order_seller")
            return
        item_id, title = None, ""
        for r in rows:
            for x in g13._svc(r):
                if x.isdigit() and item_id is None:
                    item_id = x
                elif x and not x.isdigit() and len(x) > 2 and " " not in x:
                    title = x
        if item_id is None:
            print("не разобрана строка лота:", rows)
            return
        # заголовок достаём отдельно — надёжнее
        t = g13._real(g13._db(
            f"SELECT title FROM items WHERE id={item_id}"))
        for r in t:
            for x in g13._svc(r):
                if x and len(x) > 2:
                    title = x
        intents = g13._real(g13._db(
            f"SELECT id, status FROM purchase_intents WHERE item_id={item_id}"))
        intents_n = len(intents)
        print(f"лот {item_id} «{title}», заявок: {intents_n}")

        ts = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
        # 1) «Мои объявления»: клик «Продано»
        goto(page, CFG["account_url"] + "?tab=items", 1500)
        row = g13._find_row(page, item_id)
        if not row.get("found"):
            print("строка лота не найдена в «Мои объявления»")
            return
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
                    const btn = [...r.querySelectorAll('button,a')].find(x =>
                        /^продано$/i.test((x.innerText||'').trim()));
                    if (btn) { btn.click(); return 'clicked'; }
                    return 'no sold';
                }
            }
            return 'row not found';
        }""", str(item_id))
        page.wait_for_timeout(1500)
        modal = page.evaluate("""() => {
            const m = [...document.querySelectorAll(
                '.modal,.dialog,[role=dialog],[class*=popup]')]
                .find(e => e.offsetParent !== null
                       && /заявк|продать|подтверд/i.test(e.innerText||''));
            if (!m) return null;
            const opt = m.querySelector('input[type=radio], li, [class*=option]');
            if (opt) opt.click();
            const ok = [...m.querySelectorAll('button,a')].find(x =>
                /продать|подтвердить|выбрать|готово/i.test((x.innerText||'').trim()));
            if (ok) ok.click();
            return (m.innerText||'').slice(0,120).replace(/\\n/g,' | ');
        }""")
        page.wait_for_timeout(2500)
        after = g13._db(
            f"SELECT status FROM items WHERE id={item_id}")
        sold = any(isinstance(x, str) and x == "sold"
                   for r in after for x in r)
        ts1 = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
        banner(page, [
            f"Дефект #113, шаг 1: лот id={item_id} «{title}»",
            f"заявок на лот: {intents_n}; модалка: {bool(modal)}",
            f"статус после «Продано»: {'sold' if sold else after}",
            f"дата/время: {ts1}",
        ])
        page.wait_for_timeout(400)
        page.screenshot(path=str(OUT / "ev_113_sold.png"))
        print("sold:", sold, "clicked:", clicked)

        # 2) переход на страницу объявления
        bad = []
        def on_resp(r):
            try:
                if r.status >= 400:
                    bad.append((r.status, r.url[:90]))
            except Exception:  # noqa: BLE001
                pass
        page.on("response", on_resp)
        item_url = (CFG["base_url"].rsplit("/", 1)[0]
                    + f"/item.php?id={item_id}")
        http_status = None
        for i in range(4):
            try:
                resp = page.goto(item_url, wait_until="domcontentloaded",
                                 timeout=30000)
                http_status = resp.status if resp else None
                break
            except Exception as exc:  # noqa: BLE001
                print("goto retry", i, str(exc)[:60])
                page.wait_for_timeout(4000)
        page.wait_for_timeout(1200)
        body = body_text(page, 4000)
        snippet = re.sub(r"\s+", " ", body)[:220]
        ts2 = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
        banner(page, [
            f"Дефект #113, шаг 2: переход на объявление id={item_id}",
            f"URL: {item_url}",
            f"HTTP: {http_status}; ответы >=400: {bad[:3]}",
            f"текст страницы: {snippet}",
            f"дата/время: {ts2}",
        ])
        page.wait_for_timeout(400)
        page.screenshot(path=str(OUT / "ev_113_unavailable.png"))
        page.remove_listener("response", on_resp)
        print("HTTP:", http_status, "bad:", bad[:3])

        # 3) восстановление лота и заявок
        g13._write(
            f"UPDATE items SET status='active', buyer_id=NULL, sold_at=NULL, "
            f"confirmed_at=NULL WHERE id={item_id}")
        for r in intents:
            iid, st = None, None
            for x in g13._svc(r):
                if x.isdigit() and iid is None:
                    iid = x
                elif re.fullmatch(
                        r"pending|accepted|rejected|cancelled|closed|confirmed",
                        x):
                    st = x
            if iid and st == "pending":
                g13._write(
                    f"UPDATE purchase_intents SET status='pending' WHERE id={iid}")
        check = g13._db(f"SELECT status FROM items WHERE id={item_id}")
        print("восстановлено:", check)

        log = {"item_id": item_id, "title": title, "intents": intents_n,
               "clicked": clicked, "sold": sold, "http_status": http_status,
               "bad": bad[:3], "body": snippet, "restored": str(check),
               "date": ts, "at_sold": ts1, "at_unavailable": ts2}
        (OUT / "ev_113.json").write_text(
            json.dumps(log, ensure_ascii=False, indent=1), encoding="utf-8")
        ctx.close()
    finally:
        b.close()
        p.stop()


if __name__ == "__main__":
    main()
