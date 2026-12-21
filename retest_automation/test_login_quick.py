"""Quick login test."""
from playwright.sync_api import sync_playwright

p = sync_playwright().start()
b = p.chromium.launch(headless=True, slow_mo=100)
ctx = b.new_context(viewport={"width": 1280, "height": 720})
page = ctx.new_page()

# Open login page
page.goto("https://cu890693.tw1.ru/login.php", wait_until="domcontentloaded")
page.wait_for_timeout(2000)

print(f"URL after goto: {page.url}")
print(f"Title: {page.title()}")

# Fill login form
email_field = page.locator("#login-email")
print(f"#login-email count: {email_field.count()}, visible: {email_field.is_visible() if email_field.count() else 'N/A'}")

email_field.fill("retest2026@kroha.test")
print("Email filled")

pw_field = page.locator("#login-password")
print(f"#login-password count: {pw_field.count()}, visible: {pw_field.is_visible() if pw_field.count() else 'N/A'}")

pw_field.fill("Retest123!")
print("Password filled")

# Submit
submit = page.locator("#loginForm button[type='submit']")
print(f"Submit button count: {submit.count()}, visible: {submit.is_visible() if submit.count() else 'N/A'}")

submit.click()
page.wait_for_timeout(3000)

print(f"URL after login: {page.url}")
body = page.locator("main").inner_text()[:500]
print(f"Body preview: {body}")

# Check if logged in
logged_in = any(text in body.lower() for text in ["квота", "профиль", "account", "мои", "уведомление"])
print(f"Logged in: {logged_in}")

page.close()
ctx.close()
b.close()
p.stop()
