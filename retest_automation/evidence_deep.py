#!/usr/bin/env python3
"""Фактическая проверка спорных утверждений из market-tester-report-2026-12-12.

Скриншоты + видео каждого сценария.
"""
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
# #13 — Регистрация с паролем tttttttt
# ===================================================================
def check_13(page):
    """Утверждение: 'Не баг. Серверная проверка требует длину и 3 вида символов'"""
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
    snap(page, "ev13_before", 13, [
        f"Дефект #13: пароль tttttttt (8 симв., только строчные)",
        f"Подсказки требований: см. скриншот",
        f"Дата: {NOW}"
    ])

    sub = page.locator("form:has(input[name=password2]) button[type=submit]").first
    sub.click()
    page.wait_for_timeout(3000)

    # Check results
    pwd_err = page.evaluate("""() => {
        const errs = [...document.querySelectorAll('.field-error,.alert,[role=alert],[id*=error],[class*=error-text])];
        return errs.filter(e => e.getBoundingClientRect().width && e.innerText.trim())
            .map(e => e.innerText.trim())
            .filter(e => e.includes('Пароль'));
    }""")

    txt = body_text(page, 9000)
    created = "kabinet" in page.url or "account" in page.url or "добро пожаловать" in txt.lower()
    status_code = page.evaluate("() => document.querySelector('#status-code')?.innerText || 'unknown'")

    snap(page, "ev13_after", 13, [
        f"Дефект #13: результат отправки",
        f"URL: {page.url}",
        f"Аккаунт создан: {created}",
        f"Ошибка по паролю: {pwd_err[:2]}",
        f"Дата: {NOW}"
    ])

    verdict = "REGISTRATION PASSED" if created else "REGISTRATION BLOCKED"
    rec(13, "password_validation", verdict,
        f"created={created}, pwd_err={pwd_err[:2]}, url={page.url}")


# ===================================================================
# #14 — .jfif принимается, .png нет
# ===================================================================
def check_14(page):
    """Утверждение: 'Само по себе не баг. Проверяется содержимое файла'"""
    goto(page, CFG["base_url"], 600)

    # Check if there's a listing with .jfif
    snap(page, "ev14_catalog", 14, [
        f"Дефект #14: проверка форматов фото",
        f"URL: {page.url}",
        f"Дата: {NOW}"
    ])

    # Check file type validation by looking at upload form
    # Navigate to create listing
    page.click('a:has-text("Разместить"), button:has-text("Разместить")')
    page.wait_for_timeout(1000)

    snap(page, "ev14_upload_form", 14, [
        f"Дефект #14: форма размещения",
        f"URL: {page.url}",
        f"Дата: {NOW}"
    ])

    # Check what file types are accepted
    accepted = page.evaluate("""() => {
        const inp = document.querySelector('input[type="file"]');
        if (!inp) return 'no file input';
        return inp.accept || 'no accept attribute';
    }""")

    rec(14, "file_type_validation", "CHECKING",
        f"accept attribute: {accepted}")


# ===================================================================
# #56 — «Загружаем форму…» остаётся
# ===================================================================
def check_56(page):
    """Утверждение: 'Формы загрузились'"""
    goto(page, CFG["base_url"], 600)

    # Open create listing
    page.click('a:has-text("Разместить"), button:has-text("Разместить")')
    page.wait_for_timeout(1500)

    snap(page, "ev56_loading", 56, [
        f"Дефект #56: окно размещения",
        f"URL: {page.url}",
        f"Дата: {NOW}"
    ])

    # Check if loading message is still visible
    loading_text = page.evaluate("""() => {
        const els = [...document.querySelectorAll('*')];
        return els.filter(e => e.innerText.includes('Загружаем'))
            .map(e => e.innerText.trim())
            .slice(0, 3);
    }""")

    snap(page, "ev56_after", 56, [
        f"Дефект #56: после ожидания",
        f"Loading messages: {loading_text}",
        f"URL: {page.url}",
        f"Дата: {NOW}"
    ])

    rec(56, "loading_message", "CHECKING",
        f"loading_messages={loading_text[:3]}")


# ===================================================================
# #113 — Проданное объявление недоступно
# ===================================================================
def check_113(page):
    """Утверждение: 'Нет скриншотов'"""
    goto(page, CFG["base_url"], 600)

    # Find sold listing
    snap(page, "ev113_catalog", 113, [
        f"Дефект #113: каталог",
        f"URL: {page.url}",
        f"Дата: {NOW}"
    ])

    # Click on any listing
    listing = page.locator('a:has-text("Смотреть"), a:has-text("Подробнее")').first
    if listing.count():
        listing.click()
        page.wait_for_timeout(2000)

        snap(page, "ev113_listing", 113, [
            f"Дефект #113: страница объявления",
            f"URL: {page.url}",
            f"Дата: {NOW}"
        ])

        rec(113, "listing_page", "CHECKING",
            f"URL: {page.url}")


