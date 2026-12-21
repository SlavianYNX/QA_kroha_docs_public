import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import sweep_utils as su
from sweep_utils import CFG, goto, login

JS = """() => [...document.querySelectorAll('main button, main a, main form, main textarea, main input')]
  .map(e => ({tag:e.tagName, type:e.getAttribute('type')||'', name:e.getAttribute('name')||'',
    txt:(e.innerText||e.value||'').replace(/\\s+/g,' ').trim().slice(0,70),
    cls:(e.className||'').toString().slice(0,60),
    href:e.getAttribute('href'), action:e.getAttribute('action')}))
  .filter(x => x.txt || x.href || x.action || x.name)"""

p, br = su.launch()
ctx = br.new_context(viewport={"width": 1280, "height": 720}, ignore_https_errors=True)
pg = ctx.new_page()
pg.set_default_timeout(12000)
login(pg, "buyer")
for u, label in [(CFG["account_url"] + "?tab=purchases", "purchases"),
                 ("https://cu890693.tw1.ru/order.php?id=4", "order4"),
                 ("https://cu890693.tw1.ru/order.php?id=3", "order3")]:
    goto(pg, u, 700)
    html = pg.evaluate("() => document.documentElement.outerHTML")
    out = Path(__file__).parent / "results" / f"probe_{label}.html"
    out.write_text(html, encoding="utf-8")
    print("====", label, pg.url)
    for b in pg.evaluate(JS):
        print("  ", b)
ctx.close()
br.close()
p.stop()
