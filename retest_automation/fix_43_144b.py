#!/usr/bin/env python3
"""Добить #43 и #144 — второй проход."""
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
        # scroll to input and use JS click on visible submit in phone-block
        clicked = p.evaluate("""() => {
          const inp = document.querySelector('form.phone-block input[name=phone], input[name=phone]');
          if(inp){ inp.scrollIntoView({block:'center'}); inp.value='+79990000043';
            inp.dispatchEvent(new Event('input',{bubbles:true}));
            inp.dispatchEvent(new Event('change',{bubbles:true})); }
          const btn = document.querySelector('form.phone-block button[type=submit]') ||
                      [...document.querySelectorAll('button')].find(b=>/Отправить код/i.test(b.innerText||''));
          if(btn){ btn.scrollIntoView({block:'center'}); btn.click(); return true; }
          return false;
        }""")
        p.wait_for_timeout(1800)
        after_txt = body_text(p, 4000)
        new = pq("SELECT phone,phone_verified_at,phone_otp FROM users WHERE id=6")
        already = "уже подтверж" in after_txt.lower()
        same = old == new
        otp_empty = str(new.get("phone_otp","")) in ("NULL","None","")
        verdict = "PASS" if (already and same and otp_empty) else "FAIL"
        fact = f"clicked={clicked}; UI уже подтверждён={already}; БД без изменений={same}; otp_empty={otp_empty}; до={old} после={new}; {after_txt[:220]}"
        res["43"] = {"verdict": verdict, "fact": fact, "shot": shot(p,"fix43b")}
        print("#43", verdict, fact[:350])
        ctx.close()
    except Exception as e:
        traceback.print_exc()
        res["43"] = {"verdict":"BLOCKED","fact":str(e)[:300],"shot":""}

    # --- #144 ---
    try:
        ctx = br.new_context(viewport={"width":1280,"height":720}, ignore_https_errors=True)
        p = ctx.new_page(); p.set_default_timeout(15000)
        login(p, "admin")
        pma_write.run_write("UPDATE site_reviews SET status='published', reject_reason=NULL, moderated_at=NOW(), moderated_by=3, published_at=COALESCE(published_at,NOW()) WHERE id=19")
        goto(p, ADMIN, 500)
        p.locator("a:has-text('Отзывы о сайте')").first.click(timeout=5000)
        p.wait_for_timeout(700)
        # sr_reject form exists but action input is not present - likely button value
        info = p.evaluate("""() => {
          const f = [...document.querySelectorAll('form')].find(f => f.querySelector('input[name=sr_id][value="19"]') && /Снять|reason/i.test(f.innerHTML));
          if(!f) return null;
          return {html:f.outerHTML.slice(0,1200), btns:[...f.querySelectorAll('button,input[type=submit]')].map(b=>({t:b.innerText||b.value,name:b.name,value:b.value,type:b.type}))};
        }""")
        print("144 info", json.dumps(info, ensure_ascii=False)[:2000])
        if not info:
            res["144"] = {"verdict":"BLOCKED","fact":"sr_reject form not found","shot":shot(p,"fix144b_nf")}
        else:
            p.evaluate("""() => {
              const f = [...document.querySelectorAll('form')].find(f => f.querySelector('input[name=sr_id][value="19"]') && /Снять|reason/i.test(f.innerHTML));
              const ta = f.querySelector('textarea[name=reason], textarea');
              if(ta){ ta.value='Ретест #144: снято с публикации модератором 30.11.2026.'; ta.dispatchEvent(new Event('input',{bubbles:true})); }
              const btn = [...f.querySelectorAll('button')].find(b=>/Снять/i.test(b.innerText||'')) || f.querySelector('button[type=submit]');
              if(btn) btn.click();
            }""")
            p.wait_for_timeout(1200)
            row = pq("SELECT status,reject_reason,moderated_by FROM site_reviews WHERE id=19")
            ok = str(row.get("status")) == "rejected"
            res["144"] = {"verdict":"PASS" if ok else "FAIL","fact":f"sr_id=19 после sr_reject: {row}","shot":shot(p,"fix144b")}
            print("#144", res["144"]["verdict"], res["144"]["fact"][:300])
        ctx.close()
    except Exception as e:
        traceback.print_exc()
        res["144"] = {"verdict":"BLOCKED","fact":str(e)[:300],"shot":""}
finally:
    br.close(); pw.stop()

(OUT/"fix_43_144b.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
path = OUT/"sweep_results.json"
allr = json.loads(path.read_text(encoding="utf-8"))
for k,v in res.items():
    allr[k] = {"group":"targeted_fix_30.11.2026","date":"30.11.2026", **v}
path.write_text(json.dumps(allr, ensure_ascii=False, indent=1), encoding="utf-8")
print("merged")
