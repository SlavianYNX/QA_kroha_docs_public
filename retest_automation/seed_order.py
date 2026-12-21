#!/usr/bin/env python3
"""Создать одну завершённую сделку anna → item/16(masha), чтобы разблокировать #95.

Только тестовые данные, созданные ранее. Не трогает чужие заказы.
"""
import json
import sys

from sweep_utils import CFG, OUT, body_text, goto, launch, login, shot

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ITEM_URL = "https://cu890693.tw1.ru/item/16-razvivayuschiy-kovrik-retest-20261125174416"
RESULT = OUT / "seed_order.json"


def ctx_user(browser, who):
    ctx = browser.new_context(viewport={"width": 1280, "height": 900},
                              ignore_https_errors=True)
    p = ctx.new_page()
    p.set_default_timeout(15000)
    ok = login(p, who)
    return ctx, p, ok


def click_first(page, pattern, timeout=4000):
    loc = page.locator(pattern).first
    if loc.count():
        loc.click(timeout=timeout)
        page.wait_for_timeout(900)
        return True
    return False


def main():
    out = {"steps": [], "notes": []}
    pw, br = launch()
    try:
        # ---------- покупатель anna: покупка и оплата ----------
        ctx_b, b, ok = ctx_user(br, "anna")
        out["buyer_login"] = bool(ok)
        goto(b, ITEM_URL, 900)
        out["item_url"] = b.url
        out["buy_button"] = b.evaluate("""() => [...document.querySelectorAll('button,a')]
            .filter(e => /Купить за|Купить/i.test(e.innerText||'') && e.getBoundingClientRect().width)
            .map(e => ({text:e.innerText.trim().slice(0,80), tag:e.tagName, cls:(e.className||'').toString().slice(0,60)}))""")
        if not click_first(b, "button:has-text('Купить за'), button:has-text('Купить'), a:has-text('Купить за')"):
            out["notes"].append("кнопка покупки не найдена")
            ctx_b.close()
            br.close(); pw.stop()
            RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
            return 1
        out["checkout_url"] = b.url
        out["checkout_text"] = body_text(b, 1200)[:600]
        click_first(b, "button:has-text('Перейти к оплате'), button:has-text('Оплатить'), button.checkout-submit")
        if "payment_mock" in b.url:
            out["mock_url"] = b.url
            click_first(b, "button:has-text('Оплатить успешно'), a:has-text('Оплатить успешно')")
        b.wait_for_timeout(1500)
        out["after_pay_url"] = b.url
        out["after_pay_text"] = body_text(b, 1200)[:600]
        out["shot_paid"] = shot(b, "seed_order_paid")

        order_url = b.url if "order.php" in b.url else ""
        if not order_url:
            goto(b, CFG["account_url"] + "?tab=purchases", 900)
            rows = b.evaluate("""() => [...document.querySelectorAll('a.order-row')]
                .map(a => ({t:(a.innerText||'').replace(/\\n/g,' | ').slice(0,140), h:a.getAttribute('href')}))""")
            out["purchase_rows"] = rows[:6]
            for r in rows:
                if "Развивающий коврик" in r["t"]:
                    order_url = CFG["base_url"].replace("index.php", "") + "/" + str(r["h"]).lstrip("/")
                    break
        out["order_url"] = order_url
        if order_url:
            goto(b, order_url, 900)
        out["order_text"] = body_text(b, 1600)[:800]
        out["order_buttons"] = b.evaluate("""() => [...document.querySelectorAll('button,a')]
            .filter(e => e.getBoundingClientRect().width && (e.innerText||'').trim())
            .map(e => (e.innerText||'').trim().slice(0,60)).slice(0,25)""")
        ctx_b.close()

        if not order_url:
            out["notes"].append("не удалось получить URL заказа")
            br.close(); pw.stop()
            RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
            return 1

        # ---------- продавец masha: отметить передачу ----------
        ctx_s, s, ok_s = ctx_user(br, "masha")
        out["seller_login"] = bool(ok_s)
        goto(s, order_url, 900)
        out["seller_order_text"] = body_text(s, 1400)[:700]
        hand = click_first(s, "button:has-text('передал'), button:has-text('Передал'), button:has-text('Отметить передачу')")
        out["seller_marked_transfer"] = hand
        out["seller_after_text"] = body_text(s, 1400)[:700]
        ctx_s.close()

        # ---------- покупатель anna: подтвердить получение ----------
        ctx_b2, b2, _ = ctx_user(br, "anna")
        goto(b2, order_url, 900)
        conf = click_first(b2, "button:has-text('Подтвердить получение'), button:has-text('Подтвердить')")
        if conf:
            click_first(b2, "button:has-text('Подтвердить'), button:has-text('Да')")
        out["buyer_confirmed"] = conf
        out["final_order_text"] = body_text(b2, 1600)[:800]
        out["shot_final"] = shot(b2, "seed_order_final")

        # ---------- проверка формы отзыва о площадке ----------
        goto(b2, CFG["account_url"] + "?tab=reviews&sub=site", 900)
        out["site_review_text"] = body_text(b2, 1800)[:900]
        out["site_review_form"] = b2.locator("form:has(textarea)").count()
        out["shot_review"] = shot(b2, "seed_order_review_form")
        ctx_b2.close()
    finally:
        br.close()
        pw.stop()

    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("итог:", order_url if "order_url" in locals() else "—")
    print("передача:", out.get("seller_marked_transfer"), "подтверждение:", out.get("buyer_confirmed"))
    print("форма отзыва:", out.get("site_review_form"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
