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
    "SELECT id, subject_type, item_id, auction_id, user_id, kind, amount, days, status, starts_at, ends_at FROM promotions ORDER BY id",
    "SELECT id, user_id, title, status, start_price, current_price, min_bid_step, end_at, confirmed_at, created_at FROM auctions ORDER BY id",
    "SELECT id, subject_type, item_id, auction_id, buyer_id, seller_id, amount, status, cancelled_at, completed_at, created_at FROM orders ORDER BY id",
    "SELECT id, item_id, buyer_id, seller_id, status, created_at FROM order_disputes ORDER BY id",
    "SELECT user_id, COUNT(*) FROM view_history GROUP BY user_id ORDER BY user_id",
    "SELECT user_id, COUNT(*) FROM saved_searches GROUP BY user_id ORDER BY user_id",
    "SELECT user_id, COUNT(*) FROM items WHERE status='active' GROUP BY user_id ORDER BY COUNT(*) DESC LIMIT 15",
    "SELECT id, user_id, title, status, price, is_giveaway, promoted_until FROM items ORDER BY id LIMIT 5",
    "SELECT status, COUNT(*) FROM orders GROUP BY status",
    "SELECT status, COUNT(*) FROM purchase_intents GROUP BY status",
    "SELECT status, COUNT(*) FROM reviews GROUP BY status",
    "SELECT id, status, user_id, rating, LEFT(text,40) FROM site_reviews WHERE status='rejected' ORDER BY id DESC LIMIT 5",
    "SELECT id, user_id, type, LEFT(text,60), link FROM notifications WHERE user_id IN (6,7,21,22) ORDER BY id DESC LIMIT 10",
    "SELECT id, name, email, phone_verified_at IS NOT NULL FROM users WHERE id IN (3,6,7,20,21,22,36,38,43,54)",
]

for sql in QUERIES:
    print("\nSQL:", sql)
    for r in q(sql)[:40]:
        print("  ", r)
