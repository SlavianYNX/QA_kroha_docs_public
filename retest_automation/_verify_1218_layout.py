#!/usr/bin/env python3
"""Перепроверка спорных версточных дефектов отчёта 17.12 с инъекцией длинной
строки в ПОЛЬЗОВАТЕЛЬСКИЙ текст, а не в служебный заголовок (18.12.2026).

Спор: разработчик утверждает, что в скриншотах g10 заменялись служебные
заголовки. Подтверждено для #12, #36, #59, #68, #70, #72, #75, #86 (и #61 —
фолбэк в cat-tile-name). Здесь каждый ID меряется на контентном элементе
(название лота в карточке/строке/форме) на 375×812 и 768×1024.

Использует MEASURE_JS/_judge из sweep_g10_layout (тот же критерий геометрии).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sweep_utils import CFG, goto, launch, login, shot  # noqa: E402
from sweep_g10_layout import MEASURE_JS, RESTORE_JS, _cfg_for, _judge  # noqa: E402

ORIGIN = CFG["base_url"].split("/index.php")[0]
ADMIN = ORIGIN + "/admin.php"
OUT = Path(__file__).parent / "results" / "recheck_layout_1218.json"
LONG = "А" * 110
VIEWPORTS = ((375, 812), (768, 1024))

# id -> список шагов: (who, url, click_text, case-поля)
ROW_TITLES = ["article.manage-row h3",
              "article.manage-row a[href*='item.php']:not(.btn)"]

CASES = {
    12: [dict(who="masha", url=CFG["account_url"] + "?tab=items",
              selectors=ROW_TITLES, actions=["Изменить"],
              require=["article.manage-row"],
              note="«Мои объявления» (tab=items): название в строке объявления")],
    36: [dict(who="admin", url=ADMIN + "?tab=items",
              selectors=["h3.ac-title", "[class*=ac-title]"],
              actions=["Одобрить", "Отклонить"],
              require=["h3.ac-title,[class*=ac-title]"],
              note="админка «Объявления»: название лота в карточке"),
         dict(who="admin", url=ADMIN + "?tab=auctions",
              selectors=["h3.ac-title", "[class*=ac-title]"],
              actions=["Одобрить", "Отклонить"],
              require=["h3.ac-title,[class*=ac-title]"],
              note="админка «Аукционы»: название лота в карточке")],
    59: [dict(who="anna", url="ORDER", click_text=None,
              selectors=["a.checkout-lot-title", "[class*=checkout-lot-title]"],
              actions=["Написать продавцу"],
              require=["section.order-page,.order-page"],
              note="страница оплаченного заказа: название лота")],
    68: [dict(who="anna", url=CFG["account_url"] + "?tab=reviews",
              click_text="Ожидают отзыва",
              selectors=ROW_TITLES, actions=[],
              require=["article.manage-row"],
              note="«Ожидают отзыва»: название в карточке")],
    70: [dict(who="masha", url=CFG["account_url"] + "?tab=history",
              selectors=ROW_TITLES, actions=["Открыть", "Смотреть"],
              require=["article.manage-row"],
              note="«История»: название vs кнопка «Открыть»")],
    72: [dict(who=u, url=CFG["account_url"] + "?tab=bids",
              selectors=ROW_TITLES + ["article.manage-row [class*=title]"],
              actions=[], require=["article.manage-row"],
              note="«Мои ставки»: название в карточке ставки")
         for u in ("anna", "buyer", "authorized", "masha")],
    75: [dict(who="anna", url=CFG["account_url"] + "?tab=reviews",
              click_text="Мои отзывы",
              selectors=[".review-topic", ".review-topic a[href*='item.php']"],
              actions=["Изменить"],
              require=["article.review-row"],
              note="«Мои отзывы»: название лота в теме отзыва")],
    86: [dict(who="anna", url=ORIGIN + "/edit_review.php?id=3",
              selectors=["form [class*=lot]", "form [class*=title]",
                         "form .review-topic", "form h3"],
              actions=["Сохранить", "Отменить"],
              require=["form"],
              note="форма «Изменить отзыв»: название лота")],
}

# #61: реальная блокировка недоступна без изменения данных — проверяем CSS
# контейнера сообщения об ошибке (перенос длинных слов).
CSS61 = {
    61: [dict(who=None, url=CFG["login_url"],
              selectors=[".error", ".error-message", ".notice", "[role=alert]"],
              actions=[], require=[],
              css_only=True,
              note="сообщение об ошибке входа: перенос длинных слов")],
}


def resolve_url(url, page):
    if url != "ORDER":
        return url
    goto(page, CFG["account_url"] + "?tab=purchases", 900)
    href = page.evaluate("""() => {
        const a = [...document.querySelectorAll('a[href]')].find(e =>
            /order\\.php/i.test(e.getAttribute('href') || ''));
        return a ? a.getAttribute('href') : ''; }""")
    if not href:
        return None
    return href if href.startswith("http") else ORIGIN + "/" + href.lstrip("/")


def run_case(num, steps, browser):
    results = []
    for step in steps:
        who, url = step["who"], step["url"]
        ctx = browser.new_context(viewport={"width": 375, "height": 812},
                                  ignore_https_errors=True)
        ctx.set_default_timeout(15000)
        page = ctx.new_page()
        try:
            if who and not login(page, who):
                results.append(("BLOCKED", f"вход {who!r} не удался", ""))
                continue
            real_url = resolve_url(url, page)
            if not real_url:
                results.append(("BLOCKED", "нет данных (страница не найдена)", ""))
                continue
            for w, h in VIEWPORTS:
                page.set_viewport_size({"width": w, "height": h})
                goto(page, real_url, 1000)
                if step.get("click_text"):
                    loc = page.locator(
                        f"a:has-text('{step['click_text']}'), "
                        f"button:has-text('{step['click_text']}')")
                    if loc.count():
                        try:
                            loc.first.click(timeout=3000)
                            page.wait_for_timeout(700)
                        except Exception:
                            pass
                # обязательные элементы
                blocked = None
                for sel in step.get("require", []):
                    n = 0
                    for s in sel.split(","):
                        try:
                            n += page.locator(s.strip()).count()
                        except Exception:
                            pass
                    if not n:
                        blocked = f"{w}x{h}: нет элементов {sel!r}"
                        break
                if blocked:
                    results.append(("BLOCKED", blocked, ""))
                    continue

                if step.get("css_only"):
                    css = page.evaluate("""(sels) => {
                        const out = [];
                        for (const sel of sels) {
                          const e = document.querySelector(sel);
                          if (!e) continue;
                          const cs = getComputedStyle(e);
                          out.push({sel, tag: e.tagName,
                            wrap: cs.overflowWrap, break: cs.wordBreak,
                            white: cs.whiteSpace,
                            w: e.getBoundingClientRect().width});
                        }
                        return out; }""", step["selectors"])
                    # эмуляция: подставляем длинную строку и меряем, переносится ли
                    m = page.evaluate("""(sels) => {
                        const els = sels.map(s => document.querySelector(s))
                                         .filter(Boolean);
                        if (!els.length) return {error: 'контейнер не найден'};
                        window.__g10_nodes = els.map(el =>
                            ({el, html: el.innerHTML}));
                        const e = els[0];
                        e.style.display = 'block';
                        e.textContent = 'А'.repeat(300);
                        const r = e.getBoundingClientRect();
                        const sw = e.scrollWidth, cw = e.clientWidth;
                        return {injected: els.length, sw, cw,
                                selfOverflow: sw > cw + 2,
                                outsideRight: r.right > innerWidth + 2,
                                rect: {x: Math.round(r.left),
                                       right: Math.round(r.right)},
                                css: getComputedStyle(e).overflowWrap};
                    }""", step["selectors"])
                    shot(page, f"recheck1218L_{num}_{w}")
                    page.evaluate(RESTORE_JS)
                    if m.get("error"):
                        results.append(("BLOCKED", f"{w}x{h}: {m['error']}", ""))
                    else:
                        fact = (f"{w}x{h}: контейнер сообщения "
                                f"overflowWrap={m.get('css')}, "
                                f"300 символов без пробелов: "
                                f"scrollWidth={m['sw']} clientWidth={m['cw']}, "
                                f"выход за окно={m.get('outsideRight')} "
                                f"[{step['note']}]")
                        v = "FAIL" if (m.get("selfOverflow") or
                                       m.get("outsideRight")) else "PASS"
                        results.append((v, fact, f"recheck1218L_{num}_{w}.png"))
                    continue

                cfg = _cfg_for({**{k: step[k] for k in
                                   ("selectors", "actions", "note")},
                                "mode": "inject", "maxTargets": 2,
                                "long": LONG}, num)
                m = page.evaluate(MEASURE_JS, cfg)
                shot(page, f"recheck1218L_{num}_{w}")
                page.evaluate(RESTORE_JS)
                v, fact = _judge(m, cfg, (w, h))
                results.append((v, f"{fact} [{step['note']}]",
                                f"recheck1218L_{num}_{w}.png"))
                print(f"  #{num} {who} {w}x{h}: {v} — {fact[:150]}")
        except Exception as e:
            results.append(("BLOCKED", f"ошибка: {str(e)[:180]}", ""))
        finally:
            ctx.close()
    return results


def aggregate(results):
    vs = [r[0] for r in results]
    if "FAIL" in vs:
        v = "FAIL"
    elif "PASS" in vs:
        v = "PASS"
    else:
        v = "BLOCKED"
    fact = " || ".join(r[1] for r in results)
    shots = ", ".join(dict.fromkeys(r[2] for r in results if r[2]))
    return v, fact, shots


p, browser = launch()
out = {}
try:
    all_cases = {**CASES, **CSS61}
    for num in sorted(all_cases):
        print(f"== #{num}")
        results = run_case(num, all_cases[num], browser)
        v, fact, shots = aggregate(results)
        out[str(num)] = {"verdict": v, "fact": fact[:3000], "shot": shots,
                         "details": [{"verdict": a, "fact": b} for a, b, _ in results]}
        print(f"== #{num} -> {v}")
finally:
    browser.close()
    p.stop()

OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print("->", OUT)
for k in sorted(out, key=int):
    print(f"#{k}: {out[k]['verdict']} — {out[k]['fact'][:160]}")
