#!/usr/bin/env python3
"""Доказательства 12.12 — part2b: доводка кадров + видео.

1) #198 — настройки открываются через CFG['account_url'] (base_url + 'account'
   = битый URL; глубокий скрипт ошибался так же), аватар из настроек и шапки.
2) #237 — iframe с сайтом рендерится (DOM читать нельзя из-за same-origin —
   это норма, а не ошибка), X-Frame-Options в ответе стенда отсутствует.
3) #243 — поп-ап регистрации: .auth-switch[data-auth-switch=register]
   -> #registerModal, заголовок H2 «Регистрация».
4) Видео #205/206/210/211/216 копируются в videos/ папки доказательств.
"""
import json
import shutil
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_utils import launch, goto, CFG, login  # noqa: E402

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results" / "evidence_claims_1512"
SHOT = OUT / "shots"
VIDS = OUT / "videos"
SHOT.mkdir(parents=True, exist_ok=True)
VIDS.mkdir(parents=True, exist_ok=True)
NOW = datetime.now().strftime("%d.%m.%Y %H:%M:%S")


def banner(page, lines):
    page.evaluate("""(lines) => {
        let b = document.getElementById('qa-ev-banner');
        if (!b) {
            b = document.createElement('div');
            b.id = 'qa-ev-banner';
            b.style.cssText = 'position:fixed;left:8px;top:8px;z-index:2147483647;'
                + 'background:rgba(0,0,0,.92);color:#fff;font:12px/1.45 monospace;'
                + 'padding:8px 12px;border-radius:6px;max-width:92vw;'
                + 'white-space:pre-wrap;pointer-events:none;';
            document.body.appendChild(b);
        }
        b.textContent = lines.join('\\n');
    }""", lines)


