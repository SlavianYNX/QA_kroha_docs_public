#!/usr/bin/env python3
"""Диагностика кросс-браузерного smoke: вход и форма создания лота."""
import sys

import yaml

from sweep_utils import CFG, body_text, goto, launch

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

browser = sys.argv[1] if len(sys.argv) > 1 else "chromium"
pw, br = launch(browser)
ctx = br.new_context(viewport={"width": 1280, "height": 720}, ignore_https_errors=True)
page = ctx.new_page()

print("== login page ==")
goto(page, CFG["login_url"], 600)
print("url:", page.url)
print("inputs:", page.evaluate("""() => [...document.querySelectorAll('input')].map(i => ({
  n:i.name, id:i.id, t:i.type, ph:i.placeholder, vis:!!i.offsetParent}))"""))
print("forms:", page.evaluate("""() => [...document.querySelectorAll('form')].map(f => ({
  action:f.action, cls:f.className, id:f.id}))"""))
print("buttons:", page.evaluate("""() => [...document.querySelectorAll('button,input[type=submit]')].map(b => ({
  t:(b.innerText||b.value||'').trim().slice(0,40), cls:b.className, id:b.id,
  vis:!!b.offsetParent}))"""))
print("body:", body_text(page, 900).replace("\n", " | ")[:900])

acc = CFG["accounts"]["authorized"]
print("\n== try login ==")
try:
    page.fill("#email", acc["login"])
    page.fill("#password", acc["password"])
    page.click("form.form-auth:has(#email) button[type='submit']")
    page.wait_for_timeout(1800)
except Exception as e:
    print("login err:", type(e).__name__, e)
print("after url:", page.url)
print("email visible:", page.locator("input[name=email]:visible").count())
print("after body:", body_text(page, 500).replace("\n", " | ")[:500])
page.screenshot(path="results/probe_cross_login.png")

print("\n== new post ==")
goto(page, CFG["base_url"], 500)
print("nav-cta:", page.locator("a.nav-cta").count())
try:
    page.locator("a.nav-cta").first.click()
    page.wait_for_timeout(900)
except Exception as e:
    print("cta err:", e)
print("url:", page.url)
print("kind cards:", page.evaluate("""() => [...document.querySelectorAll('[class*=post-kind],[class*=kind]')]
  .map(e => ({cls:e.className, txt:(e.innerText||'').trim().slice(0,50), vis:!!e.offsetParent}))"""))
print("form fields:", page.evaluate("""() => [...document.querySelectorAll('form input,form textarea,form select')]
  .map(i => ({n:i.name,id:i.id,t:i.type,vis:!!i.offsetParent})).slice(0,30)"""))
print("body:", body_text(page, 700).replace("\n", " | ")[:700])
page.screenshot(path="results/probe_cross_newpost.png", full_page=True)

ctx.close()
br.close()
pw.stop()
