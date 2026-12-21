#!/usr/bin/env python3
"""Фиксы для упавших тестов: #13, #56, #205."""
import sys, time, json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_utils import launch, goto, login, shot, body_text, CFG  # noqa: E402

OUT = Path(__file__).resolve().parent / "results" / "evidence_1212_deep"
OUT.mkdir(parents=True, exist_ok=True)
LOG = []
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
    LOG.append({"defect": defect, "name": name, "shot": str(path.name), "at": NOW})
    print(f"  ✓ {name} ({path.stat().st_size} B)")
    return path.name


def rec(defect, name, verdict, fact):
    LOG.append({"defect": defect, "name": name, "verdict": verdict, "fact": fact[:300], "at": NOW})
    print(f"  → #{defect} {name}: {verdict} — {fact[:150]}")


# ===================================================================
# #13 — Регистрация с паролем tttttttt (исправлено)
# ===================================================================
def check_13(page):
    goto(page, CFG["register_url"], 600)
    uniq = f"deep13{int(time.time())}@kroha.test"

    page.fill("#name", "Тест 13")
    page.fill("#email", uniq)
    page.fill("#city", "Москва")
    page.fill("#password", "tttttttt")
    page.fill("#password2", "tttttttt")

    chk = page.locator("form:has(input[name=password2]) input[type=checkbox]").first
    if chk.count() and not chk.is_checked():
        chk.check()

    page.wait_for_timeout(300)
    snap(page, "ev13_filled", 13, [
        f"Дефект #13: пароль tttttttt (8 симв., только строчные)",
        f"email: {uniq}",
        f"Дата: {NOW}"
    ])

    sub = page.locator("form:has(input[name=password2]) button[type=submit]").first
    sub.click()
    page.wait_for_timeout(3000)

    # Check results - fixed JS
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

    txt = body_text(page, 9000)
    created = "kabinet" in page.url or "account" in page.url or "добро пожаловать" in txt.lower()

    snap(page, "ev13_result", 13, [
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
# #56 — «Загружаем форму…» остаётся (исправлено)
# ===================================================================
def check_56(page):
    goto(page, CFG["base_url"], 600)

    # Open create listing
    page.click('a:has-text("Разместить"), button:has-text("Разместить")')
    page.wait_for_timeout(2000)

    snap(page, "ev56_form", 56, [
        f"Дефект #56: форма размещения",
        f"URL: {page.url}",
        f"Дата: {NOW}"
    ])

    # Check loading message - fixed JS
    loading_text = page.evaluate("""() => {
        var all = document.querySelectorAll('*');
        var result = [];
        for (var i = 0; i < all.length; i++) {
            var text = all[i].innerText || '';
            if (text.indexOf('Загружаем') !== -1) {
                result.push(text.trim().slice(0, 100));
            }
        }
        return result.slice(0, 3);
    }""")

    snap(page, "ev56_after", 56, [
        f"Дефект #56: после ожидания",
        f"Loading messages: {str(loading_text)[:200]}",
        f"URL: {page.url}",
        f"Дата: {NOW}"
    ])

    rec(56, "loading_message", "CHECKING",
        f"loading_messages={str(loading_text)[:200]}")


# ===================================================================
# #205 — Красная рамка при достижении лимита (исправлено)
# ===================================================================
def check_205(page):
    """Проверка красной рамки на поле «Имя» (лимит 100)"""
    goto(page, CFG["register_url"], 600)

    sel = 'input[name="name"]'
    page.fill(sel, "X" * 100)
    page.wait_for_timeout(300)
    page.press(sel, "Y")
    page.wait_for_timeout(300)

    result = page.evaluate("""() => {
        var inp = document.querySelector('input[name="name"]');
        if (!inp) return {error: 'input not found'};
        var cs = getComputedStyle(inp);
        return {
            len: inp.value.length,
            border: cs.borderColor,
            borderRadius: cs.borderRadius,
            boxShadow: cs.boxShadow,
            borderWidth: cs.borderWidth
        };
    }""")

    snap(page, "ev205_name_limit", 205, [
        f"Дефект #205: поле «Имя» при лимите",
        f"len={result['len']}, border={result['border']}, radius={result['borderRadius']}",
        f"boxShadow={result['boxShadow'][:80]}",
        f"Дата: {NOW}"
    ])

    rec(205, "name_limit_border", "CHECKING",
        f"len={result['len']}, border={result['border']}, radius={result['borderRadius']}")


def check_211(page):
    """#211 — город 100 символов"""
    goto(page, CFG["register_url"], 600)

    sel = 'input[name="city"]'
    page.fill(sel, "X" * 100)
    page.wait_for_timeout(300)
    page.press(sel, "Y")
    page.wait_for_timeout(300)

    result = page.evaluate("""() => {
        var inp = document.querySelector('input[name="city"]');
        if (!inp) return {error: 'input not found'};
        var cs = getComputedStyle(inp);
        return {
            len: inp.value.length,
            border: cs.borderColor,
            borderRadius: cs.borderRadius,
            borderWidth: cs.borderWidth
        };
    }""")

    snap(page, "ev211_city_limit", 211, [
        f"Дефект #211: поле «Город» при лимите",
        f"len={result['len']}, border={result['border']}, radius={result['borderRadius']}",
        f"Дата: {NOW}"
    ])

    rec(211, "city_limit_border", "CHECKING",
        f"len={result['len']}, border={result['border']}")


# ===================================================================
# MAIN
# ===================================================================
def main():
    print(f"=== Fixed evidence: #13, #56, #205, #211 ===")
    print(f"Output: {OUT}")
    print(f"Started: {NOW}")
    print()

    p, b = launch()
    try:
        ctx = b.new_context(
            viewport={"width": 1280, "height": 900},
            record_video_dir=str(OUT / "videos2"),
            record_video_size={"width": 1280, "height": 900}
        )
        page = ctx.new_page()
        page.set_default_timeout(30000)

        checks = [
            ("#13", check_13),
            ("#56", check_56),
            ("#205", check_205),
            ("#211", check_211),
        ]

        for name, func in checks:
            print(f"\n== {name} ==")
            try:
                func(page)
            except Exception as exc:
                print(f"  ERROR: {str(exc)[:200]}")
                rec(name, "error", "ERROR", str(exc)[:200])

        # Close video
        try:
            video = page.video
            if video:
                video_path = video.path()
                print(f"\n  📹 Video saved: {video_path}")
        except:
            pass

    finally:
        b.close()
        p.stop()

    # Save log
    (OUT / "log2.json").write_text(
        json.dumps(LOG, ensure_ascii=False, indent=1, default=str),
        encoding="utf-8"
    )
    print(f"\nитого: {len(LOG)} записей")
    print(f"Скриншоты: {len(list(OUT.glob('*.png')))}")


if __name__ == "__main__":
    main()
