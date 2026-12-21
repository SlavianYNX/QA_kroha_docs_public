#!/usr/bin/env python3
"""Переснимок ev_urls_post с каноническим post.php (старый кадр был со склейкой
base_url + 'post.php' -> index.php?post -> 404)."""
import json
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_utils import launch, goto, CFG  # noqa: E402

OUT = Path(__file__).resolve().parent / "results" / "evidence_1212_deep"
NOW = datetime.now().strftime("%d.%m.%Y %H:%M:%S")


def main():
    p, b = launch()
    try:
        page = b.new_context(viewport={"width": 1280, "height": 900}).new_page()
        page.set_default_timeout(30000)
        url = CFG["post_url"]
        for i in range(6):
            try:
                goto(page, url, 2500)
                break
            except Exception as e:
                print(f"goto retry {i}: {str(e)[:60]}")
        final = page.url
        title = page.title()
        banner = (f"post_url из config.yaml: {url}\n"
                  f"→ {final}\nTitle: {title}\nДата: {NOW}")
        page.evaluate("""(t) => {
            let b = document.getElementById('qa-ev-banner');
            if (!b) {
                b = document.createElement('div');
                b.id = 'qa-ev-banner';
                b.style.cssText = 'position:fixed;left:8px;top:8px;'
                    + 'z-index:2147483647;background:rgba(0,0,0,.9);color:#fff;'
                    + 'font:12px/1.4 monospace;padding:8px 12px;border-radius:6px;'
                    + 'max-width:90vw;white-space:pre-wrap;pointer-events:none;';
                document.body.appendChild(b);
            }
            b.textContent = t;
        }""", banner)
        page.wait_for_timeout(500)
        out = OUT / "ev_urls_post_fixed.png"
        page.screenshot(path=str(out))
        rec = {"defect": 0, "name": "ev_urls_post_fixed", "url_cfg": url,
               "url_final": final, "title": title, "at": NOW,
               "note": "заменяет ev_urls_post.png (там была склейка "
                       "base_url+post.php -> index.php?post -> 404)"}
        (OUT / "ev_urls_post_fixed.json").write_text(
            json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
        print(f"shot {out.name} ({out.stat().st_size} B) | {final} | {title}")
    finally:
        b.close()
        p.stop()


if __name__ == "__main__":
    main()
