#!/usr/bin/env python3
"""Зонд формы создания лота и модалки входа (структура DOM)."""
import sys

from sweep_utils import CFG, body_text, goto, launch

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

name = sys.argv[1] if len(sys.argv) > 1 else "chromium"
pw, br = launch(name)
ctx = br.new_context(viewport={"width": 1280, "height": 720}, ignore_https_errors=True)
page = ctx.new_page()

print("== login modal ==")
goto(page, CFG["base_url"], 600)
print("nav-auth:", page.locator("a.nav-auth").count(), "visible:", page.locator("a.nav-auth:visible").count())
if page.locator("a.nav-auth").count():
    page.locator("a.nav-auth").first.click()
    page.wait_for_timeout(700)
print("loginModal:", page.locator("#loginModal").count(),
      "visible:", page.locator("#loginModal").is_visible() if page.locator("#loginModal").count() else None)
print("modal inputs:", page.evaluate("""() => [...document.querySelectorAll('#loginModal input')]
  .map(i => ({id:i.id,n:i.name,t:i.type,vis:!!i.offsetParent}))"""))
print("modal submit:", page.evaluate("""() => [...document.querySelectorAll('#loginModal button,#loginModal input[type=submit]')]
  .map(b => ({txt:(b.innerText||b.value||'').trim().slice(0,30),cls:b.className,t:b.type,vis:!!b.offsetParent}))"""))

print("\n== new post ==")
goto(page, CFG["base_url"], 600)
cta = page.locator("a.nav-cta")
print("cta html:", cta.first.evaluate("e => e.outerHTML")[:400] if cta.count() else "none")
cta.first.click()
page.wait_for_timeout(1200)
print("url:", page.url)
print("body head:", body_text(page, 500).replace("\n", " | ")[:500])
print("dialogs:", page.evaluate("""() => [...document.querySelectorAll('dialog,[role=dialog],[class*=modal],[id*=Modal],[id*=modal]')]
  .map(e => ({id:e.id,cls:e.className,tag:e.tagName,vis:!!e.offsetParent,txt:(e.innerText||'').trim().slice(0,60)})).slice(0,15)"""))
print("elements with 'Объявление':", page.evaluate("""() => [...document.querySelectorAll('a,button,div,li')]
  .filter(e => (e.innerText||'').trim() === 'Объявление')
  .map(e => ({tag:e.tagName,id:e.id,cls:e.className,href:e.getAttribute('href'),vis:!!e.offsetParent})).slice(0,10)"""))
print("title field:", page.locator("#title").count())
print("post-kind:", page.locator(".post-kind-card").count())
print("all [class*=kind]:", page.evaluate("""() => [...document.querySelectorAll('[class*=kind]')]
  .map(e => ({tag:e.tagName,cls:e.className,id:e.id,vis:!!e.offsetParent})).slice(0,15)"""))

ctx.close(); br.close(); pw.stop()
