#!/usr/bin/env python3
"""Перепроверка спорных версточных ID отчёта 17.12 (21.12.2026).

Инъекция длинной строки — ТОЛЬКО в КОНТЕНТНЫЙ элемент пользователя
(название лота, имя продавца, город, описание), без замены служебных
заголовков и родительских контейнеров с вложенными элементами.

Для каждого ID: 375×812 и 768×1024 (для #196 — ландшафт 812×375/667×375).
Критерии:
  FAIL — длинный текст рвёт геометрию: элемент не переносится (нет
         anywhere/break-word), self-overflow без ellipsis, выход за окно/
         контейнер, перекрытие кнопки, горизонтальный скролл документа;
  PASS — текст переносится (overflow-wrap:anywhere) или сокращается
         многоточием в своей области; кнопки/контейнеры на месте; скролла нет;
  BLOCKED — нужных данных/блока на стенде нет.

Результат: results/recheck_layout_1221.json + скриншоты
results/sweep/recheck1221_<id>_<vp>.png.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sweep_utils import CFG, launch, login, shot  # noqa: E402

ORIGIN = CFG["base_url"].split("/index.php")[0]
ADMIN = ORIGIN + "/admin.php"
DIALOG = ORIGIN + "/message.php?to=21&item=16"
OUT = Path(__file__).parent / "results" / "recheck_layout_1221.json"

LONG = "А" * 110
CITY = "ЖелезногорскКрасноярскогокрая" * 3  # 81 символ без пробелов

INJECT_JS = r"""(conf) => {
  const vis = e => { const r = e.getBoundingClientRect();
    return r.width > 1 && r.height > 1 && getComputedStyle(e).display !== 'none'; };
  const info = e => {
    const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
    return {tag: e.tagName.toLowerCase(), cls: (e.className || '').toString().slice(0, 60),
      text: (e.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 40),
      x: Math.round(r.left), y: Math.round(r.top),
      right: Math.round(r.right), bottom: Math.round(r.bottom),
      w: Math.round(r.width), h: Math.round(r.height),
      sw: e.scrollWidth, cw: e.clientWidth,
      ow: cs.overflowX, ws: cs.whiteSpace, wrap: cs.overflowWrap,
      wb: cs.wordBreak, toh: cs.textOverflow, disp: cs.display,
      ellipsis: cs.textOverflow === 'ellipsis' &&
                /hidden|clip/.test(cs.overflowX) && cs.whiteSpace === 'nowrap'};
  };
  const doc = () => ({sw: document.documentElement.scrollWidth,
                      cw: document.documentElement.clientWidth, vw: innerWidth});
  const before = {doc: doc(), observes: {}};
  const targets = [];
  for (const sel of conf.targets || []) {
    let els = [];
    try { els = [...document.querySelectorAll(sel)].filter(vis); } catch (e) {}
    els.slice(0, conf.perTarget || 1).forEach(el => targets.push({sel, el}));
  }
  before.targets = targets.map(t => Object.assign({sel: t.sel}, info(t.el)));
  const getObs = () => {
    const res = {};
    for (const sel of (conf.observes || [])) {
      let els = [];
      try { els = [...document.querySelectorAll(sel)].filter(vis); } catch (e) {}
      res[sel] = els.slice(0, conf.obsMax || 3).map(info);
    }
    return res;
  };
  before.observes = getObs();
  window.__v_nodes = [];
  targets.forEach(t => {
    window.__v_nodes.push({el: t.el, html: t.el.innerHTML});
    t.el.textContent = conf.long || 'А'.repeat(110);
  });
  const after = {doc: doc(), observes: getObs()};
  after.targets = targets.map(t => Object.assign({sel: t.sel}, info(t.el)));
  after.actions = [];
  for (const txt of (conf.actions || [])) {
    const a = [...document.querySelectorAll('button,a,summary,[role=button]')]
      .filter(vis).find(e => (((e.innerText || '') + ' ' +
        (e.getAttribute('aria-label') || '')).toLowerCase())
        .indexOf(txt.toLowerCase()) >= 0);
    if (a) after.actions.push(Object.assign({q: txt}, info(a)));
  }
  return {before, after, vw: innerWidth, vh: innerHeight,
          targets: targets.length};
}"""

RESTORE_JS = r"""() => {
  (window.__v_nodes || []).forEach(n => { try { n.el.innerHTML = n.html; } catch (e) {} });
  window.__v_nodes = [];
  return true;
}"""


def fmt(it):
    return (f"<{it['tag']}.{it['cls']}> «{it['text'][:24]}» x={it['x']}..{it['right']} "
            f"y={it['y']}..{it['bottom']} scroll={it['sw']}/{it['cw']} "
            f"wrap={it['wrap']} ov={it['ow']} ellipsis={int(it['ellipsis'])}")


def inside(inner, outer, tol=3):
    return (inner["x"] >= outer["x"] - tol and inner["right"] <= outer["right"] + tol
            and inner["y"] >= outer["y"] - tol and inner["bottom"] <= outer["bottom"] + tol)


def ctx_page(who=None, vp=(375, 812)):
    ctx = browser.new_context(viewport={"width": vp[0], "height": vp[1]},
                              ignore_https_errors=True)
    ctx.set_default_timeout(20000)
    pg = ctx.new_page()
    if who and not login(pg, who):
        raise RuntimeError(f"login failed: {who}")
    return ctx, pg


def prepare(pg, num):
    if num == 73:
        pg.goto(CFG["catalog_url"], wait_until="domcontentloaded", timeout=30000)
        pg.wait_for_timeout(900)
        pg.evaluate("""() => [...document.querySelectorAll('[data-compare-toggle]')]
          .slice(0, 4).forEach(b => {
            if (!b.classList.contains('is-active') &&
                b.getAttribute('aria-pressed') !== 'true') b.click(); })""")
        pg.wait_for_timeout(500)
        pg.goto(ORIGIN + "/compare.php", wait_until="domcontentloaded", timeout=30000)
    else:
        pg.goto(CASE_URL[num], wait_until="domcontentloaded", timeout=30000)
    pg.wait_for_timeout(1100)


def critical_issues(m):
    """Общие признаки поломки геометрии."""
    issues = []
    b, a = m["before"], m["after"]
    if m["targets"] == 0:
        return ["контентный элемент не найден"]
    delta = a["doc"]["sw"] - b["doc"]["sw"]
    if delta > 2 and a["doc"]["sw"] > a["doc"]["vw"] + 2:
        issues.append(f"горизонтальный скролл: {b['doc']['sw']} → {a['doc']['sw']} "
                      f"(окно {a['doc']['vw']})")
    for it in a["targets"]:
        if it["ellipsis"]:
            continue
        if it["disp"] == "inline":
            continue
        if it["sw"] > it["cw"] + 2 and "anywhere" not in (it["wrap"] or "") \
                and it["wb"] not in ("break-word", "break-all"):
            issues.append(f"не переносится: {fmt(it)}")
        if it["right"] > m["vw"] + 2:
            issues.append(f"выходит за окно справа: {fmt(it)}")
        if it["x"] < -2:
            issues.append(f"выходит за окно слева: {fmt(it)}")
    # наблюдаемые родители/строки: self-overflow без переноса/эллипсиса
    for sel, items in (a.get("observes") or {}).items():
        if sel in OBSERVE_SKIP.get(CURRENT, ()):
            continue
        for it in items:
            if it["ellipsis"]:
                continue
            if it["disp"] == "inline":
                continue
            if it["sw"] > it["cw"] + 2 and "anywhere" not in (it["wrap"] or "") \
                    and it["wb"] not in ("break-word", "break-all") \
                    and sel not in OBSERVE_NO_WRAP.get(CURRENT, ()):
                issues.append(f"родитель не переносится {sel}: {fmt(it)}")
            if it["right"] > m["vw"] + 2:
                issues.append(f"родитель за окном {sel}: {fmt(it)}")
    return issues


OBSERVE_SKIP = {}
OBSERVE_NO_WRAP = {}


def check_custom(num, m, vp):
    """Дополнительные/уточняющие проверки по смыслу дефекта."""
    a, b = m["after"], m["before"]
    vw = m["vw"]
    extra = []
    issues = critical_issues(m)
    obs = a.get("observes") or {}
    acts = a.get("actions") or []

    if num == 11:
        desc = [t for t in a["targets"] if "item-desc" in (t["cls"] or "")]
        title = [t for t in a["targets"] if "item-title" in (t["cls"] or "")]
        if desc:
            d = desc[0]
            extra.append(f"описание: {fmt(d)}")
            if d["sw"] > d["cw"] + 2:
                issues.append(f"описание не переносится: scrollWidth={d['sw']} > "
                              f"clientWidth={d['cw']}")
        if title:
            t = title[0]
            extra.append(f"название: {fmt(t)} (перенос работает)")

    if num == 12:
        card = (obs.get("article.mng-card") or [None])[0]
        title = a["targets"][0] if a["targets"] else None
        h3 = (obs.get("h3.mng-title") or [None])[0]
        if title and card and not inside(title, card):
            issues.append(f"название вне карточки: {fmt(title)} vs карточка {fmt(card)}")
        if h3 and h3["sw"] > h3["cw"] + 2:
            issues.append(f"h3.mng-title переполнен: {fmt(h3)}")
        if title:
            extra.append(f"название: {fmt(title)}; карточка {fmt(card)}")

    if num == 40:
        seller = a["targets"][0] if a["targets"] else None
        card = (obs.get("article.card") or [None])[0]
        cta = (obs.get(".card-cta") or [None])[0]
        if seller:
            extra.append(f"город: {fmt(seller)}")
        if cta and card and not inside(cta, card):
            issues.append(f"кнопка «Смотреть» вне карточки: {fmt(cta)} vs {fmt(card)}")
        if cta and (cta["right"] > vw + 2):
            issues.append(f"кнопка «Смотреть» за окном: {fmt(cta)}")
        if seller and card and not inside(seller, card):
            issues.append(f"город вне карточки: {fmt(seller)}")
        if cta:
            extra.append(f"кнопка: {fmt(cta)}")
        # для #40 важно, что город сокращается многоточием, а не толкает кнопку
        if seller and not seller["ellipsis"] and seller["sw"] > seller["cw"] + 2:
            issues.append(f"город не сокращается и не переносится: {fmt(seller)}")

    if num == 48:
        row = (obs.get("article.review-row") or obs.get("article.manage-row") or [None])[0]
        name = a["targets"][0] if a["targets"] else None
        if name and row and not inside(name, row):
            issues.append(f"имя продавца вне блока отзыва: {fmt(name)} vs {fmt(row)}")
        if name:
            extra.append(f"имя продавца: {fmt(name)}")

    if num == 67:
        dl = (obs.get("dl.specs") or [None])[0]
        for dd in a["targets"]:
            if dl and not inside(dd, dl):
                issues.append(f"значение вне dl.specs: {fmt(dd)} vs {fmt(dl)}")
        extra.append("значения характеристик: " + "; ".join(fmt(t) for t in a["targets"][:6]))

    if num == 72:
        row = (obs.get("article.bid-row") or [None])[0]
        title = a["targets"][0] if a["targets"] else None
        h3 = (obs.get("h3") or [None])[0]
        btn = acts[0] if acts else None
        if title and row and not inside(title, row):
            issues.append(f"название вне строки ставки: {fmt(title)} vs {fmt(row)}")
        if btn and row and not inside(btn, row):
            issues.append(f"кнопка «{btn['q']}» вне строки: {fmt(btn)} vs {fmt(row)}")
        if h3 and h3["sw"] > h3["cw"] + 2:
            issues.append(f"заголовок ставки переполнен: {fmt(h3)}")
        extra.append(f"название: {fmt(title) if title else 'нет'}; "
                     f"кнопка: {fmt(btn) if btn else 'нет'}")

    if num == 73:
        th_b = (b["observes"].get(".compare-table thead th") or [])
        th_a = (obs.get(".compare-table thead th") or [])
        def xs(lst):
            return [(x["x"], x["w"]) for x in lst]
        if xs(th_b) != xs(th_a):
            issues.append(f"колонки таблицы изменились после инъекции: {xs(th_b)} → {xs(th_a)}")
        wrap_a = (obs.get(".compare-wrap") or [None])[0]
        title = a["targets"][0] if a["targets"] else None
        if title and title["sw"] > title["cw"] + 2 and not title["ellipsis"]:
            issues.append(f"заголовок в таблице не переносится: {fmt(title)}")
        extra.append(f"колонки до/после: {xs(th_b)} → {xs(th_a)}; "
                     f"обёртка table-scroll: scroll={wrap_a['sw']}/{wrap_a['cw']} "
                     f"(overflow-x {wrap_a['ow']}); заголовок: {fmt(title) if title else 'нет'}")

    if num == 86:
        form = (obs.get("form.form-card") or [None])[0]
        meta = a["targets"][0] if a["targets"] else None
        if meta and form and not inside(meta, form):
            issues.append(f"текст «Продавец, лот» вне формы: {fmt(meta)} vs {fmt(form)}")
        if meta and meta["sw"] > meta["cw"] + 2 and not meta["ellipsis"]:
            issues.append(f"текст «Продавец, лот» не переносится: {fmt(meta)}")
        extra.append(f"мета: {fmt(meta) if meta else 'нет'}; форма {fmt(form) if form else 'нет'}")

    if num in (104, 115, 196):
        head = (obs.get(".chat-head") or [None])[0]
        name = a["targets"][0] if a["targets"] else None
        if name and head and not inside(name, head):
            issues.append(f"имя вне шапки: {fmt(name)} vs {fmt(head)}")
        if name and not (name["ellipsis"] or "anywhere" in (name["wrap"] or "")):
            if name["sw"] > name["cw"] + 2:
                issues.append(f"имя не сокращается и не переносится: {fmt(name)}")
        for act in acts:
            if head and not inside(act, head):
                issues.append(f"кнопка «{act['q']}» вне шапки: {fmt(act)} vs {fmt(head)}")
            if act["right"] > vw + 2 or act["x"] < -2:
                issues.append(f"кнопка «{act['q']}» за окном: {fmt(act)}")
        # все элементы шапки на одном уровне (для #196 — ландшафт)
        rows = []
        if name:
            rows.append(("имя", (name["y"] + name["bottom"]) / 2))
        for act in acts:
            rows.append((act["q"], (act["y"] + act["bottom"]) / 2))
        if rows:
            ys = [y for _, y in rows]
            spread = max(ys) - min(ys)
            extra.append("центры по Y: " + ", ".join(f"{k}={int(v)}" for k, v in rows))
            if num == 196 and spread > 40:
                issues.append(f"элементы шапки на разных уровнях: разброс центров {int(spread)}px")
        extra.insert(0, f"имя: {fmt(name) if name else 'нет'}; шапка: {fmt(head) if head else 'нет'}")
        for act in acts:
            extra.append(f"кнопка «{act['q']}»: {fmt(act)}")

    if num == 202:
        banner = (obs.get(".winner-banner") or [None])[0]
        name = a["targets"][0] if a["targets"] else None
        if name and banner and not inside(name, banner):
            issues.append(f"имя победителя вне баннера: {fmt(name)} vs {fmt(banner)}")
        if name and name["sw"] > name["cw"] + 2 and not name["ellipsis"] \
                and "anywhere" not in (name["wrap"] or ""):
            issues.append(f"имя победителя не переносится: {fmt(name)}")
        extra.append(f"имя: {fmt(name) if name else 'нет'}; баннер {fmt(banner) if banner else 'нет'}")

    # дедупликация
    seen = []
    for x in issues:
        if x not in seen:
            seen.append(x)
    verdict = "FAIL" if seen else "PASS"
    fact = "; ".join(seen) if seen else ("; ".join(extra[:5]) or "геометрия в пределах окна")
    return verdict, fact


# (id, who, url or prepare-mode, viewports, inject config)
CASE_URL = {}
CASES = {
    11: dict(who=None, url=ORIGIN + "/item.php?id=16",
             vps=[(375, 812), (768, 1024)],
             cfg=dict(targets=["h1.item-title", ".item-desc"], perTarget=1,
                      observes=[".item-info", "main"], obsMax=1)),
    12: dict(who="masha", url=CFG["account_url"] + "?tab=items",
             vps=[(375, 812), (768, 1024)],
             cfg=dict(targets=["article.mng-card h3.mng-title a"], perTarget=1,
                      observes=["article.mng-card", "h3.mng-title"], obsMax=1)),
    40: dict(who=None, url=CFG["catalog_url"],
             vps=[(375, 812), (768, 1024)],
             cfg=dict(long=CITY, targets=[".card-footer .seller"], perTarget=1,
                      observes=["article.card", ".card-cta", ".card-footer"], obsMax=1,
                      actions=["Смотреть"])),
    48: dict(who="anna", url=CFG["account_url"] + "?tab=reviews&sub=given",
             vps=[(375, 812), (768, 1024)],
             cfg=dict(targets=[".review-who strong"], perTarget=1,
                      observes=["article.review-row", ".review-head", ".review-topic"],
                      obsMax=1)),
    67: dict(who=None, url=ORIGIN + "/item.php?id=16",
             vps=[(375, 812), (768, 1024)],
             cfg=dict(long=CITY, targets=["dl.specs dd"], perTarget=8,
                      observes=["dl.specs"], obsMax=1)),
    72: dict(who="qa_order_buyer", url=CFG["account_url"] + "?tab=bids",
             vps=[(375, 812), (768, 1024)],
             cfg=dict(targets=["article.bid-row h3 a"], perTarget=1,
                      observes=["article.bid-row", ".bid-head", ".manage-actions .btn"],
                      obsMax=1, actions=["Открыть лот"])),
    73: dict(who=None, url=ORIGIN + "/compare.php", prepare=True,
             vps=[(375, 812), (768, 1024)],
             cfg=dict(targets=["a.compare-title"], perTarget=1,
                      observes=[".compare-wrap", ".compare-table",
                                ".compare-table thead th", "a.compare-title"],
                      obsMax=8)),
    86: dict(who="anna", url=ORIGIN + "/edit_review.php?id=3",
             vps=[(375, 812), (768, 1024)],
             cfg=dict(targets=["p.review-edit-meta"], perTarget=1,
                      observes=["form.form-card", "h1"], obsMax=1)),
    104: dict(who="anna", url=DIALOG,
              vps=[(375, 812), (768, 1024)],
              cfg=dict(targets=[".chat-user-name"], perTarget=1,
                       observes=[".chat-head", ".chat-user", ".chat-back"], obsMax=1,
                       actions=["В архив", "Ко всем диалогам"])),
    115: dict(who="anna", url=DIALOG,
              vps=[(375, 812), (768, 1024)],
              cfg=dict(targets=[".chat-user-name", ".chat-user-sub"], perTarget=1,
                       observes=[".chat-head", ".chat-user"], obsMax=1,
                       actions=["В архив"])),
    196: dict(who="anna", url=DIALOG,
              vps=[(812, 375), (667, 375), (375, 812)],
              cfg=dict(targets=[".chat-user-name"], perTarget=1,
                       observes=[".chat-head", ".chat-user", ".chat-back"], obsMax=1,
                       actions=["В архив", "Ко всем диалогам"])),
    202: dict(who=None, url=ORIGIN + "/auction.php?id=11",
              vps=[(375, 812), (768, 1024)],
              cfg=dict(targets=[".winner-banner-name"], perTarget=1,
                       observes=[".winner-banner", ".winner-banner-body"], obsMax=1)),
}
for k, v in CASES.items():
    CASE_URL[k] = v["url"]

p, browser = launch()
out = {}
try:
    for num in sorted(CASES):
        c = CASES[num]
        CURRENT = num
        details = []
        shots = []
        verdicts = []
        for (w, h) in c["vps"]:
            ctx = None
            try:
                ctx, pg = ctx_page(c["who"], (w, h))
                if c.get("prepare"):
                    prepare(pg, num)
                else:
                    pg.goto(c["url"], wait_until="domcontentloaded", timeout=30000)
                    pg.wait_for_timeout(1100)
                # если данных нет — BLOCKED
                m = pg.evaluate(INJECT_JS, c["cfg"])
                shot(pg, f"recheck1221_{num}_{w}x{h}")
                pg.evaluate(RESTORE_JS)
                if num == 197:
                    pass
                if m["targets"] == 0:
                    v, fact = "BLOCKED", f"{w}x{h}: контентный элемент не найден"
                else:
                    v, fact = check_custom(num, m, (w, h))
                details.append({"vp": f"{w}x{h}", "verdict": v, "fact": fact})
                verdicts.append(v)
                shots.append(f"recheck1221_{num}_{w}x{h}.png")
                print(f"#{num} {w}x{h}: {v} — {fact[:220]}")
            except Exception as e:
                details.append({"vp": f"{w}x{h}", "verdict": "BLOCKED",
                                "fact": f"ошибка: {str(e)[:200]}"})
                verdicts.append("BLOCKED")
                print(f"#{num} {w}x{h}: ERROR {str(e)[:200]}")
            finally:
                if ctx:
                    ctx.close()
        # #197 отдельно: нет активных аукционов/блока «Ваша ставка»
        if num == 197:
            v, fact = "BLOCKED", ("активных аукционов на стенде нет (35/35 finished), "
                                  "блок «Ваша ставка» отсутствует")
        if "FAIL" in verdicts:
            v = "FAIL"
        elif "PASS" in verdicts:
            v = "PASS"
        else:
            v = "BLOCKED"
        out[str(num)] = {
            "verdict": v,
            "fact": " || ".join(d["fact"] for d in details)[:3500],
            "shot": ", ".join(shots),
            "details": details,
        }
        print(f"== #{num} -> {v}")
finally:
    browser.close()
    p.stop()

# #197: отдельная фиксация BLOCKED с проверкой наличия блока
try:
    p2, br2 = launch()
    ctx = br2.new_context(viewport={"width": 1024, "height": 768},
                          ignore_https_errors=True)
    ctx.set_default_timeout(20000)
    pg = ctx.new_page()
    login(pg, "qa_order_buyer")
    found = []
    for aid in (11, 9, 2):
        pg.goto(ORIGIN + f"/auction.php?id={aid}", wait_until="domcontentloaded",
                timeout=30000)
        pg.wait_for_timeout(900)
        n = pg.evaluate("""() => {
          const bet = document.querySelectorAll('[class*=bet]').length;
          const txt = (document.body.innerText || '').indexOf('Ваша ставка') >= 0;
          return {bet, txt}; }""")
        found.append({"auction": aid, **n})
    shot(pg, "recheck1221_197_1024x768")
    ctx.close()
    br2.close()
    p2.stop()
    out["197"] = {
        "verdict": "BLOCKED",
        "fact": ("21.12.2026: активных аукционов на стенде нет (в БД auctions: "
                 "35 finished, 0 активных); на завершённых аукционах 11/9/2 "
                 "блок «Ваша ставка» отсутствует (проверка qa_order_buyer: "
                 f"{found}); сценарий карточки недоступен без активного аукциона "
                 "со ставкой. Прежний FAIL от 11.12 получен инъекцией в "
                 "strong.seller-name (родитель ссылки) в карточке продавца, "
                 "а не в блоке «Ваша ставка»."),
        "shot": "recheck1221_197_1024x768.png",
        "details": found,
    }
    print("== #197 -> BLOCKED (блок «Ваша ставка» отсутствует)")
except Exception as e:
    print("#197 probe error:", e)

OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print("->", OUT)
print("SUMMARY:", {k: v["verdict"] for k, v in sorted(out.items(), key=lambda x: int(x[0]))})
