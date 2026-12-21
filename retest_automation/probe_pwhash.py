import pma_query
heads, rows = pma_query.run(
    "SELECT id, email, password_hash FROM users WHERE id IN (21,28,36,37,39,40) ORDER BY id")
for r in rows:
    print(r[-len(heads):])
