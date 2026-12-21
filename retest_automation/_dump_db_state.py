import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import pma_query  # noqa: E402


def q(sql):
    heads, rows = pma_query.run(sql)
    return rows


for sql in [
    "SELECT id, name, email, city, is_admin, is_moderator, deleted_at FROM users WHERE deleted_at IS NULL ORDER BY id",
    "SELECT status, COUNT(*) FROM items GROUP BY status",
    "SELECT status, COUNT(*) FROM auctions GROUP BY status",
    "SELECT id, user_id, title, category, status, price, is_giveaway, photos, created_at FROM items WHERE deleted_at IS NULL OR 1=1 ORDER BY id DESC LIMIT 12",
    "SELECT id, user_id, title, category, status, start_price, current_price, end_at, created_at FROM auctions ORDER BY id DESC LIMIT 8",
    "SELECT id, subject_type, item_id, auction_id, buyer_id, seller_id, status FROM orders ORDER BY id DESC LIMIT 10",
    "SELECT id, user_id, status, text FROM site_reviews ORDER BY id DESC LIMIT 8",
    "SELECT id, user_id, item_id, photos, text, deleted_at FROM reviews ORDER BY id DESC LIMIT 8",
    "SELECT id, user_id, params, label FROM saved_searches ORDER BY id DESC LIMIT 6",
    "SELECT id, kind, item_id, auction_id, user_id, status, starts_at, ends_at FROM promotions ORDER BY id DESC LIMIT 8",
    "SELECT id, title, status, is_giveaway, price FROM items WHERE is_giveaway=1 LIMIT 5",
]:
    print("\nSQL:", sql)
    try:
        for r in q(sql)[:20]:
            print("  ", r)
    except Exception as e:
        print("  ERR", str(e)[:160])
