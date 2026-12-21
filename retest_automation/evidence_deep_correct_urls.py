#!/usr/bin/env python3
"""Проверка с правильными URL через Playwright."""
import sys, time, json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_utils import launch, goto, CFG  # noqa: E402

OUT = Path(__file__).resolve().parent / "results" / "evidence_1212_deep"
OUT.mkdir(parents=True, exist_ok=True)
NOW = datetime.now().strftime("%d.%m.%Y %H:%M:%S")


def banner(page, defect, lines):
    page.evaluate("""([d, lines]) => {
        let b = document.getElementById('qa-ev-banner');
        if (!b) {
            b = document.createElement('div');
            b.id = 'qa-ev-banner';
            b.style.cssText = 'position:fixed;left:8px;top:8px;z-index:2147483647;'
                + 'background:rgba(0,0,0,.9);color:#fff;font:12px/1.4 monospace;'
                + 'padding:8px 12px;border-radius:6px;max-width:90vw;'
                + 'white-space:pre-wrap;pointer-events:none;';
            document.body.appendChild(b);
        }
        b.textContent = lines.join('\\n');
    }""", [defect, lines])


def snap(page, name, defect, lines, wait=500):
    banner(page, defect, lines)
    page.wait_for_timeout(wait)
    path = OUT / f"{name}.png"
    page.screenshot(path=str(path), full_page=False)
    print(f"  ✓ {name} ({path.stat().st_size} B)")
    return path.name


def rec(defect, name, verdict, fact):
    print(f"  → #{defect} {name}: {verdict} — {fact[:150]}")


# ===================================================================
# Проверка правильных URL
# ===================================================================
def check_urls(page):
    """Проверить, что открывается по register.php и post.php"""
    
    # Test register.php
    goto(page, CFG["base_url"] + "register.php", 3000)
    url_after = page.url
    title = page.title()
    
    headings = page.evaluate("""() => {
        return [...document.querySelectorAll('h1,h2,h3')]
            .filter(h => h.getBoundingClientRect().width > 10)
            .map(h => ({tag: h.tagName, text: h.innerText.trim().slice(0, 60)}));
    }""")
    
    has_reg_form = page.locator('input[name="password2"]').count() > 0
    
    snap(page, "ev_urls_register", 0, [
        f"register.php → {url_after}",
        f"Title: {title}",
        f"Has registration form: {has_reg_form}",
        f"Headings: {json.dumps(headings, ensure_ascii=False)}",
        f"Дата: {NOW}"
    ])
    
    # Test post.php
    goto(page, CFG["base_url"] + "post.php", 3000)
    url_after2 = page.url
    title2 = page.title()
    
    snap(page, "ev_urls_post", 0, [
        f"post.php → {url_after2}",
        f"Title: {title2}",
        f"Дата: {NOW}"
    ])


# ===================================================================
# #13 — Регистрация с паролем tttttttt (с register.php)
# ===================================================================
def check_13_fixed(page):
    goto(page, CFG["base_url"] + "register.php", 3000)
    uniq = f"deep13b{int(time.time())}@kroha.test"

    page.fill('input[name="name"]', "Тест 13")
    page.fill('input[name="email"]', uniq)
    page.fill('input[name="city"]', "Москва")
    page.fill('input[name="password"]', "tttttttt")
    page.fill('input[name="password2"]', "tttttttt")

    chk = page.locator("input[type=checkbox][name=agree]").first
    if chk.count() and not chk.is_checked():
        chk.check()

    page.wait_for_timeout(300)
    snap(page, "ev13b_filled", 13, [
        f"Дефект #13: пароль tttttttt (8 симв., только строчные)",
        f"email: {uniq}",
        f"Дата: {NOW}"
    ])

    sub = page.locator("button[type=submit]").first
    sub.click()
    page.wait_for_timeout(3000)

    pwd_err = page.evaluate("""() => {
        var errs = document.querySelectorAll('.field-error,.alert,[role=alert],[id*=error],[class*=error-text]');
        var result = [];
        for (var i = 0; i < errs.length; i++) {
            var r = errs[i].getBoundingClientRect();
            if (r.width > 0 && r.height > 0 && errs[i].innerText.trim()) {
                if (errs[i].innerText.indexOf('Пароль') !== -1) {
                    result.push(errs[i].innerText.trim());
                }
            }
        }
        return result;
    }""")

    txt = page.evaluate("() => document.body.innerText.slice(0, 5000)")
    created = "kabinet" in page.url or "account" in page.url or "добро пожаловать" in txt.lower()

    snap(page, "ev13b_result", 13, [
        f"Дефект #13: результат отправки",
        f"URL: {page.url}",
        f"Аккаунт создан: {created}",
        f"Ошибка по паролю: {str(pwd_err)[:200]}",
        f"Дата: {NOW}"
    ])

    verdict = "REGISTRATION PASSED" if created else "REGISTRATION BLOCKED"
    rec(13, "password_validation", verdict,
        f"created={created}, pwd_err={str(pwd_err)[:200]}, url={page.url}")


# ===================================================================
# #243 — H1 на странице регистрации (с register.php)
# ===================================================================
def check_243_fixed(page):
    goto(page, CFG["base_url"] + "register.php", 3000)
    
    headings = page.evaluate("""() => {
        return [...document.querySelectorAll('h1,h2,h3')]
            .filter(h => h.getBoundingClientRect().width > 10)
            .map(h => ({tag: h.tagName, text: h.innerText.trim().slice(0, 60)}));
    }""")
    
    has_h1 = any(h['tag'] == 'H1' for h in headings)
    
    snap(page, "ev243b_register", 243, [
        f"Дефект #243: заголовки на странице регистрации",
        f"has_h1={has_h1}",
        f"Headings: {json.dumps(headings, ensure_ascii=False)}",
        f"URL: {page.url}",
        f"Дата: {NOW}"
    ])
    
    rec(243, "register_headings", "CHECKING",
        f"has_h1={has_h1}, headings={json.dumps(headings, ensure_ascii=False)}")


# ===================================================================
# MAIN
# ===================================================================
def main():
    print(f"=== Fixed evidence with correct URLs ===")
    print(f"Started: {NOW}")
    print()

    p, b = launch()
    try:
        ctx = b.new_context(
            viewport={"width": 1280, "height": 900},
            record_video_dir=str(OUT / "videos3"),
            record_video_size={"width": 1280, "height": 900}
        )
        page = ctx.new_page()
        page.set_default_timeout(30000)

        # First check URLs
        print("== URL check ==")
        check_urls(page)

        # Then run tests
        print("\n== #13 ==")
        check_13_fixed(page)
        
        print("\n== #243 ==")
        check_243_fixed(page)

    finally:
        b.close()
        p.stop()


if __name__ == "__main__":
    main()
