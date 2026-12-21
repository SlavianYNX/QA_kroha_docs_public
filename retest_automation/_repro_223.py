"""Воспроизведение ERROR #223/#224: точная копия пути g4 с теми же таймингами."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from sweep_utils import CFG, goto, has, launch, login  # noqa: E402

PURCHASES = CFG["account_url"] + "?tab=purchases"
BASE_ORIGIN = CFG["base_url"].split("/index.php")[0]

pw, br = launch()
ctx = br.new_context(viewport={"width": 1280, "height": 720}, ignore_https_errors=True)
ctx.set_default_timeout(15000)
bp = ctx.new_page()
bp.set_default_timeout(8000)  # как в g4
try:
    print("login:", login(bp, "buyer"))
    goto(bp, PURCHASES, 600)
    hrefs = bp.evaluate("""() => [...document.querySelectorAll('a.order-row')]
        .map(a => a.getAttribute('href')).filter(Boolean)""")
    urls = [h if h.startswith("http") else BASE_ORIGIN + "/" + h.lstrip("/") for h in hrefs[:8]]
    print("urls:", urls)

    # --- _find_return_form дословно ---
    return_url = None
    for url in urls:
        goto(bp, url, 400)
        print(f"-- {url} has(textarea)={has(bp, 'textarea[name=comment]')}")
        if has(bp, "textarea[name=comment]"):
            return_url = url
            break
        btn = bp.locator("text=Вернуть деньги")
        print("   btn count:", btn.count())
        if btn.count():
            try:
                btn.first.click(timeout=2000)
                bp.wait_for_timeout(350)
            except Exception as e:
                print("   click err:", str(e)[:100])
            if has(bp, "textarea[name=comment]"):
                return_url = url
                break
    print("return_url:", return_url)

    if return_url:
        # --- #223 дословно ---
        goto(bp, return_url, 400)
        btn = bp.locator("text=Вернуть деньги")
        if btn.count() and not has(bp, "textarea[name=comment]"):
            btn.first.click()
            bp.wait_for_timeout(300)
        ta = bp.locator("textarea[name=comment]").first
        try:
            ta.wait_for(state="visible", timeout=5000)
            print("textarea ВИДИМА")
            all_ta = bp.evaluate("""() => [...document.querySelectorAll('textarea[name=comment]')]
                .map(t => ({visible: !!(t.offsetParent !== null && t.getBoundingClientRect().width),
                            html: t.outerHTML.slice(0,120)}))""")
            print("все textarea[name=comment]:", all_ta)
        except Exception as e:
            print("ERROR воспроизведён:", str(e)[:400])
            dump = bp.evaluate("""() => [...document.querySelectorAll('textarea[name=comment]')]
                .map(t => ({visible: !!(t.offsetParent !== null && t.getBoundingClientRect().width),
                            rect: (() => { const r = t.getBoundingClientRect();
                                return [Math.round(r.x),Math.round(r.y),Math.round(r.width),Math.round(r.height)]; })(),
                            display: getComputedStyle(t).display,
                            html: t.outerHTML.slice(0,200),
                            parent: t.parentElement ? t.parentElement.outerHTML.slice(0,200) : ''}))""")
            print("все textarea:", dump)
            print("URL:", bp.url)
            bp.screenshot(path=str(Path(__file__).parent / "results" / "sweep" / "diag_223_repro.png"))
finally:
    ctx.close()
    br.close()
    pw.stop()
