#!/usr/bin/env python3
"""Проба: как открывается поп-ап регистрации (для #243)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_utils import launch, goto, CFG  # noqa: E402

p, b = launch()
try:
    page = b.new_context(viewport={"width": 1280, "height": 950}).new_page()
    goto(page, CFG["base_url"], 1200)
    page.evaluate("() => { const a = document.querySelector('a.nav-auth'); if (a) a.click(); }")
    page.wait_for_timeout(800)
    info = page.evaluate("""() => {
        const out = {modals: [], reg: []};
        document.querySelectorAll('[id*=Modal], .modal').forEach(m => {
            const r = m.getBoundingClientRect();
            out.modals.push({id: m.id, cls: m.className,
                visible: r.width > 0 && r.height > 0,
                display: getComputedStyle(m).display,
                hidden: m.hidden});
        });
        document.querySelectorAll('#loginModal a, #loginModal button, ' +
            'a, button, [role=button]').forEach(e => {
            const t = (e.innerText || '').trim();
            if (/регистр|создать аккаунт|нет аккаунт/i.test(t)) {
                out.reg.push({tag: e.tagName, id: e.id, cls: e.className,
                    text: t.slice(0, 60), href: e.getAttribute('href'),
                    onclick: (e.getAttribute('onclick') || '').slice(0, 80),
                    data: JSON.stringify(e.dataset).slice(0, 80)});
            }
        });
        const lm = document.querySelector('#loginModal');
        out.login_html = lm ? lm.innerHTML.slice(0, 1200) : null;
        return out;
    }""")
    print("modals:", info["modals"])
    print("reg elements:")
    for r in info["reg"][:12]:
        print("  ", r)
    print("loginModal html:", (info["login_html"] or "")[:900])
finally:
    b.close()
    p.stop()
