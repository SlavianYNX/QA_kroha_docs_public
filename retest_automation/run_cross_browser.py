#!/usr/bin/env python3
"""Кросс-браузерный smoke-ретест «Кроха»: Chromium / Firefox (+ yandex, webkit).

Проверки только читающие (без создания/изменения данных):
  auth_open, login, catalog, suggest, form_validation, item_page,
  mobile_overflow, console_errors.

Usage:
  python run_cross_browser.py                 # browsers из config.cross_browser_set
  python run_cross_browser.py chromium firefox
  KROHA_BROWSER=firefox python run_cross_browser.py
"""
import json
import os
import sys
import traceback
from pathlib import Path

from sweep_utils import (BASE, CFG, OUT, body_text, goto, is_logged_in, launch,
                         login)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

OUTDIR = OUT / "cross_browser"
OUTDIR.mkdir(parents=True, exist_ok=True)
DATE = "01.12.2026"

ORIGIN = CFG["base_url"].split("/index.php")[0]
CATALOG = CFG["catalog_url"]


def smoke(page, browser_name):
    checks = {}
    console_errors = []
    IGNORE = ("downloadable font", "download failed", "Failed to load resource")

    def on_console(m):
        if m.type != "error":
            return
        text = m.text
        if any(x.lower() in text.lower() for x in IGNORE):
            return
        console_errors.append(text)

    page.on("console", on_console)
    page.on("pageerror", lambda e: console_errors.append(f"pageerror: {e}"))

    def run(name, fn):
        try:
            verdict, fact = fn()
        except Exception as e:
            verdict, fact = "ERROR", f"{type(e).__name__}: {e}"
        checks[name] = {"verdict": verdict, "fact": str(fact)[:300]}
        print(f"  [{browser_name}] {name:<16} {verdict:<7} {str(fact)[:100]}")

    def c_auth_open():
        goto(page, CFG["base_url"], 500)
        has_cta = page.locator("a.nav-cta").count() > 0
        has_auth = page.locator("a.nav-auth").count() > 0 or page.locator(".nav-user").count() > 0
        return ("PASS" if has_cta and has_auth else "FAIL",
                f"nav-cta={has_cta}, nav-auth/user={has_auth}")

    def c_login():
        ok = login(page, "authorized")
        goto(page, CFG["account_url"], 900)
        txt = body_text(page, 2000)
        logged = is_logged_in(page) and ("Мой кабинет" in txt) and (
            "Тест Ретест" in txt or "Настройки" in txt or "Мои объявления" in txt)
        return (("PASS" if ok and logged else "FAIL"),
                f"login_ok={ok}, account_ui={logged}, url={page.url}")

    def c_catalog():
        goto(page, CATALOG, 700)
        n = page.locator(".card").count()
        titles = page.locator(".card .card-title").count()
        return ("PASS" if n > 0 and titles > 0 else "FAIL", f"cards={n}, titles={titles}")

    def c_suggest():
        goto(page, CFG["base_url"], 500)
        if not page.locator("#header-q").count():
            return "BLOCKED", "нет #header-q"
        page.fill("#header-q", "игрушки")
        page.wait_for_timeout(900)
        vis = page.evaluate("""() => {
            const b = document.querySelector('.search-suggest');
            if (!b) return {vis:false, rows:0};
            return {vis:!!(b.getBoundingClientRect().width*b.getBoundingClientRect().height),
                    rows:b.querySelectorAll('.suggest-row').length};
        }""")
        return ("PASS" if vis["vis"] and vis["rows"] > 0 else "FAIL", f"suggest={vis}")

    def c_form_validation():
        if not login(page, "authorized"):
            return "BLOCKED", "не удалось авторизоваться для формы лота"
        goto(page, CFG["base_url"], 500)
        cta = page.locator("a.nav-cta")
        if not cta.count():
            return "BLOCKED", "нет кнопки «Разместить»"
        cta.first.click()
        page.wait_for_timeout(900)
        card = page.locator(".post-kind-card:has-text('Объявление')").first
        if not card.count():
            return "BLOCKED", "нет карточки типа лота"
        card.click()
        page.wait_for_timeout(800)
        if not page.locator("#title:visible").count():
            return "BLOCKED", "форма не открылась"
        page.locator("button.post-submit").first.click()
        page.wait_for_timeout(1000)
        state = page.evaluate("""() => {
            const errs = [...document.querySelectorAll(
                '.field-error,.alert,[role=alert],.photo-dropzone-error,'
                + '[id*=error],[class*=error-text]')]
              .filter(e => e.getBoundingClientRect().width && (e.innerText||'').trim())
              .map(e => e.innerText.trim().slice(0,80));
            const invalid = [...document.querySelectorAll('form :invalid')]
              .filter(e => e.offsetParent)
              .map(e => e.id || e.name);
            return {errs, invalid, stillForm: !!document.querySelector('#title'),
                    url: location.pathname + location.search};
        }""")
        blocked = bool(state["stillForm"]) and (bool(state["errs"]) or bool(state["invalid"]))
        return (("PASS" if blocked else "FAIL"),
                f"errors={len(state['errs'])}, invalid={state['invalid'][:4]}, "
                f"form_stays={state['stillForm']}, url={state['url']}, "
                f"sample={state['errs'][:2]}")

    def c_item_page():
        goto(page, CATALOG, 700)
        link = page.locator(".card .card-title a").first
        if not link.count():
            return "BLOCKED", "нет карточек"
        href = link.get_attribute("href")
        goto(page, href if href.startswith("http") else ORIGIN + "/" + href.lstrip("/"), 700)
        h1 = page.locator("h1").first.inner_text().strip() if page.locator("h1").count() else ""
        is404 = "Такой страницы нет" in body_text(page, 1500)
        return ("PASS" if h1 and not is404 else "FAIL", f"h1={h1[:80]!r}, 404={is404}")

    def c_mobile_overflow():
        ctx = page.context
        old = page.viewport_size
        page.set_viewport_size({"width": 375, "height": 812})
        try:
            goto(page, CFG["base_url"], 700)
            m = page.evaluate("""() => ({
                sw: document.documentElement.scrollWidth,
                cw: document.documentElement.clientWidth,
                bodySw: document.body.scrollWidth})""")
        finally:
            if old:
                page.set_viewport_size(old)
        bad = m["sw"] > m["cw"] + 2
        return ("FAIL" if bad else "PASS", f"scrollWidth={m['sw']}, clientWidth={m['cw']}")

    run("auth_open", c_auth_open)
    run("login", c_login)
    run("catalog", c_catalog)
    run("suggest", c_suggest)
    run("form_validation", c_form_validation)
    run("item_page", c_item_page)
    run("mobile_overflow", c_mobile_overflow)

    checks["console_errors"] = {
        "verdict": "WARN" if console_errors else "PASS",
        "fact": f"count={len(console_errors)}; " + " | ".join(console_errors[:5]),
    }
    return checks


