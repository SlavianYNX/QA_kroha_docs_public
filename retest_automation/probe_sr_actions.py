#!/usr/bin/env python3
"""#142/#143/#144: реальные действия модератора с отзывом о сайте id=19.

Только на тестовых данных (anna id=22, site_review id=19).
Фиксируем статус в БД до/после каждого действия и то, что видно в UI.
"""
import json
import sys

import pma_query
import sweep_utils as su
from sweep_utils import OUT, body_text, goto, shot

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ORIGIN = su.CFG["base_url"].split("/index.php")[0]
ADMIN = ORIGIN + "/admin.php"
ACCOUNT = su.CFG["account_url"]
RESULT = OUT / "probe_sr_actions.json"
SR_ID = 19
NEW_TEXT = "Ретест #142: текст и рейтинг изменены модератором 30.11.2026."


def status(sr_id=SR_ID):
    heads, rows = pma_query.run(
        f"SELECT id, status, rating, text, moderated_by, published_at "
        f"FROM site_reviews WHERE id={sr_id}")
    if not rows:
        return {}
    cells = rows[-1][-len(heads):]
    return dict(zip(heads, cells))


def open_tab(page):
    goto(page, ADMIN, 450)
    link = page.locator("a:has-text('Отзывы о сайте')").first
    if link.count():
        link.click(timeout=5000)
        page.wait_for_timeout(650)
    return "Все отзывы" in body_text(page, 4000)


def form(page, sr_id, marker):
    return page.locator(
        f'form:has(input[name=sr_id][value="{sr_id}"]):has({marker})').first


def dump_forms(page, sr_id):
    return page.evaluate("""(id) => [...document.querySelectorAll('form')]
      .filter(f => [...f.querySelectorAll('input[name=sr_id]')]
                   .some(i => i.value === String(id)))
      .map(f => ({html: f.outerHTML.slice(0, 1200)}))""", sr_id)


def main():
    pw, br = su.launch()
    out = {"before": status()}
    try:
        ctx = br.new_context(viewport={"width": 1280, "height": 900},
                             ignore_https_errors=True)
        p = ctx.new_page()
        p.set_default_timeout(12000)
        print("login qa_moderator:", su.login(p, "qa_moderator"))
        ok = open_tab(p)
        out["tab_open"] = ok
        out["forms_before"] = dump_forms(p, SR_ID)
        out["url"] = p.url

        # --- #143: публикация ---
        pub = form(p, SR_ID, 'button[name=action][value="sr_publish"]')
        out["publish_found"] = pub.count() > 0
        if pub.count():
            pub.locator('button[name=action][value="sr_publish"]').first.click()
            p.wait_for_timeout(900)
        out["after_publish"] = status()
        out["publish_ui"] = body_text(p, 6000)[:2500]
        out["publish_shot"] = shot(p, "sr_after_publish")
        out["forms_published"] = dump_forms(p, SR_ID)

        # --- #142: редактирование текста и рейтинга ---
        # Форма спрятана в <details class="faq-edit"> — сначала раскрываем.
        opened = p.evaluate("""(id) => {
          const f=[...document.querySelectorAll('form')].find(x =>
            [...x.querySelectorAll('input[name=sr_id]')].some(i=>i.value===String(id)) &&
            [...x.querySelectorAll('input[name=action]')].some(i=>i.value==='sr_update'));
          const d=f && f.closest('details');
          if(!d) return false;
          d.open = true;
          return true;
        }""", SR_ID)
        out["edit_details_opened"] = opened
        p.wait_for_timeout(350)
        edit = form(p, SR_ID, 'input[name=action][value="sr_update"]')
        out["edit_found"] = edit.count() > 0
        if edit.count():
            edit.locator('textarea[name=text]').first.fill(NEW_TEXT)
            sel = edit.locator("select[name=rating]").first
            if sel.count():
                sel.select_option("4")
            edit.locator("button[type=submit]").first.click()
            p.wait_for_timeout(900)
        out["after_edit"] = status()
        out["edit_ui"] = body_text(p, 6000)[:2500]
        out["edit_shot"] = shot(p, "sr_after_edit")

        # --- #144: снятие с публикации ---
        p.evaluate("""(id) => {
          document.querySelectorAll('form').forEach(f => {
            if ([...f.querySelectorAll('input[name=sr_id]')]
                  .some(i => i.value === String(id))) {
              let n = f.parentElement;
              while (n && n.tagName !== 'ARTICLE') {
                if (n.tagName === 'DETAILS') n.open = true;
                n = n.parentElement;
              }
            }
          });
        }""", SR_ID)
        p.wait_for_timeout(350)
        unpub_sel = (f'form:has(input[name=sr_id][value="{SR_ID}"]) '
                     f'button[name=action][value="sr_reject"]')
        unpub = p.locator(unpub_sel).first
        out["unpublish_found"] = unpub.count() > 0
        if unpub.count():
            reason = p.locator(
                f'form:has(input[name=sr_id][value="{SR_ID}"]) textarea[name=reason]').first
            if reason.count() and reason.first.is_visible():
                reason.fill("Ретест #144: снятие с публикации модератором.")
            unpub.click(timeout=5000)
            p.wait_for_timeout(900)
        out["after_unpublish"] = status()
        out["unpublish_ui"] = body_text(p, 6000)[:2500]
        out["unpublish_shot"] = shot(p, "sr_after_unpublish")

        # --- вид отзыва для пользователя ---
        ctx2 = br.new_context(viewport={"width": 1280, "height": 900},
                              ignore_https_errors=True)
        p2 = ctx2.new_page()
        p2.set_default_timeout(12000)
        su.login(p2, "anna")
        goto(p2, ACCOUNT + "?tab=reviews&sub=site", 650)
        out["anna_site"] = body_text(p2, 4000)[:2200]
        out["anna_shot"] = shot(p2, "sr_anna_view")
        ctx2.close()
        ctx.close()
    finally:
        br.close()
        pw.stop()
    RESULT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    for k in ("before", "tab_open", "publish_found", "after_publish",
              "edit_found", "after_edit", "unpublish_found", "after_unpublish"):
        print(k, "=", json.dumps(out.get(k), ensure_ascii=False)[:600])
    print("итог:", RESULT)


if __name__ == "__main__":
    main()
