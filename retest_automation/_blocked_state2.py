import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import pma_query  # noqa: E402


def q(sql):
    try:
        h, rows = pma_query.run(sql)
        n = len(h)
        out = [r[-n:] if n and len(r) >= n else r for r in rows]
        return [r for r in out if any(str(c).strip() for c in r)]
    except Exception as e:  # noqa: BLE001
        return [["ERR", str(e)[:180]]]


QUERIES = [
    "SELECT id, user_id, type, LEFT(text,90), link, is_read FROM notifications WHERE text LIKE '%отклон%' OR text LIKE '%площадк%' ORDER BY id DESC LIMIT 15",
    "SELECT id, user_id, title, status, condition_label, is_giveaway, category, age_min, age_max, size, season, gender, price, LEFT(description,30) FROM items WHERE LOWER(title) LIKE '%коврик%' OR LOWER(title) LIKE '%развива%' ORDER BY id DESC LIMIT 15",
    "SELECT condition_label, COUNT(*) FROM items WHERE status='active' GROUP BY condition_label ORDER BY COUNT(*) DESC",
    "SELECT id, user_id, title, status, condition_label, price, is_giveaway, created_at FROM items WHERE user_id=6 AND status='active' ORDER BY id DESC LIMIT 8",
    "SELECT id, user_id, title, status, condition_label, price, is_giveaway, created_at FROM items WHERE id IN (1,16,24,46) ORDER BY id",
    "SELECT id, item_id, user_id, status, kind, LEFT(starts_at,16), LEFT(ends_at,16) FROM promotions ORDER BY id",
    "SELECT id, order_id, opened_by, reason, status, resolution, LEFT(comment,40), created_at FROM order_disputes ORDER BY id",
    "SELECT id, item_id, user_id, status, created_at FROM purchase_intents ORDER BY id",
    "SELECT id, title, category, price, status, is_giveaway, user_id FROM items WHERE id IN (16,17,53,65,66,67,68,69,70,71,72,73) ORDER BY id",
    "SELECT id, order_id, opened_by, reason, status, LEFT(comment,60), created_at FROM order_disputes ORDER BY id",
    "SELECT id, conversation_id, sender_id, LEFT(text,60), created_at FROM messages WHERE conversation_id=13 ORDER BY id",
    "SELECT id, buyer_id, seller_id, item_id, subject, LEFT(subject,60), archived_at FROM conversations WHERE id=13",
    "SELECT id, user_id, author_id, item_id, rating, LEFT(text,40), photos, deleted_at FROM reviews ORDER BY id",
]

for sql in QUERIES:
    print("\nSQL:", sql)
    for r in q(sql)[:40]:
        print("  ", r)