# ===================================================================
# #198 — Аватар не обновляется
# ===================================================================
def check_198(page):
    """Утверждение: 'Нет скриншотов'"""
    goto(page, CFG["base_url"], 600)

    # Login
    login(page, "admin")
    page.wait_for_timeout(1000)

    # Check avatar in header
    header_avatar = page.evaluate("""() => {
        const img = document.querySelector('header img.avatar, .header-avatar img, .nav-avatar img');
        return img ? img.src : 'no avatar in header';
    }""")

    snap(page, "ev198_header", 198, [
        f"Дефект #198: аватар в шапке",
        f"Avatar URL: {header_avatar[:100]}",
        f"Дата: {NOW}"
    ])

    # Go to settings
    goto(page, CFG["base_url"] + "account.php?tab=settings", 600)

    settings_avatar = page.evaluate("""() => {
        const img = document.querySelector('#avatar-preview img, .avatar-preview img, [id*=avatar] img');
        return img ? img.src : 'no avatar in settings';
    }""")

    snap(page, "ev198_settings", 198, [
        f"Дефект #198: аватар в настройках",
        f"Avatar URL: {settings_avatar[:100]}",
        f"Дата: {NOW}"
    ])

    rec(198, "avatar_update", "CHECKING",
        f"header={header_avatar[:60]}, settings={settings_avatar[:60]}")


# ===================================================================
# #205-216 — Красные рамки при достижении лимита
# ===================================================================
def check_205(page):
    """Утверждение: 'Проверялся цвет рамки'"""
    goto(page, CFG["register_url"], 600)

    # Check name field (limit 100)
    sel = 'input[name="name"]'
    page.fill(sel, "X" * 100)
    page.wait_for_timeout(300)
    page.press(sel, "Y")
    page.wait_for_timeout(300)

    border = page.evaluate("""() => {
        const inp = document.querySelector('input[name="name"]');
        return {
            len: inp.value.length,
            border: getComputedStyle(inp).borderColor,
            borderRadius: getComputedStyle(inp).borderRadius,
            boxShadow: getComputedStyle(inp).boxShadow
        };
    }""")

    snap(page, "ev205_name_limit", 205, [
        f"Дефект #205: поле «Имя» при лимите",
        f"len={border['len']}, border={border['border']}, radius={border['borderRadius']}, shadow={border['boxShadow'][:50]}",
        f"Дата: {NOW}"
    ])

    rec(205, "name_limit_border", "CHECKING",
        f"len={border['len']}, border={border['border']}")


def check_210(page):
    """#210 — описание 5001 символ"""
    goto(page, CFG["register_url"], 600)

    # Check description field (limit 5000)
    # Need to be on post form
    goto(page, CFG["base_url"] + "post.php", 600)

    desc_sel = 'textarea[name="description"], textarea[name="desc"], input[name="description"]'
    desc = page.locator(desc_sel).first
    if desc.count():
        desc.fill("X" * 5000)
        page.wait_for_timeout(300)
        desc.press("y")
        page.wait_for_timeout(300)

        result = desc.evaluate("""() => {
            const inp = this;
            return {
                len: inp.value.length,
                border: getComputedStyle(inp).borderColor,
                borderRadius: getComputedStyle(inp).borderRadius
            };
        }""")

        snap(page, "ev210_desc_limit", 210, [
            f"Дефект #210: описание при лимите",
            f"len={result['len']}, border={result['border']}",
            f"Дата: {NOW}"
        ])

        rec(210, "desc_limit_border", "CHECKING",
            f"len={result['len']}, border={result['border']}")
    else:
        rec(210, "desc_limit_border", "SKIPPED", "description field not found")


# ===================================================================
# #237 — Встраивание в iframe
# ===================================================================
def check_237(page):
    """Утверждение: 'Возможность встраивания пока не подтверждена'"""
    goto(page, CFG["base_url"], 600)

    # Check X-Frame-Options
    xfo = page.evaluate("""() => {
        return document.querySelector('meta[name="x-frame-options"]')?.content || 'not set';
    }""")

    snap(page, "ev237_main", 237, [
        f"Дефект #237: проверка iframe",
        f"X-Frame-Options: {xfo}",
        f"URL: {page.url}",
        f"Дата: {NOW}"
    ])

    rec(237, "iframe_check", "CHECKING",
        f"x-frame-options={xfo}")


