#!/usr/bin/env python3
"""Зонд формы создания лота после входа."""
import sys

from sweep_utils import CFG, body_text, goto, launch, login

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

name = sys.argv[1] if len(sys.argv) > 1 else "chromium"
pw, br = launch(name)
ctx = br.new_context(viewport={"width": 1280, "height": 720}, ignore_https_errors=True)
page = ctx.new_page()
print("login:", login(page, "authorized"))

goto(page, CFG["base_url"], 600)
page.locator("a.nav-cta").first.click()
page.wait_for_timeout(1500)
print("url:", page.url)
print("postModal visible:", page.locator("#postModal").is_visible() if page.locator("#postModal").count() else None)
print("postModalBody:", body_text(page, 800).replace("\n", " | ")[:800])
print("kind cards:", page.locator(".post-kind-card").count())
print("kind html:", page.evaluate("""() => [...document.querySelectorAll('.post-kind-card')]
  .map(e => ({txt:(e.innerText||'').trim().slice(0,40),vis:!!e.offsetParent}))"""))
card = page.locator(".post-kind-card:has-text('Объявление')").first
print("advert card count:", page.locator(".post-kind-card:has-text('Объявление')").count())
if card.count():
    card.click()
    page.wait_for_timeout(1000)
print("title:", page.locator("#title").count(), "url:", page.url)
print("fields:", page.evaluate("""() => [...document.querySelectorAll('#title,#description,#price,#start_price,#category,#city')]
  .map(i => ({id:i.id,vis:!!i.offsetParent}))"""))
print("submit:", page.locator("button.post-submit").count())
if page.locator("button.post-submit").count():
    page.locator("button.post-submit").first.click()
    page.wait_for_timeout(1000)
    print("errors:", page.evaluate("""() => [...document.querySelectorAll('.field-error,[role=alert],[class*=error]')]
      .filter(e => e.getBoundingClientRect().width && (e.innerText||'').trim())
      .map(e => e.innerText.trim().slice(0,80))"""))
page.screenshot(path="results/probe_cross_form_after_login.png", full_page=True)
ctx.close(); br.close(); pw.stop()
