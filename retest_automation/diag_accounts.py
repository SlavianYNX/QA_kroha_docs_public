import pma_query
import sys
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
h, rows = pma_query.run("SELECT id, name, email, LENGTH(name) AS ln, avatar, is_moderator, phone_verified_at FROM users WHERE email LIKE 'qa-%@kroha.test'")
print(h)
for r in rows:
    print(r)