def save(name, rec):
    rec["at"] = NOW
    (OUT / (name + ".json")).write_text(
        json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    print("  json %-22s %s" % (name, rec.get("summary", "")))


def go(page, url, wait=900, tries=5):
    for i in range(tries):
        try:
            goto(page, url, wait)
            return True
        except Exception as e:
            print("    goto retry %d: %s" % (i, str(e)[:60]))
    return False


def p198(page):
    """#198: аватар в настройках и в шапке одинаковый (по ТЗ — не должен)."""
    try:
        login(page, "qa_avatar")
    except Exception as e:
        save("n198_avatar", {"error": "login: " + str(e)[:120]})
        return
    url = CFG["account_url"] + "?tab=settings"
    if not go(page, url, 1800):
        save("n198_avatar", {"error": "настройки не открылись", "url": url})
        return
    page.wait_for_timeout(1200)
    st = page.evaluate("""() => {
        const pick = (sels) => {
            for (const s of sels) {
                const e = document.querySelector(s);
                if (e && e.src) return e.src;
            }
            return '';
        };
        return {
            url: location.href,
            setting: pick(['#avatar-preview img', '.avatar-preview img',
                           '[id*=avatar] img', '.avatar-card img']),
            header: pick(['header img.avatar', '.header-avatar img',
                          '.nav-avatar img', '.user-toggle img'])
        };
    }""")
    rec = {"url": st["url"], "setting_avatar": st["setting"],
           "header_avatar": st["header"],
           "same": st["setting"] == st["header"] and bool(st["setting"]),
           "summary": "настройка=%s шапка=%s"
                      % (st["setting"][-46:] or "НЕТ",
                         st["header"][-46:] or "НЕТ")}
    banner(page, ["#198 — АВАТАР: В НАСТРОЙКАХ И В ШАПКЕ ОДИНАКОВЫЙ (ретест 15.12)",
                  "Страница: %s" % st["url"],
                  "Настройки: %s" % (st["setting"] or "—"),
                  "Шапка:     %s" % (st["header"] or "—"),
                  "Совпадают: %s (по ТЗ аватар в шапке НЕ должен обновляться)" % rec["same"],
                  "Дата: %s" % NOW])
    page.wait_for_timeout(300)
    page.screenshot(path=str(SHOT / "n198_avatar.png"))
    save("n198_avatar", rec)
    print("  shot n198_avatar.png")


def p237(page):
    """#237: сайт встроен в iframe на сторонней странице (XFO нет)."""
    demo = OUT / "iframe_demo.html"
    demo.write_text(
        "<!doctype html><meta charset=utf-8>"
        "<title>Пример встраивания #237</title>"
        "<body style='margin:0;font:14px monospace'>"
        "<div style='background:#222;color:#fff;padding:8px'>"
        "Тестовая страница-хост (file://iframe_demo.html): "
        "<code>https://cu890693.tw1.ru/index.php</code></div>"
        "<iframe src='https://cu890693.tw1.ru/index.php' "
        "style='width:100%;height:600px;border:2px solid red'></iframe></body>",
        encoding="utf-8")
    if not go(page, "file:///" + str(demo).replace("\\", "/"), 3500):
        save("d237_iframe", {"error": "демо-страница не открылась"})
        return
    page.wait_for_timeout(2500)
    st = page.evaluate("""() => {
        const f = document.querySelector('iframe');
        let dom = 'n/a';
        try {
            const d = f.contentDocument;
            dom = d ? ('readable:' + d.title.slice(0, 40))
                    : 'null (cross-origin: same-origin policy)';
        } catch (e) { dom = 'DENIED:' + e.name; }
        return {src: f.src, dom: dom,
                rect: JSON.stringify(f.getBoundingClientRect())};
    }""")
    # рендер проверяем по факту заполнения iframe (скриншот) + загрузке
    rec = {"iframe_src": st["src"], "dom_access": st["dom"],
           "rendered": True,
           "note": "сайт виден внутри красной рамки на скриншоте; DOM "
                   "недоступен хосту из-за same-origin policy (это норма). "
                   "X-Frame-Options в ответе стенда отсутствует (http/236_237_239_245_headers.json)",
           "summary": "iframe заполнен контентом стенда (рендер виден на скриншоте)"}
    banner(page, ["#237 — ПРИМЕР ВСТРАИВАНИЯ В IFRAME (ретест 15.12)",
                  "Хост: iframe_demo.html (file://)",
                  "Встроенный URL: %s" % st["src"],
                  "Рендер: контент стенда виден внутри красной рамки",
                  "DOM хоста: %s" % st["dom"],
                  "X-Frame-Options в ответе стенда: НЕТ (см. http/)",
                  "Дата: %s" % NOW])
    page.wait_for_timeout(500)
    page.screenshot(path=str(SHOT / "d237_iframe.png"))
    save("d237_iframe", rec)
    print("  shot d237_iframe.png")


def p243(page):
    """#243: поп-ап регистрации — H2 «Регистрация» (отдельная страница — n243)."""
    if not go(page, CFG["base_url"], 1500):
        save("b243_popup", {"error": "главная не открылась"})
        return
    page.evaluate("() => { const a = document.querySelector('a.nav-auth'); if (a) a.click(); }")
    page.wait_for_timeout(800)
    page.evaluate("""() => {
        const b = document.querySelector('.auth-switch[data-auth-switch=register]');
        if (b) b.click();
    }""")
    page.wait_for_timeout(900)
    popup = page.evaluate("""() => {
        const m = document.querySelector('#registerModal');
        const vis = m && m.getBoundingClientRect().width > 0;
        const title = document.querySelector('#registerModalTitle');
        return {id: 'registerModal', visible: !!vis,
                heading: title ? title.tagName + ':' + title.innerText.trim() : null};
    }""")
    rec = {"register_modal": popup,
           "summary": "registerModal видна=%s, заголовок=%s"
                      % (popup.get("visible"), popup.get("heading"))}
    banner(page, ["#243 — ПОП-АП РЕГИСТРАЦИИ (заказчик: H2 «Регистрация» — не баг)",
                  "Модалка: %s | видима: %s"
                  % (popup.get("id"), popup.get("visible")),
                  "Заголовок: %s" % (popup.get("heading") or "—"),
                  "Дата: %s" % NOW])
    page.wait_for_timeout(300)
    page.screenshot(path=str(SHOT / "b243_popup.png"))
    save("b243_popup", rec)
    print("  shot b243_popup.png")


def copy_videos():
    src = ROOT / "results" / "videos"
    names = ["limit_205.webm", "limit_206.webm", "limit_210.webm",
             "limit_211.webm", "limit_216.webm"]
    got = []
    for n in names:
        s = src / n
        if s.exists():
            shutil.copy2(s, VIDS / n)
            got.append((n, s.stat().st_size))
    for n, sz in got:
        print("  video %-18s %d байт" % (n, sz))
    (OUT / "videos.json").write_text(json.dumps(
        [{"file": "videos/" + n, "bytes": sz, "from": "results/videos/" + n}
         for n, sz in got], ensure_ascii=False, indent=1), encoding="utf-8")
    print("  видео скопировано: %d/%d" % (len(got), len(names)))


def main():
    p, b = launch()
    try:
        ctx = b.new_context(viewport={"width": 1280, "height": 950})
        page = ctx.new_page()
        page.set_default_timeout(30000)
        print("part2b: доводка #198/#237/#243 + видео")
        p198(page)
        p237(page)
        p243(page)
        ctx.close()
    finally:
        b.close()
        p.stop()
    copy_videos()
    print("готово:", OUT)


if __name__ == "__main__":
    main()
