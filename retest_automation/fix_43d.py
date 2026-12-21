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
    # Target the visible form containing phone_request
    result = p.evaluate("""() => {
      const form = [...document.querySelectorAll('form')].find(f => f.querySelector('input[name=action][value=phone_request]'));
      if(!form) return {ok:false, reason:'no form'};
      const inp = form.querySelector('input[name=phone]');
      const btn = [...form.querySelectorAll('button')].find(b=>/Отправить код/i.test(b.innerText||''));
      if(inp){ inp.scrollIntoView({block:'center'}); inp.focus(); inp.value='+79990000043';
               inp.dispatchEvent(new Event('input',{bubbles:true}));
               inp.dispatchEvent(new Event('change',{bubbles:true})); }
      if(btn){ btn.scrollIntoView({block:'center'}); btn.click(); return {ok:true}; }
      return {ok:false, reason:'no btn'};
    }""")
    print("eval", result)
    p.wait_for_timeout(1800)
    after_txt = body_text(p, 5000)
    new = pq("SELECT phone,phone_verified_at,phone_otp FROM users WHERE id=6")
    already = "уже подтверж" in after_txt.lower()
    same = old == new
    otp_empty = str(new.get("phone_otp","")) in ("NULL","None","")
    verdict = "PASS" if (already and same and otp_empty) else "FAIL"
    fact = f"eval={result}; UI уже подтверждён={already}; БД без изменений={same}; otp_empty={otp_empty}; до={old} после={new}; {after_txt[:260]}"
    print("#43", verdict, fact[:400])
    path = OUT/"sweep_results.json"
    allr=json.loads(path.read_text(encoding="utf-8"))
    allr["43"]={"group":"targeted_fix_30.11.2026","date":"30.11.2026","verdict":verdict,"fact":fact,"shot":shot(p,"fix43d")}
    path.write_text(json.dumps(allr,ensure_ascii=False,indent=1),encoding="utf-8")
    ctx.close()
finally:
    br.close(); pw.stop()
