import sys
import pma_query

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

for q in (
    "SELECT id, user_id, LEFT(title,30) AS t, status FROM items WHERE id >= 53",
    "SELECT id, review_id, status FROM reports",
    "SELECT id, author_id, item_id FROM reviews ORDER BY id",
):
    heads, rows = pma_query.run(q)
    print("QUERY:", q)
    print("HEADS:", heads)
    for i, r in enumerate(rows):
        print(i, [repr(c)[:100] for c in r])
    print()
