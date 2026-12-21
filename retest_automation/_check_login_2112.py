from sweep_utils import CFG, launch, login, is_logged_in
import json
p, browser = launch()
res = {}
for who in ("authorized", "admin", "anna"):
    try:
        ctx = browser.new_context(ignore_https_errors=True)
        pg = ctx.new_page()
        ok = login(pg, who)
        res[who] = bool(ok and is_logged_in(pg))
        ctx.close()
    except Exception as e:
        res[who] = "ERR " + str(e)[:120]
browser.close()
p.stop()
print(json.dumps(res, ensure_ascii=False))
