"""Inspect login page structure."""
from playwright.sync_api import sync_playwright

p = sync_playwright().start()
b = p.chromium.launch(headless=True, slow_mo=0)
ctx = b.new_context(viewport={"width": 1280, "height": 720})
page = ctx.new_page()

page.goto("https://cu890693.tw1.ru/login.php", wait_until="domcontentloaded")
page.wait_for_timeout(3000)

# Form HTML
html = page.inner_html("form")
print("=== FORM HTML ===")
print(html[:3000])
print()

# All inputs
inputs = page.evaluate("""() => {
    return [...document.querySelectorAll("input")].map(i => ({
        id: i.id, name: i.name, type: i.type, placeholder: i.placeholder
    }));
}""")
print("=== INPUTS ===")
for inp in inputs:
    print(inp)

# All IDs
ids = page.evaluate("""() => {
    return [...document.querySelectorAll("*")].map(el => el.id).filter(Boolean);
}""")
print("=== IDS ===")
for i in ids[:50]:
    print(i)

# Check #email
email = page.locator("#email")
print(f"\n#email count: {email.count()}")

# Check input[type=email]
email2 = page.locator("input[type='email']")
print(f"input[type=email] count: {email2.count()}")

# Check input[name=email]
email3 = page.locator("input[name='email']")
print(f"input[name=email] count: {email3.count()}")

# Check all visible inputs with selectors
visible = page.evaluate("""() => {
    return [...document.querySelectorAll("input")].filter(el => {
        const r = el.getBoundingClientRect();
        return r.width > 0 && r.height > 0;
    }).map(el => ({id:el.id, name:el.name, type:el.type, visible:true}));
}""")
print("=== VISIBLE INPUTS ===")
for inp in visible:
    print(inp)

page.close()
ctx.close()
b.close()
p.stop()
