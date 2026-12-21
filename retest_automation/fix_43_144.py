#!/usr/bin/env python3
"""Добить #43 (fill timeout) и #144 (форма sr_reject)."""
import json, sys, traceback
import sweep_utils as su
from sweep_utils import OUT, goto, body_text, shot, login
import pma_query, pma_write

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ORIGIN = su.CFG["base_url"].split("/index.php")[0]
ADMIN = ORIGIN + "/admin.php"
ACCOUNT = su.CFG["account_url"]
res = {}

def pq(sql):
    h,r=pma_query.run(sql)
    return dict(zip(h, r[-1][-len(h):])) if r else {}

pw, br = su.launch()
try:
    # --- #43 ---
    try:
        ctx = br.new_context(viewport={"width":1280,"height":720}, ignore_https_errors=True)
        p = ctx.new_page(); p.set_default_timeout(15000)
        login(p, "authorized")
        old = pq("SELECT phone,phone_verified_at,phone_otp FROM users WHERE id=6")
        goto(p, ACCOUNT+"?tab=settings", 700)
        # debug form
        info = p.evaluate("""() => {
          const inp = document.querySelector('form.phone-block input[name=phone], input[name=phone]');
          const btn = [...document.querySelectorAll('button')].find(b=>/Отправить код/i.test(b.innerText||''));
          const r = el => { if(!el) return null; const b=el.getBoundingClientRect(); return {v:!!(b.width&&b.height), box:[b.x,b.y,b.width,b.height], tag:el.tagName, outer:el.outerHTML.slice(0,250)} };
          return {inp:r(inp), btn:r(btn), txt:document.body.innerText.slice(0,400)};
        }""")
        print("43 info", json.dumps(info, ensure_ascii=False)[:1500])
        # fill via JS to avoid actionability issues
        p.evaluate("""() => {
          const inp = document.querySelector('form.phone-block input[name=phone], input[name=phone]');
          if(inp){ inp.value='+79990000043'; inp.dispatchEvent(new Event('input',{bubbles:true})); inp.dispatchEvent(new Event('change',{bubbles:true})); }
        }""")
        p.wait_for_timeout(200)
        p.locator("form.phone-block button[type=submit], button:has-text('Отправить код')").first.click(timeout=8000)
        p.wait_for_timeout(1500)
        after_txt = body_text(p, 4000)
        new = pq("SELECT phone,phone_verified_at,phone_otp FROM users WHERE id=6")
        already = "уже подтверж" in after_txt.lower()
        same = old == new
        otp_empty = str(new.get("phone_otp","")) in ("NULL","None","")
        verdict = "PASS" if (already and same and otp_empty) else "FAIL"
        fact = f"UI уже подтверждён={already}; БД без изменений={same}; otp_empty={otp_empty}; до={old} после={new}; {after_txt[:220]}"
        res["43"] = {"verdict": verdict, "fact": fact, "shot": shot(p,"fix43")}
        print("#43", verdict, fact[:300])
        ctx.close()
    except Exception as e:
        traceback.print_exc()
        res["43"] = {"verdict":"BLOCKED","fact":str(e)[:300],"shot":""}

    # --- #144 ---
    try:
        ctx = br.new_context(viewport={"width":1280,"height":720}, ignore_https_errors=True)
        p = ctx.new_page(); p.set_default_timeout(15000)
        login(p, "admin")
        # ensure published
        pma_write.run_write("UPDATE site_reviews SET status='published', reject_reason=NULL, moderated_at=NOW(), moderated_by=3, published_at=COALESCE(published_at,NOW()) WHERE id=19")
        goto(p, ADMIN, 500)
        p.locator("a:has-text('Отзывы о сайте')").first.click(timeout=5000)
        p.wait_for_timeout(700)
        # debug
        info = p.evaluate("""() => {
          const forms = [...document.querySelectorAll('form')].filter(f => f.querySelector('input[name=sr_id][value="19"]'));
          return forms.map(f => ({action:f.querySelector('input[name=action]')?.value, html:f.outerHTML.slice(0,500)}));
        }""")
        print("144 forms", json.dumps(info, ensure_ascii=False)[:2000])
        form = p.locator("form:has(input[name=sr_id][value='19'])").filter(
            has=p.locator("input[name=action][value='sr_reject']")).first
        if not form.count():
            # maybe in published list - open details or different structure
            form = p.locator("form:has(input[name=sr_id][value='19'][name=action][value='sr_reject'])").first
        if not form.count():
            res["144"] = {"verdict":"BLOCKED","fact":f"форма sr_reject не найдена; url={p.url}; forms={str(info)[:400]}","shot":shot(p,"fix144_nf")}
            print("#144 BLOCKED not found")
        else:
            # reason field might be named differently
            reason = form.locator("textarea[name=reason], input[name=reason], textarea").first
            if reason.count():
                reason.fill("Ретест #144: снято с публикации модератором 30.11.2026.")
            form.locator("button[type=submit], button:has-text('Снять')").first.click(timeout=5000)
            p.wait_for_timeout(900)
            row = pq("SELECT status,reject_reason,moderated_by FROM site_reviews WHERE id=19")
            ok = str(row.get("status")) == "rejected"
            res["144"] = {"verdict":"PASS" if ok else "FAIL","fact":f"sr_id=19 после sr_reject: {row}","shot":shot(p,"fix144")}
            print("#144", res["144"]["verdict"], res["144"]["fact"][:300])
        ctx.close()
    except Exception as e:
        traceback.print_exc()
        res["144"] = {"verdict":"BLOCKED","fact":str(e)[:300],"shot":""}
finally:
    br.close(); pw.stop()

(OUT/"fix_43_144.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
# merge
path = OUT/"sweep_results.json"
allr = json.loads(path.read_text(encoding="utf-8"))
for k,v in res.items():
    allr[k] = {"group":"targeted_fix_30.11.2026","date":"30.11.2026", **v}
path.write_text(json.dumps(allr, ensure_ascii=False, indent=1), encoding="utf-8")
print("merged")
