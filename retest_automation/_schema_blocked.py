import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import pma_query  # noqa: E402


def rows(sql):
    h, r = pma_query.run(sql)
    n = len(h)
    out = [x[-n:] if n and len(x) >= n else x for x in r]
    return [x for x in out if any(str(c).strip() for c in x)]


for t in ["items", "users", "auctions", "promotions", "orders", "order_disputes",
          "purchase_intents", "reviews", "site_reviews", "reports", "notifications",
          "messages", "conversations", "saved_searches", "view_history", "bids"]:
    rr = rows("SHOW COLUMNS FROM " + t)
    cols = []
    for x in rr:
        # values: Field, Type, Null, Key, Default, Extra
        vals = [str(v) for v in x]
        cols.append(f"{vals[0]}:{vals[1]}" + (f"={vals[4]}" if vals[4] not in ("", "NULL", "None") else ""))
    print("==", t, len(rr))
    print("   " + "; ".join(cols))