# ===================================================================
# #241 — page=9999 → HTTP 200
# ===================================================================
def check_241(page):
    """Утверждение: 'HTTP 200 и размер страницы не устанавливают ошибку'"""
    goto(page, CFG["base_url"] + "?page=9999", 600)

    status = page.evaluate("""() => {
        return {
            url: window.location.href,
            title: document.title,
            bodyLen: document.body.innerText.length
        };
    }""")

    snap(page, "ev241_page9999", 241, [
        f"Дефект #241: page=9999",
        f"URL: {status['url']}",
        f"Title: {status['title']}",
        f"Body text length: {status['bodyLen']}",
        f"Дата: {NOW}"
    ])

    rec(241, "page_9999", "CHECKING",
        f"title={status['title'][:50]}, bodyLen={status['bodyLen']}")


# ===================================================================
# #243 — H1 на странице регистрации
# ===================================================================
def check_243(page):
    """Утверждение: 'В поп-апе предусмотрен H2 «Регистрация»'"""
    goto(page, CFG["base_url"] + "register.php", 600)

    headings = page.evaluate("""() => {
        return [...document.querySelectorAll('h1,h2,h3')]
            .filter(h => h.getBoundingClientRect().width)
            .map(h => ({tag: h.tagName, text: h.innerText.trim().slice(0, 50)}));
    }""")

    snap(page, "ev243_register", 243, [
        f"Дефект #243: заголовки на странице регистрации",
        f"Headings: {json.dumps(headings, ensure_ascii=False)}",
        f"URL: {page.url}",
        f"Дата: {NOW}"
    ])

    has_h1 = any(h['tag'] == 'H1' for h in headings)
    rec(243, "register_headings", "CHECKING",
        f"has_h1={has_h1}, headings={json.dumps(headings, ensure_ascii=False)}")


# ===================================================================
# #234 — Кроппер отсутствует
# ===================================================================
def check_234(page):
    """Утверждение: 'Предусмотрен показ фотографии целиком'"""
    goto(page, CFG["base_url"] + "post.php", 600)

    # Check for crop controls
    crop_controls = page.evaluate("""() => {
        const hasCrop = document.querySelector('[id*=crop], [class*=crop], [id*=zoom], [class*=zoom]');
        const hasRotate = document.querySelector('[id*=rotate], [class*=rotate]');
        const previews = document.querySelectorAll('[id*=preview], [class*=preview]');
        return {
            hasCrop: !!hasCrop,
            hasRotate: !!hasRotate,
            previewCount: previews.length,
            previewIds: [...previews].map(p => p.id || p.className).slice(0, 5)
        };
    }""")

    snap(page, "ev234_crop", 234, [
        f"Дефект #234: редактор кадрирования",
        f"hasCrop={crop_controls['hasCrop']}, hasRotate={crop_controls['hasRotate']}",
        f"previewCount={crop_controls['previewCount']}",
        f"Дата: {NOW}"
    ])

    rec(234, "crop_editor", "CHECKING",
        f"hasCrop={crop_controls['hasCrop']}, hasRotate={crop_controls['hasRotate']}")


# ===================================================================
# MAIN
# ===================================================================
def main():
    print(f"=== Deep evidence collection for market-tester-report ===")
    print(f"Output: {OUT}")
    print(f"Started: {NOW}")
    print()

    p, b = launch()
    try:
        ctx = b.new_context(
            viewport={"width": 1280, "height": 900},
            record_video_dir=str(OUT / "videos"),
            record_video_size={"width": 1280, "height": 900}
        )
        page = ctx.new_page()
        page.set_default_timeout(30000)

        checks = [
            ("#13", check_13),
            ("#14", check_14),
            ("#56", check_56),
            ("#113", check_113),
            ("#198", check_198),
            ("#205", check_205),
            ("#210", check_210),
            ("#237", check_237),
            ("#241", check_241),
            ("#243", check_243),
            ("#234", check_234),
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
    (OUT / "log.json").write_text(
        json.dumps(LOG, ensure_ascii=False, indent=1, default=str),
        encoding="utf-8"
    )
    print(f"\nитого: {len(LOG)} записей")
    print(f"Скриншоты: {len(list(OUT.glob('*.png')))}")
    print(f"Видео: {len(list((OUT / 'videos').glob('*.webm')))}")


if __name__ == "__main__":
    main()
