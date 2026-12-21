import json, traceback
import sweep_utils as su
from sweep_utils import OUT, goto, login, body_text, shot
if hasattr(__import__('sys').stdout,'reconfigure'): __import__('sys').stdout.reconfigure(encoding='utf-8')
ACCOUNT=su.CFG['account_url']; ORIGIN=su.CFG['base_url'].split('/index.php')[0]
pw,br=su.launch()
try:
    ctx=br.new_context(viewport={'width':1280,'height':720},ignore_https_errors=True)
    p=ctx.new_page(); p.set_default_timeout(15000)
    login(p,'authorized')
    goto(p,ACCOUNT+'?tab=listings',800)
    info=p.evaluate("""()=>{{
      const els=[...document.querySelectorAll('a,button')].filter(e=>{{
        const t=(e.innerText||'').trim(); if(!/^(2|Вперёд|Вперед)$/.test(t)) return false;
        const r=e.getBoundingClientRect(); return r.width*r.height>0;
      }}).map(e=>({{t:e.innerText.trim(),href:e.getAttribute('href'),outer:e.outerHTML.slice(0,200),inNav:!!e.closest('nav,.bottom-nav,.site-header')}}));
      const pagers=[...document.querySelectorAll('[class*=pager],[class*=pagina],nav[aria-label]')].map(e=>({{cls:e.className,txt:e.innerText.slice(0,120),html:e.outerHTML.slice(0,300)}}));
      return {{els,pagers,txt:document.body.innerText.slice(0,1200)}};
    }}""")
    print(json.dumps(info,ensure_ascii=False)[:3000])
    # try clicking inside listings content
    target=None
    for e in info['els']:
        if not e['inNav'] and 'tab=listings' in (e.get('href') or ''):
            target=e; break
    verdict='BLOCKED'; fact=f'no listings pager; candidates={info["els"][:5]}'
    if target:
        p.evaluate("""(href)=>{const a=[...document.querySelectorAll('a')].find(x=>x.getAttribute('href')===href && !x.closest('nav,.bottom-nav,.site-header')); if(a) a.click();}""", target['href'])
        p.wait_for_timeout(1500)
        went_main=p.url.rstrip('/').endswith('index.php') or p.url.rstrip('/')==ORIGIN
        stayed='tab=listings' in p.url
        verdict='FAIL' if went_main else ('PASS' if stayed else 'BLOCKED')
        fact=f'target={target}; url={p.url}'
    sr=json.loads((OUT/'sweep_results.json').read_text(encoding='utf-8'))
    sr['148']={'group':'nc_batch1_30.11.2026','date':'30.11.2026','verdict':verdict,'fact':fact[:500],'shot':shot(p,'nc148_fixb')}
    (OUT/'sweep_results.json').write_text(json.dumps(sr,ensure_ascii=False,indent=1),encoding='utf-8')
    print('#148',verdict,fact[:250])
    ctx.close()
finally:
    br.close(); pw.stop()
