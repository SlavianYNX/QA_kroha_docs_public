#!/usr/bin/env python3
import json, sys, traceback
import sweep_utils as su
from sweep_utils import OUT, goto, body_text, shot, login
import pma_query

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ACCOUNT = su.CFG["account_url"]
def pq(sql):
    h,r=pma_query.run(sql)
    return dict(zip(h,r[-1][-len(h):])) if r else {}

pw, br = su.launch()
try:
    ctx = br.new_context(viewport={"width":1280,"height":900}, ignore_https_errors=True)
    p = ctx.new_page(); p.set_default_timeout(15000)
    login(p, "authorized")
    old = pq("SELECT phone,phone_verified_at,phone_otp FROM users WHERE id=6")
    goto(p, ACCOUNT+"?tab=settings", 800)
    info = p.evaluate("""() => {
      const form = [...document.querySelectorAll('form')].find(f => f.querySelector('input[name=action][value=phone_request]'));
      if(!form) return null;
      return {
        html: form.outerHTML.slice(0,1500),
        btns: [...form.querySelectorAll('button,input[type=submit]')].map(b=>({tag:b.tagName, t:(b.innerText||b.value||'').trim(), type:b.type, vis:!!(b.getBoundingClientRect().width*b.getBoundingClientRect().height), rect:(()=>{const r=b.getBoundingClientRect();return [r.x,r.y,r.width,r.height]})()}))
      };
    }""")
    print(json.dumps(info, ensure_ascii=False, indent=1)[:3000])
    # submit via requestSubmit or form.submit
    submitted = p.evaluate("""() => {
      const form = [...document.querySelectorAll('form')].find(f => f.querySelector('input[name=action][value=phone_request]'));
      if(!form) return 'no-form';
      const inp = form.querySelector('input[name=phone]');
      if(inp){ inp.value='+79990000043'; inp.dispatchEvent(new Event('input',{bubbles:true})); }
      if(form.requestSubmit) { form.requestSubmit(); return 'requestSubmit'; }
      form.submit(); return 'submit';
    }""")
    print("submitted", submitted)
    p.wait_for_timeout(1800)
    after_txt = body_text(p, 5000)
    new = pq("SELECT phone,phone_verified_at,phone_otp FROM users WHERE id=6")
    already = "уже подтверж" in after_txt.lower()
    same = old == new
    otp_empty = str(new.get("phone_otp","")) in ("NULL","None","")
    verdict = "PASS" if (already and same and otp_empty) else "FAIL"
    fact = f"submitted={submitted}; UI уже подтверждён={already}; БД без изменений={same}; otp_empty={otp_empty}; до={old} после={new}; {after_txt[:260]}"
    print("#43", verdict, fact[:400])
    path = OUT/"sweep_results.json"
    allr=json.loads(path.read_text(encoding="utf-8"))
    allr["43"]={"group":"targeted_fix_30.11.2026","date":"30.11.2026","verdict":verdict,"fact":fact,"shot":shot(p,"fix43e")}
    path.write_text(json.dumps(allr,ensure_ascii=False,indent=1),encoding="utf-8")
    ctx.close()
finally:
    br.close(); pw.stop()
