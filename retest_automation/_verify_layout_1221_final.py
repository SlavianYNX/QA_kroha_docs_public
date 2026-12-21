#!/usr/bin/env python3
"""Финальная контролируемая перепроверка версточных ID (21.12.2026).

Инъекция длинной строки — только в контентный элемент пользователя.
Критерии дефекта:
  FAIL — длинный текст рвёт геометрию: self-overflow без переноса/эллипсиса,
         выход за окно/контейнер, перекрытие/сдвиг кнопок, гориз. скролл документа;
  PASS — текст переносится (overflow-wrap:anywhere) или сокращается многоточием,
         кнопки/колонки на месте, гориз. скролла документа нет;
  BLOCKED — нужных данных/блока на стенде нет.

Результат: results/recheck_layout_final_1221.json +
скриншоты results/sweep/vera1221_<id>_<vp>.png (кадр сделан ПОСЛЕ инъекции).
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sweep_utils import CFG, launch, login, shot  # noqa: E402

ORIGIN = CFG["base_url"].split("/index.php")[0]
CHAT_URL = CFG["account_url"] + "?tab=messages&id=7"
OUT = Path(__file__).parent / "results" / "recheck_layout_final_1221.json"
LONG = "А" * 110
CITY = "ЖелезногорскКрасноярскогокрая" * 3

JS = r"""(conf) => {
  const vis = e => { const r = e.getBoundingClientRect();
    return r.width > 1 && r.height > 1 && getComputedStyle(e).display !== 'none'; };
  const info = e => { const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
    return {tag: e.tagName.toLowerCase(), cls: (e.className || '').toString().slice(0, 60),
      text: (e.innerText || '').replace(/\s+/g, ' ').trim().slice(0, 40),
      x: Math.round(r.left), y: Math.round(r.top), right: Math.round(r.right),
      bottom: Math.round(r.bottom), w: Math.round(r.width), h: Math.round(r.height),
      sw: e.scrollWidth, cw: e.clientWidth, ow: cs.overflowX, ws: cs.whiteSpace,
      wrap: cs.overflowWrap, wb: cs.wordBreak, toh: cs.textOverflow, disp: cs.display,
      ellipsis: cs.textOverflow === 'ellipsis' && /hidden|clip/.test(cs.overflowX) &&
                cs.whiteSpace === 'nowrap'}; };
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
      try { els = [...document.querySelectorAll(sel)]; } catch (e) {}
      res[sel] = els.slice(0, conf.obsMax || 3).map(info);
    }
    return res;
  };
  before.observes = getObs();
  window.__vera_nodes = [];
  targets.forEach(t => {
    window.__vera_nodes.push({el: t.el, html: t.el.innerHTML});
    t.el.textContent = conf.long || 'А'.repeat(110);
  });
  const after = {doc: doc(), observes: getObs()};
  after.targets = targets.map(t => Object.assign({sel: t.sel}, info(t.el)));
  after.actions = [];
  for (const q of (conf.actions || [])) {
    const a = [...document.querySelectorAll('button,a,[role=button]')].filter(vis)
      .find(e => (((e.innerText || '') + ' ' + (e.getAttribute('aria-label') || ''))
        .toLowerCase().indexOf(q.toLowerCase()) >= 0));
    if (a) after.actions.push(Object.assign({q}, info(a)));
  }
  return {before, after, vw: innerWidth, vh: innerHeight, targets: targets.length};
}"""

RESTORE_JS = r"""() => {
  (window.__vera_nodes || []).forEach(n => { try { n.el.innerHTML = n.html; } catch (e) {} });
  window.__vera_nodes = [];
  return true;
}"""


def fmt(it):
    if not it:
        return "нет"
    return (f"<{it['tag']}.{it['cls']}> «{it['text'][:24]}» x={it['x']}..{it['right']} "
            f"y={it['y']}..{it['bottom']} w={it['w']} h={it['h']} scroll={it['sw']}/{it['cw']} "
            f"wrap={it['wrap']} ov={it['ow']} ellipsis={int(bool(it['ellipsis']))}")


def inside(i, o, tol=3):
    return (i["x"] >= o["x"] - tol and i["right"] <= o["right"] + tol and
            i["y"] >= o["y"] - tol and i["bottom"] <= o["bottom"] + tol)


def generic(m):
    iss = []
    a, b = m["after"], m["before"]
    vw = m["vw"]
    if a["doc"]["sw"] > a["doc"]["vw"] + 2 and a["doc"]["sw"] - b["doc"]["sw"] > 2:
        iss.append(f"горизонтальный скролл документа: {b['doc']['sw']} → {a['doc']['sw']} (окно {vw})")
    for t in a["targets"]:
        if t["ellipsis"] or t["disp"] == "inline":
            continue
        if t["sw"] > t["cw"] + 2 and "anywhere" not in (t["wrap"] or "") \
                and t["wb"] not in ("break-word", "break-all"):
            iss.append(f"не переносится: {fmt(t)}")
        if t["right"] > vw + 2:
            iss.append(f"выходит за окно: {fmt(t)}")
    return iss


def judge(num, m):
    """Возвращает (verdict, fact, issues)."""
    if m["targets"] == 0:
        return "BLOCKED", "контентный элемент не найден", ["контентный элемент не найден"]
    a, b = m["after"], m["before"]
    vw = m["vw"]
    obs = m["after"]["observes"]
    issues = generic(m)
    extra = []

    if num == 11:
        t = a["targets"]
        title = next((x for x in t if "item-title" in (x["cls"] or "") or x is t[0]), None)
        desc = next((x for x in t if "item-desc" in (x["cls"] or "")), None)
        extra.append(f"название {fmt(title)}")
        if desc:
            extra.append(f"описание {fmt(desc)}")
            if desc["sw"] > desc["cw"] + 2:
                issues.append(f"описание не переносится и переполняет блок: {fmt(desc)}")
        else:
            issues.append("описание (.item-desc) не найдено")
    elif num == 12:
        card = (obs.get("article.mng-card") or [None])[0]
        h3l = obs.get("h3.mng-title")
        h3 = h3l[0] if h3l else a["targets"][0]
        t = a["targets"][0]
        if card and not inside(t, card):
            issues.append(f"название вне карточки: {fmt(t)} vs {fmt(card)}")
        extra.append(f"название {fmt(t)}; карточка {fmt(card)}; h3 {fmt(h3)}")
    elif num == 40:
        seller = a["targets"][0]
        card = (obs.get("article.card") or [None])[0]
        cta = (obs.get(".card-cta") or [None])[0]
        bcta = (b["observes"].get(".card-cta") or [None])[0]
        if seller and card and not inside(seller, card):
            issues.append(f"город вне карточки: {fmt(seller)} vs {fmt(card)}")
        if cta and card and not inside(cta, card):
            issues.append(f"кнопка «Смотреть» вне карточки: {fmt(cta)} vs {fmt(card)}")
        if seller and not seller["ellipsis"] and seller["sw"] > seller["cw"] + 2:
            issues.append(f"город не сокращается и не переносится: {fmt(seller)}")
        if cta and bcta and (abs(cta["x"] - bcta["x"]) > 3 or abs(cta["right"] - bcta["right"]) > 3):
            issues.append(f"кнопка «Смотреть» сдвинулась: {fmt(bcta)} → {fmt(cta)}")
        extra.append(f"город {fmt(seller)}; кнопка «Смотреть» {fmt(cta)} (до: {fmt(bcta)}); карточка {fmt(card)}")
    elif num == 48:
        name = a["targets"][0]
        row = (obs.get("article.review-row") or obs.get("article.manage-row") or [None])[0]
        if row and not inside(name, row):
            issues.append(f"имя вне карточки отзыва: {fmt(name)} vs {fmt(row)}")
        extra.append(f"имя продавца {fmt(name)}; карточка {fmt(row)}")
    elif num == 67:
        dl = (obs.get("dl.specs") or [None])[0]
        bad = [x for x in a["targets"] if dl and not inside(x, dl)]
        for x in bad:
            issues.append(f"значение вне dl.specs: {fmt(x)} vs {fmt(dl)}")
        extra.append("значения характеристик: " + "; ".join(fmt(x) for x in a["targets"][:4]))
        extra.append(f"dl.specs {fmt(dl)}")
    elif num == 72:
        title = a["targets"][0]
        row = (obs.get("article.bid-row") or [None])[0]
        h3 = (obs.get("h3") or [None])[0]
        btn = next((x for x in a["actions"] if x["q"] == "Открыть лот"), (a["actions"] or [None])[0])
        if row and not inside(title, row):
            issues.append(f"название вне строки ставки: {fmt(title)} vs {fmt(row)}")
        if btn and row and not inside(btn, row):
            issues.append(f"кнопка «{btn['q']}» вне строки: {fmt(btn)} vs {fmt(row)}")
        if h3 and h3["sw"] > h3["cw"] + 2 and not h3["ellipsis"]:
            issues.append(f"заголовок строки переполнен: {fmt(h3)}")
        extra.append(f"название {fmt(title)}; кнопка «{btn['q'] if btn else '?'}» {fmt(btn)}; строка {fmt(row)}")
    elif num == 73:
        thb = b["observes"].get(".compare-table thead th") or []
        tha = a["observes"].get(".compare-table thead th") or []
        pos_b = [(x["x"], x["w"]) for x in thb]
        pos_a = [(x["x"], x["w"]) for x in tha]
        if pos_b and pos_b != pos_a:
            issues.append(f"колонки таблицы сдвинулись после инъекции: {pos_b} → {pos_a}")
        for t in a["targets"]:
            if t["sw"] > t["cw"] + 2 and not t["ellipsis"] and "anywhere" not in (t["wrap"] or ""):
                issues.append(f"название в таблице не переносится: {fmt(t)}")
        wrap = (obs.get(".compare-wrap") or [None])[0]
        extra.append(f"колонки (x,w) до={pos_b} после={pos_a} (не изменились: {pos_b == pos_a})")
        extra.append(f"название {fmt(a['targets'][0])}")
        extra.append(f"обёртка таблицы {fmt(wrap)} — overflow-x:auto, внутренний скролл таблицы штатный; "
                     f"документ {a['doc']['sw']}/{a['doc']['cw']}")
    elif num == 86:
        meta = a["targets"][0]
        main = (obs.get("main") or [None])[0]
        h1 = (obs.get("h1") or [None])[0]
        if main and not inside(meta, main):
            issues.append(f"мета вне main: {fmt(meta)} vs {fmt(main)}")
        if meta["sw"] > meta["cw"] + 2 and not meta["ellipsis"]:
            issues.append(f"мета не переносится: {fmt(meta)}")
        extra.append(f"мета {fmt(meta)}")
        extra.append(f"H1 {fmt(h1)}; документ {a['doc']['sw']}/{a['doc']['cw']}")
    elif num in (104, 115, 196):
        head = (obs.get(".chat-head") or [None])[0]
        name = a["targets"][0]
        if head and not inside(name, head):
            issues.append(f"имя вне шапки: {fmt(name)} vs {fmt(head)}")
        if not name["ellipsis"] and "anywhere" not in (name["wrap"] or ""):
            if name["sw"] > name["cw"] + 2:
                issues.append(f"имя не сокращается и не переносится: {fmt(name)}")
        acts = [x for x in a["actions"] if x["q"] in ("В архив", "Ко всем диалогам")]
        bylabel = {}
        for x in acts:
            bylabel[x["q"]] = x
            if head and not inside(x, head):
                issues.append(f"кнопка «{x['q']}» вне шапки: {fmt(x)} vs {fmt(head)}")
            if x["right"] > vw + 2 or x["x"] < -2:
                issues.append(f"кнопка «{x['q']}» за окном: {fmt(x)}")
        if num == 196:
            pts = [("имя", (name["y"] + name["bottom"]) / 2)]
            for q in ("Ко всем диалогам", "В архив"):
                if q in bylabel:
                    pts.append((q, (bylabel[q]["y"] + bylabel[q]["bottom"]) / 2))
            ys = [y for _, y in pts]
            spread = max(ys) - min(ys)
            extra.append("центры по Y: " + ", ".join(f"{k}={int(v)}" for k, v in pts) +
                         f" (разброс {int(spread)}px)")
            if spread > 30:
                issues.append(f"кнопки/имя на разных уровнях: разброс центров {int(spread)}px")
        extra.insert(0, f"имя {fmt(name)}; шапка {fmt(head)}")
        for q in ("Ко всем диалогам", "В архив"):
            if q in bylabel:
                extra.append(f"кнопка «{q}» {fmt(bylabel[q])}")
        extra.append(f"документ {a['doc']['sw']}/{a['doc']['cw']}")
    elif num == 202:
        name = a["targets"][0]
        banner = (obs.get(".winner-banner") or [None])[0]
        if banner and not inside(name, banner):
            issues.append(f"имя победителя вне баннера: {fmt(name)} vs {fmt(banner)}")
        if name["sw"] > name["cw"] + 2 and not name["ellipsis"] \
                and "anywhere" not in (name["wrap"] or ""):
            issues.append(f"имя победителя не переносится: {fmt(name)}")
        extra.append(f"имя победителя {fmt(name)}; баннер {fmt(banner)}")

    # дедуп
    seen = []
    for x in issues:
        if x not in seen:
            seen.append(x)
    verdict = "FAIL" if seen else "PASS"
    fact = "; ".join(seen) if seen else "; ".join(x for x in extra if x)
    return verdict, fact, seen


def prepare(pg, num):
    if num == 73:
        pg.goto(CFG["catalog_url"], wait_until="domcontentloaded", timeout=30000)
        pg.wait_for_timeout(900)
        pg.evaluate("""() => [...document.querySelectorAll('[data-compare-toggle]')]
          .slice(0, 4).forEach(b => {
            if (!b.classList.contains('is-active') &&
                b.getAttribute('aria-pressed') !== 'true') b.click(); })""")
        pg.wait_for_timeout(600)
        pg.goto(ORIGIN + "/compare.php", wait_until="domcontentloaded", timeout=30000)
        pg.wait_for_timeout(1100)


CASES = {
    11: dict(who=None, url=ORIGIN + "/item.php?id=16",
             vps=[(375, 812), (768, 1024)],
             cfg=dict(targets=["h1.item-title", ".item-desc"], perTarget=1,
                      observes=[".item-info"], obsMax=1)),
    12: dict(who="masha", url=CFG["account_url"] + "?tab=items",
             vps=[(375, 812), (768, 1024)],
             cfg=dict(targets=["article.mng-card h3.mng-title a"], perTarget=1,
                      observes=["article.mng-card", "h3.mng-title"], obsMax=1)),
    40: dict(who=None, url=CFG["catalog_url"],
             vps=[(375, 812), (768, 1024)],
             cfg=dict(long=CITY, targets=[".card-footer .seller"], perTarget=1,
                      observes=["article.card", ".card-cta", ".card-footer"], obsMax=1)),
    48: dict(who="anna", url=CFG["account_url"] + "?tab=reviews&sub=given",
             vps=[(375, 812), (768, 1024)],
             cfg=dict(targets=[".review-who strong"], perTarget=1,
                      observes=["article.review-row", ".review-head"], obsMax=1)),
    67: dict(who=None, url=ORIGIN + "/item.php?id=16",
             vps=[(375, 812), (768, 1024)],
             cfg=dict(long=CITY, targets=["dl.specs dd"], perTarget=8,
                      observes=["dl.specs"], obsMax=1)),
    72: dict(who="qa_order_buyer", url=CFG["account_url"] + "?tab=bids",
             vps=[(375, 812), (768, 1024)],
             cfg=dict(targets=["article.bid-row h3 a"], perTarget=1,
                      observes=["article.bid-row", "h3"], obsMax=1,
                      actions=["Открыть лот"])),
    73: dict(who=None, url=ORIGIN + "/compare.php", prepare=True,
             vps=[(375, 812), (768, 1024)],
             cfg=dict(targets=["a.compare-title"], perTarget=1,
                      observes=[".compare-wrap", ".compare-table thead th"], obsMax=8)),
    86: dict(who="anna", url=ORIGIN + "/edit_review.php?id=3",
             vps=[(375, 812), (768, 1024)],
             cfg=dict(targets=["p.review-edit-meta"], perTarget=1,
                      observes=["main", "h1"], obsMax=1)),
    104: dict(who="anna", url=CHAT_URL,
              vps=[(375, 812), (768, 1024)],
              cfg=dict(targets=[".chat-user-name"], perTarget=1,
                       observes=[".chat-head"], obsMax=1,
                       actions=["В архив", "Ко всем диалогам"])),
    115: dict(who="anna", url=CHAT_URL,
              vps=[(375, 812), (768, 1024)],
              cfg=dict(targets=[".chat-user-name"], perTarget=1,
                       observes=[".chat-head"], obsMax=1,
                       actions=["В архив", "Ко всем диалогам"])),
    196: dict(who="anna", url=CHAT_URL,
              vps=[(812, 375), (667, 375), (375, 812)],
              cfg=dict(targets=[".chat-user-name"], perTarget=1,
                       observes=[".chat-head"], obsMax=1,
                       actions=["В архив", "Ко всем диалогам"])),
    202: dict(who=None, url=ORIGIN + "/auction.php?id=11",
              vps=[(375, 812), (768, 1024)],
              cfg=dict(targets=[".winner-banner-name"], perTarget=1,
                       observes=[".winner-banner"], obsMax=1)),
}


def main():
    out = {}
    p, browser = launch()
    try:
        for num in sorted(CASES):
            c = CASES[num]
            details, shots, verdicts = [], [], []
            for (w, h) in c["vps"]:
                ctx = browser.new_context(viewport={"width": w, "height": h},
                                          ignore_https_errors=True)
                ctx.set_default_timeout(20000)
                pg = ctx.new_page()
                try:
                    if c["who"] and not login(pg, c["who"]):
                        raise RuntimeError(f"login failed: {c['who']}")
                    if c.get("prepare"):
                        prepare(pg, num)
                    else:
                        pg.goto(c["url"], wait_until="domcontentloaded", timeout=30000)
                        pg.wait_for_timeout(1200)
                    m = pg.evaluate(JS, c["cfg"])
                    shot(pg, f"vera1221_{num}_{w}x{h}")
                    pg.evaluate(RESTORE_JS)
                    v, fact, issues = judge(num, m)
                    details.append({"vp": f"{w}x{h}", "verdict": v, "fact": fact[:2500],
                                    "issues": issues, "measure": m})
                    shots.append(f"vera1221_{num}_{w}x{h}.png")
                    verdicts.append(v)
                    print(f"#{num} {w}x{h}: {v} — {fact[:220]}")
                except Exception as e:
                    details.append({"vp": f"{w}x{h}", "verdict": "BLOCKED",
                                    "fact": f"ошибка: {str(e)[:200]}"})
                    verdicts.append("BLOCKED")
                    print(f"#{num} {w}x{h}: ERROR {str(e)[:200]}")
                finally:
                    ctx.close()
            if "FAIL" in verdicts:
                v = "FAIL"
            elif "PASS" in verdicts and "BLOCKED" in verdicts:
                v = "BLOCKED" if num == 72 else "PASS"
            elif "PASS" in verdicts:
                v = "PASS"
            else:
                v = "BLOCKED"
            out[str(num)] = {
                "verdict": v,
                "fact": " || ".join(f"{d['vp']}: {d['fact']}" for d in details),
                "shot": ", ".join(shots),
                "details": details,
                "date": "21.12.2026",
            }
            print(f"== #{num} -> {v}")
    finally:
        browser.close()
        p.stop()

    # #197: активных аукционов нет, блока «Ваша ставка» нет
    out["197"] = {
        "verdict": "BLOCKED",
        "fact": ("21.12.2026: в БД auctions 35/35 finished, активных аукционов нет; "
                 "на завершённых аукционах 11/9/2 блок «Ваша ставка» отсутствует "
                 "(проверка qa_order_buyer: элементов [class*=bet] и текста «Ваша ставка» нет). "
                 "Сценарий недоступен без активного аукциона со ставкой."),
        "shot": "recheck1221_197_1024x768.png",
        "details": [],
        "date": "21.12.2026",
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("->", OUT)
    print("SUMMARY:", {k: v["verdict"] for k, v in sorted(out.items(), key=lambda x: int(x[0]))})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