def browser_list(argv):
    args = [a for a in argv if not a.startswith("-")]
    if args:
        return args
    return CFG.get("cross_browser_set") or ["chromium", "firefox"]


def main():
    names = browser_list(sys.argv[1:])
    summary = {}
    for name in names:
        print(f"\n=== {name} ===")
        try:
            pw, br = launch(name)
        except Exception as e:
            print("  launch failed:", e)
            traceback.print_exc()
            summary[name] = {"launch": "ERROR", "error": str(e)[:300]}
            continue
        try:
            ctx = br.new_context(
                viewport=CFG.get("viewport") or {"width": 1280, "height": 720},
                ignore_https_errors=True,
            )
            ctx.set_default_timeout(20000)
            page = ctx.new_page()
            checks = smoke(page, name)
            summary[name] = checks
            (OUTDIR / f"{name}.json").write_text(
                json.dumps(checks, ensure_ascii=False, indent=1), encoding="utf-8")
            ctx.close()
        except Exception as e:
            traceback.print_exc()
            summary[name] = {"run": "ERROR", "error": str(e)[:300]}
        finally:
            br.close()
            pw.stop()

    # comparison
    keys = ["auth_open", "login", "catalog", "suggest", "form_validation",
            "item_page", "mobile_overflow", "console_errors"]
    lines = [f"# Кросс-браузерный smoke — {DATE}", "",
             f"Стенд: `{CFG['base_url']}`", "",
             "| Проверка | " + " | ".join(names) + " |",
             "|---|" + "---|" * len(names)]
    diffs = []
    for k in keys:
        row = [k]
        vals = []
        for n in names:
            c = summary.get(n, {})
            v = c.get(k, {}).get("verdict", "—") if isinstance(c, dict) else "—"
            row.append(v)
            vals.append(v)
        lines.append("| " + " | ".join(row) + " |")
        if len(set(vals)) > 1:
            diffs.append(k)
    lines.append("")
    lines.append("## Расхождения")
    lines.append("")
    if diffs:
        for k in diffs:
            lines.append(f"- **{k}**: " + "; ".join(
                f"{n} = {summary.get(n, {}).get(k, {}).get('verdict', '—')} "
                f"({summary.get(n, {}).get(k, {}).get('fact', '')[:120]})" for n in names))
    else:
        lines.append("Расхождений между браузерами нет.")
    (OUTDIR / "summary.md").write_text("\n".join(lines), encoding="utf-8")
    (OUTDIR / "summary.json").write_text(
        json.dumps({"date": DATE, "browsers": names, "summary": summary,
                    "diffs": diffs}, ensure_ascii=False, indent=1), encoding="utf-8")
    print("\nSummary:", OUTDIR / "summary.md")
    print("Diffs:", diffs or "none")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
