#!/usr/bin/env python3
"""#13: что реально видно в UI после отправки формы со слабым паролем."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_utils import launch, goto, CFG  # noqa: E402

FORM = "form:has(input[name=password2])"


def main():
    p, b = launch()
    try:
        page = b.new_context(viewport={"width": 1280, "height": 900}).new_page()
        page.set_default_timeout(30000)
        goto(page, CFG["register_url"], 800)
        page.fill(FORM + " input[name=name]", "Тест Уи")
        page.fill(FORM + " input[name=email]",
                  "ui13%d@kroha.test" % int(time.time()))
        page.fill(FORM + " input[name=city]", "Москва")
        page.fill(FORM + " input[name=password]", "tttttttt")
        page.fill(FORM + " input[name=password2]", "tttttttt")
        agree = page.locator(FORM + " input[name=agree]:visible")
        if agree.count():
            agree.first.check()
        page.click(FORM + " button[type=submit]")
        waited = 0
        for target in (1, 2, 4, 6, 9, 12):
            page.wait_for_timeout((target - waited) * 1000)
            waited = target
            info = page.evaluate("""() => {
                const vis = e => {
                    const r = e.getBoundingClientRect();
                    return r.width && r.height && getComputedStyle(e).visibility !== 'hidden';
                };
                const grab = sel => [...document.querySelectorAll(sel)]
                    .filter(vis).map(e => (e.innerText || '').trim().slice(0, 200))
                    .filter(Boolean);
                const rate = [...document.querySelectorAll('*')].filter(vis)
                    .find(e => e.children.length === 0
                        && (e.textContent || '').includes('Слишком много регистраций'));
                return {
                    url: location.href,
                    errors: grab('.field-error, .error, [role=alert], .alert, .has-error'),
                    rate_html: rate ? (rate.parentElement
                        ? rate.parentElement.outerHTML.slice(0, 400)
                        : rate.outerHTML.slice(0, 400)) : null,
                    form_visible: [...document.querySelectorAll('%s')].some(vis)
                };
            }""" % FORM)
            print(target, "s ->", info)
    finally:
        b.close()
        p.stop()


if __name__ == "__main__":
    main()
