#!/usr/bin/env python3
"""Probe NOT CHECKED easy cases for selectors/state."""
import json, sys, os, tempfile, time
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
import sweep_utils as su
from sweep_utils import OUT, goto, login, body_text, shot, err_texts, has, val

ORIGIN = su.CFG['base_url'].split('/index.php')[0]
res = {}

pw, br = su.launch()
try:
    ctx = br.new_context(viewport={'width':1280,'height':720}, ignore_https_errors=True)
    p = ctx.new_page(); p.set_default_timeout(15000)

    # 23 settings name double apostrophe
    try:
        login(p,'authorized')
        goto(p, su.CFG['account_url']+'?tab=settings', 700)
        p.fill('#pname', "О'''нил")
        p.click("form:has(#pname) button[type=submit]")
        p.wait_for_timeout(800)
        errs = err_texts(p)
        saved_name = val(p,'#pname')
        res['23']={'errs':errs,'saved':saved_name,'url':p.url,'txt':body_text(p,600)}
    except Exception as e: res['23']={'err':str(e)}

    # 79 reviews site tab
    try:
        login(p,'authorized')
        goto(p, ORIGIN+'/reviews.php?tab=site', 800)
        res['79']={'url':p.url,'txt':body_text(p,1500),'has_obo_mne':'Отзывы обо мне' in body_text(p,3000),'has_site_form':'Отзыв о' in body_text(p,3000)}
    except Exception as e: res['79']={'err':str(e)}

    # 100 post form publish closes
    try:
        login(p,'authorized')
        # open post form via nav-cta
        goto(p, su.CFG['base_url'], 500)
        p.click('a.nav-cta')
        p.wait_for_timeout(500)
        card = p.locator(".post-kind-card:has-text('Объявление')")
        if card.count(): card.first.click()
        p.wait_for_timeout(700)
        title = f'NC100 {int(time.time())}'
        p.fill('#title', title)
        p.fill('#description','Описание для проверки NC100 достаточно длинное.')
        p.fill('#price','500')
        if has(p,'#category'): p.select_option('#category', index=1)
        if has(p,'#condition_label'): p.select_option('#condition_label', index=1)
        if has(p,'#city'): p.fill('#city','Москва')
        p.fill('#age_min','0'); p.fill('#age_max','3')
        from PIL import Image
        tmp=Path(os.environ.get('TEMP','D:/temp'))/'nc100.jpg'
        Image.new('RGB',(300,200),(120,160,200)).save(tmp,'JPEG')
        p.set_input_files('#photos', str(tmp))
        p.wait_for_timeout(500)
        p.click('button.post-submit')
        p.wait_for_timeout(2000)
        res['100']={'url':p.url,'title_visible':has(p,'#title'),'choose_other':p.locator("button:has-text('Выбрать другой тип')").count(),'txt':body_text(p,800)}
    except Exception as e: res['100']={'err':str(e)}

    # 139 auth via Разместить updates UI
    try:
        ctx2 = br.new_context(viewport={'width':1280,'height':720}, ignore_https_errors=True)
        p2 = ctx2.new_page(); p2.set_default_timeout(15000)
        goto(p2, su.CFG['base_url'], 500)
        # clear auth
        p2.context.clear_cookies()
        goto(p2, su.CFG['base_url'], 500)
        p2.click('a.nav-cta')
        p2.wait_for_timeout(800)
        res['139_pre']={'url':p2.url,'has_login_modal':p2.locator('#loginModal').is_visible() if p2.locator('#loginModal').count() else False,'body':body_text(p2,500)}
        # try login in modal
        if p2.locator('#login-email, #email').first.is_visible():
            p2.fill('#login-email, #email', su.CFG['accounts']['authorized']['login'])
            p2.fill('#login-password, #password', su.CFG['accounts']['authorized']['password'])
            p2.click('#loginModal button[type="submit"], form button[type="submit"].btn-primary')
            p2.wait_for_timeout(1500)
            res['139_post']={'url':p2.url,'body':body_text(p2,800),'modal':p2.locator('.post-kind-card').count(), 'login_visible':p2.locator('a.nav-auth').is_visible() if p2.locator('a.nav-auth').count() else None}
        ctx2.close()
    except Exception as e: res['139']={'err':str(e)}

    # 148 pagination in Объявления
    try:
        login(p,'authorized')
        goto(p, su.CFG['account_url']+'?tab=listings', 800)
        res['148']={'url':p.url,'pager':p.evaluate("""()=>[...document.querySelectorAll('a,button')].filter(e=>/^(2|Вперёд|Вперед|>)$/i.test((e.innerText||'').trim())).map(e=>({t:e.innerText.trim(),href:e.getAttribute('href'),tag:e.tagName,vis:!!(e.getBoundingClientRect().width*e.getBoundingClientRect().height)}))"""),'txt':body_text(p,500)}
    except Exception as e: res['148']={'err':str(e)}

    # 184 avatar menu on searches page
    try:
        login(p,'authorized')
        goto(p, su.CFG['account_url']+'?tab=searches', 800)
        avatar = p.locator('.user-avatar, .nav-user, [data-user-menu], .header-avatar').first
        res['184']={'url':p.url,'avatar_count':avatar.count(),'avatar_html':p.evaluate("""()=>{const a=document.querySelector('.user-avatar, .nav-user, .header-avatar, a[href*="account"] img, .user-menu-trigger'); return a?a.outerHTML.slice(0,300):null}""")}
        if avatar.count():
            avatar.click(timeout=5000)
            p.wait_for_timeout(500)
            res['184']['after_click']=p.evaluate("""()=>{const m=document.querySelector('.user-menu,.dropdown-menu,.nav-dropdown,[class*=dropdown]'); return m?{vis:!!(m.getBoundingClientRect().width*m.getBoundingClientRect().height),txt:m.innerText.slice(0,200)}:null}""")
    except Exception as e: res['184']={'err':str(e)}

    # 185 4th photo in review
    try:
        login(p,'buyer')
        # find a review form - check account reviews or order
        goto(p, su.CFG['account_url']+'?tab=reviews', 800)
        res['185']={'url':p.url,'has_file':p.locator('input[type=file]').count(),'txt':body_text(p,800)}
    except Exception as e: res['185']={'err':str(e)}

    # 192 9 photos in post form
    try:
        login(p,'authorized')
        goto(p, su.CFG['base_url'], 500)
        p.click('a.nav-cta'); p.wait_for_timeout(500)
        card=p.locator(".post-kind-card:has-text('Объявление')")
        if card.count(): card.first.click()
        p.wait_for_timeout(700)
        from PIL import Image
        files=[]
        for i in range(9):
            fp=Path(os.environ.get('TEMP','D:/temp'))/f'nc192_{i}.jpg'
            Image.new('RGB',(120,90),(i*20,100,150)).save(fp,'JPEG')
            files.append(str(fp))
        p.set_input_files('#photos', files)
        p.wait_for_timeout(800)
        res['192']={'count':p.evaluate("()=>document.querySelectorAll('#photoPreviews .photo-preview').length"),'errors':err_texts(p),'vis':p.evaluate("""()=>[...document.querySelectorAll('.field-error,.photo-dropzone-error,[class*=error],[role=alert]')].filter(e=>e.getBoundingClientRect().width).map(e=>e.innerText.trim())""")}
    except Exception as e: res['192']={'err':str(e)}

    # 195 empty message reload
    try:
        login(p,'buyer')
        # find any chat
        goto(p, ORIGIN+'/messages.php', 800)
        res['195']={'url':p.url,'txt':body_text(p,800),'has_chat':p.locator('.chat-item,.conversation,.msg-thread,a[href*="chat"]').count()}
    except Exception as e: res['195']={'err':str(e)}

    # 218 admin site reviews author/source limit
    try:
        login(p,'admin')
        goto(p, ORIGIN+'/admin.php?tab=sitereviews', 800)
        res['218']={'url':p.url,'has_import':'Перенести отзыв' in body_text(p,3000),'inputs':p.evaluate("""()=>[...document.querySelectorAll('input[name*=author],input[name*=source],input[maxlength],textarea[maxlength]')].map(e=>({name:e.name,id:e.id,max:e.maxLength,val:e.value.slice(0,30),vis:!!(e.getBoundingClientRect().width)}))""")}
    except Exception as e: res['218']={'err':str(e)}

    # 225 my auctions delete button
    try:
        login(p,'seller')
        goto(p, su.CFG['account_url']+'?tab=auctions', 800)
        res['225']={'url':p.url,'txt':body_text(p,1200),'delete_btns':p.locator("button:has-text('Удалить'), a:has-text('Удалить'), [title*='Удал']").count()}
    except Exception as e: res['225']={'err':str(e)}

    # 227 spec chars title 404
    try:
        login(p,'authorized')
        goto(p, su.CFG['base_url'], 500)
        p.click('a.nav-cta'); p.wait_for_timeout(500)
        card=p.locator(".post-kind-card:has-text('Объявление')")
        if card.count(): card.first.click()
        p.wait_for_timeout(700)
        title='?((:%№№;%:?*(*?:%;№'
        p.fill('#title', title)
        p.fill('#description','Описание для NC227 достаточно длинное для валидации.')
        p.fill('#price','300')
        if has(p,'#category'): p.select_option('#category', index=1)
        if has(p,'#condition_label'): p.select_option('#condition_label', index=1)
        if has(p,'#city'): p.fill('#city','Москва')
        p.fill('#age_min','0'); p.fill('#age_max','3')
        from PIL import Image
        tmp=Path(os.environ.get('TEMP','D:/temp'))/'nc227.jpg'
        Image.new('RGB',(300,200),(100,140,180)).save(tmp,'JPEG')
        p.set_input_files('#photos', str(tmp))
        p.wait_for_timeout(500)
        p.click('button.post-submit')
        p.wait_for_timeout(2000)
        res['227']={'url':p.url,'errors':err_texts(p),'vis':p.evaluate("""()=>[...document.querySelectorAll('.field-error,[class*=error],[role=alert]')].filter(e=>e.getBoundingClientRect().width).map(e=>e.innerText.trim())"""),'txt':body_text(p,800)}
    except Exception as e: res['227']={'err':str(e)}

    ctx.close()
finally:
    br.close(); pw.stop()

(OUT/'probe_nc_easy.json').write_text(json.dumps(res,ensure_ascii=False,indent=1),encoding='utf-8')
for k,v in res.items():
    print('==',k)
    s=json.dumps(v,ensure_ascii=False)
    print(s[:500])
