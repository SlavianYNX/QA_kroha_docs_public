"""Уборка «видимого мусора»: точечный DELETE записей наших аккаунтов.

Таблицы без механизма скрытия (notifications/view_history/favorites/
saved_searches/messages/bids/drafts/password_resets/promotions) убираются
физически по санкции владельца (08.12.2026). Перед удалением строки
выгружаются в results/cleanup_delete_08.12.2026.json.

Финансовые (orders/points_transactions/payments/reports/order_disputes)
и служебные (admin_log/payment_events) НЕ трогаем.

Режимы:
  python _cleanup2.py            # dry-run: отбор id
  python _cleanup2.py --apply    # выгрузка + DELETE
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from pma_query import run          # noqa: E402
from pma_write import run_write    # noqa: E402

APPLY = "--apply" in sys.argv
PAGE = 50
BASE = Path(__file__).resolve().parent
SRC = BASE / "results" / "cleanup_08.12.2026.json"
OUT = BASE / "results" / "cleanup_delete_08.12.2026.json"
SECRET = ("token", "password", "secret", "api_key")


def fetch(sql, page=PAGE):
    out, off = [], 0
    while True:
        try:
            heads, rr = run(f"{sql} LIMIT {page} OFFSET {off}")
        except RuntimeError:
            break
        n = len(heads) or 1
        got = []
        for r in rr:
            if not r or all(not str(c).strip() for c in r):
                continue
            got.append([str(c) for c in r[-n:]])
        out.extend(got)
        if len(got) < page:
            break
        off += page
    return out


def fetch_full(sql, page=PAGE):
    heads, out, off = [], [], 0
    while True:
        try:
            h, rr = run(f"{sql} LIMIT {page} OFFSET {off}")
        except RuntimeError:
            break
        heads = h or heads
        n = len(h) or 1
        got = []
        for r in rr:
            if not r or all(not str(c).strip() for c in r):
                continue
            got.append([str(c) for c in r[-n:]])
        out.extend(got)
        if len(got) < page:
            break
        off += page
    return heads, out


# --- 0. Идентичность наших записей из артефакта ----------------------------
meta = json.loads(SRC.read_text(encoding="utf-8"))
uid = [int(i) for i in meta["users"]["ids"]]
UID = ",".join(str(i) for i in uid)

TARGETS = [
    ("notifications", f"user_id IN ({UID})"),
    ("view_history", f"user_id IN ({UID})"),
    ("favorites", f"user_id IN ({UID})"),
    ("saved_searches", f"user_id IN ({UID})"),
    ("password_resets", f"user_id IN ({UID})"),
    ("drafts", f"user_id IN ({UID})"),
    ("promotions", f"user_id IN ({UID})"),
    ("bids", f"user_id IN ({UID})"),
    ("messages", f"sender_id IN ({UID})"),
]

# --- 1. Отбор id ------------------------------------------------------------
plan = {}
for t, where in TARGETS:
    ids = [int(r[0]) for r in fetch(f"SELECT id FROM {t} WHERE {where}")]
    plan[t] = ids

print("=== ОТБОР (dry-run) ===")
for t, ids in plan.items():
    print(f"{t:18s} {len(ids):4d}  id={ids[:12]}{' ...' if len(ids) > 12 else ''}")
print("Не трогаем: orders, points_transactions, payments, reports, "
      "order_disputes, admin_log, payment_events")

if not APPLY:
    print("\n[DRY-RUN] Ничего не удалено. Запусти с --apply.")
    sys.exit(0)

# --- 2. Выгрузка строк (восстановление) ------------------------------------
print("\n=== ВЫГРУЗКА (до удаления) ===")
dump = {"date": "2026-12-08",
        "method": "DELETE записей наших аккаунтов (таблицы без скрытия)",
        "restorable": "INSERT ... VALUES (по heads/rows) в обратном порядке",
        "tables": {}}
for t, ids in plan.items():
    if not ids:
        continue
    # выгружаем строки таблицы по тому же отбору, что и для удаления
    sel_where = dict(TARGETS)[t]
    heads, rows = fetch_full(f"SELECT * FROM {t} WHERE {sel_where}")
    secret_idx = [i for i, h in enumerate(heads)
                  if any(k in (h or "").lower() for k in SECRET)]
    clean = []
    for r in rows:
        rr = list(r)
        for i in secret_idx:
            if i < len(rr):
                rr[i] = "<redacted>"
        clean.append(rr)
    dump["tables"][t] = {"heads": heads, "count": len(clean), "rows": clean}
    print(f"  {t}: выгружено {len(clean)} строк")

OUT.write_text(json.dumps(dump, ensure_ascii=False, indent=1),
               encoding="utf-8")
print(f"  -> {OUT}")

# --- 3. DELETE --------------------------------------------------------------
print("\n=== УДАЛЕНИЕ ===")
for t, ids in plan.items():
    if not ids:
        continue
    sql = f"DELETE FROM {t} WHERE id IN (" + ",".join(str(i) for i in ids) + ")"
    print(f"  -> {t}: {len(ids)} записей ...", end=" ")
    run_write(sql)
    print("OK")

# --- 4. Проверка ------------------------------------------------------------
print("\n=== ПРОВЕРКА ===")
for t, ids in plan.items():
    if not ids:
        continue
    left = fetch(f"SELECT COUNT(*) FROM {t} WHERE id IN ("
                 + ",".join(str(i) for i in ids) + ")")
    print(f"{t:18s} осталось наших: {left[0][0] if left else '?'}")
