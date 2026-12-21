import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from playwright.sync_api import sync_playwright

from market import settings
from market.pages.auth import AuthPage


def dump(page, label):
    info = page.evaluate("""() => {
        const f = document.querySelector('.card-fav');
        const out = {fav: null, pages: [], items: document.querySelectorAll('.card').length};
        if (f) out.fav = {outer: f.outerHTML.slice(0, 600),
                         attrs: [...f.attributes].map(a => [a.name, a.value])};
        out.pages = [...document.querySelectorAll('a[href*=page]')].map(a => a.getAttribute('href')).slice(0, 6);
        const pager = document.querySelector('.pagination, .pager, nav');
        out.pagerHtml = pager ? pager.outerHTML.slice(0, 400) : '';
        return out; }""")
    print("==", label, page.url)
    print(json.dumps(info, ensure_ascii=False, indent=1)[:2500])


with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport=settings.VIEWPORT, ignore_https_errors=True)
    p = ctx.new_page()
    p.goto(settings.BASE_URL, wait_until="domcontentloaded")
    p.wait_for_timeout(800)
    dump(p, "guest all")

    p.goto(settings.BASE_URL.replace("index.php", "index.php?type=items"), wait_until="domcontentloaded")
    p.wait_for_timeout(800)
    dump(p, "items")

    p.goto(settings.BASE_URL.replace("index.php", "index.php?type=items&used=1"), wait_until="domcontentloaded")
    p.wait_for_timeout(800)
    dump(p, "items used=1")

    AuthPage(p).login_as("B")
    p.goto(settings.BASE_URL.replace("index.php", "index.php?type=all"), wait_until="domcontentloaded")
    p.wait_for_timeout(900)
    dump(p, "B all")
    f = p.locator(".card-fav").first
    if f.count():
        f.click()
        p.wait_for_timeout(900)
        dump(p, "B after click")
    ctx.close()
    b.close()
