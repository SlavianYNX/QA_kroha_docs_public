import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from sweep_utils import CFG, launch, login, shot  # noqa: E402

out = {}
p, browser = launch()
try:
    for vp in [(1280, 720), (1920, 1080)]:
        ctx = browser.new_context(viewport={"width": vp[0], "height": vp[1]},
                                  ignore_https_errors=True)
        ctx.set_default_timeout(20000)
        pg = ctx.new_page()
        login(pg, "anna")
        pg.goto(CFG["account_url"] + "?tab=messages&id=7", wait_until="domcontentloaded",
                timeout=30000)
        pg.wait_for_timeout(1200)
        out[f"chat_{vp[0]}"] = pg.evaluate(r"""() => {
          const info = document.querySelector('.chat-user-info');
          const name = document.querySelector('.chat-user-name');
          const user = document.querySelector('.chat-user');
          const head = document.querySelector('.chat-head');
          const g = e => { if (!e) return null; const r = e.getBoundingClientRect();
            const cs = getComputedStyle(e);
            return {x: Math.round(r.left), right: Math.round(r.right), w: Math.round(r.width),
                    h: Math.round(r.height), sw: e.scrollWidth, cw: e.clientWidth,
                    disp: cs.display, vis: cs.visibility, ow: cs.overflowX,
                    ws: cs.whiteSpace, toh: cs.textOverflow}; };
          name.textContent = 'А'.repeat(110);
          return {head: g(head), user: g(user), info: g(info), name: g(name),
                  doc: {sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth}};
        }""")
        shot(pg, f"probe1221_chat_{vp[0]}x{vp[1]}")
        ctx.close()
finally:
    browser.close()
    p.stop()
Path(Path(__file__).parent / "results" / "layout_probe_1221_h.json").write_text(
    json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
print(json.dumps(out, ensure_ascii=False, indent=1))
