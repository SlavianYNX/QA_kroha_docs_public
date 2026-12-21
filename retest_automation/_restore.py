"""Восстановление тестовых данных после уборки — для регресса всех багов.

Возвращает стенд в состояние до _cleanup.py / _cleanup2.py (08.12.2026):
  Phase A (UPDATE, по артефакту cleanup_08.12.2026.json):
    users/site_reviews/reviews -> deleted_at = NULL
    items        -> прежние статусы (группы из артефакта)
    conversations-> archived_at = NULL
    purchase_intents -> status = 'active'
    auctions     -> IF(end_at > NOW(), 'active', 'finished')
                   (прежний статус не записывался; правило по сроку,
                    сверяется с фактом #202: аукцион 2 был finished)
  Phase B (INSERT, из cleanup_delete_08.12.2026.json):
    notifications, view_history, favorites, saved_searches, bids, promotions
    (drafts и password_resets НЕ восстанавливаются: выгрузка обрезана/
    токены подменены <redacted> — проверки от них не зависят)
  Phase C: контрольные счётчики.

Режимы:
  python _restore.py           # план (dry-run)
  python _restore.py --apply   # применить
"""
import html
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from pma_query import run          # noqa: E402
from pma_write import run_write    # noqa: E402

APPLY = "--apply" in sys.argv
PAGE = 50
BATCH = 20
BASE = Path(__file__).resolve().parent
META_P = BASE / "results" / "cleanup_08.12.2026.json"
DUMP_P = BASE / "results" / "cleanup_delete_08.12.2026.json"

RESTORE_TABLES = ["notifications", "view_history", "favorites",
                  "saved_searches", "bids", "promotions", "messages"]


def is_truncated(row):
    """Строка содержит значения, обрезанные phpMyAdmin (50 chars + '...')."""
    return any(isinstance(c, str)
               and (c.endswith("...") or c.endswith("\u2026"))
               for c in row)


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


def one(sql):
    rows = fetch(sql)
    return rows[0][0] if rows else "?"


def ids(lst):
    return ",".join(str(int(i)) for i in lst)


meta = json.loads(META_P.read_text(encoding="utf-8"))
dump = json.loads(DUMP_P.read_text(encoding="utf-8"))

# --- Phase A: план UPDATE ---------------------------------------------------
user_ids = meta["users"]["ids"]
item_groups = meta["items"]["prev_status_by_group"]
srev_ids = meta["site_reviews"]["ids"]
rev_ids = meta["reviews"]["ids"]
conv_ids = meta["conversations"]["ids"]
pi_ids = meta["purchase_intents"]["ids"]
auc_ids = meta["auctions"]["ids"]

plan_a = [
    f"UPDATE users SET deleted_at = NULL WHERE id IN ({ids(user_ids)})",
]
for st, lst in item_groups.items():
    plan_a.append(
        f"UPDATE items SET status = '{st}' WHERE id IN ({ids(lst)})")
plan_a += [
    f"UPDATE site_reviews SET deleted_at = NULL WHERE id IN ({ids(srev_ids)})",
    f"UPDATE reviews SET deleted_at = NULL WHERE id IN ({ids(rev_ids)})",
    f"UPDATE conversations SET archived_at = NULL WHERE id IN ({ids(conv_ids)})",
    f"UPDATE purchase_intents SET status = 'active' WHERE id IN ({ids(pi_ids)})",
    "UPDATE auctions SET status = IF(end_at > NOW(), 'active', 'finished') "
    f"WHERE id IN ({ids(auc_ids)})",
]

print("=== PHASE A: UPDATE ===")
for s in plan_a:
    print("  ", s[:150])

# --- Phase B: план INSERT ---------------------------------------------------
print("\n=== PHASE B: INSERT из выгрузки ===")
plan_b = {}
for t in RESTORE_TABLES:
    heads = dump["tables"][t]["heads"]
    rows = dump["tables"][t]["rows"]
    row_ids = [int(r[0]) for r in rows]
    have = {int(r[0]) for r in fetch(
        f"SELECT id FROM {t} WHERE id IN ({ids(row_ids)})")}
    missing = [r for r in rows if int(r[0]) not in have]
    skipped_trunc = 0
    if t == "saved_searches":
        # params обрезан до 50 символов: восстановление дало бы битые
        # запросы и конфликт unique(user_id, params(255)) — не трогаем.
        clean = [r for r in missing if not is_truncated(r)]
        skipped_trunc = len(missing) - len(clean)
        missing = clean
    plan_b[t] = (heads, missing, len(rows), skipped_trunc)
    print(f"  {t:18s} в выгрузке={len(rows):4d} уже есть={len(have):4d} "
          f"к вставке={len(missing):4d}"
          + (f" (пропуск обрезанных: {skipped_trunc})" if skipped_trunc
             else ""))

print("\nНе восстанавливаем: drafts (JSON обрезан phpMyAdmin), "
      "password_resets (токены <redacted>)")

if not APPLY:
    print("\n[DRY-RUN] Ничего не изменено. Запусти с --apply.")
    sys.exit(0)


# --- Применение -------------------------------------------------------------
def w(sql, label, retries=4):
    """Выполнить запись с ретраями: phpMyAdmin может отдать 401/429."""
    for attempt in range(retries):
        print(f"  -> {label} ...", end=" ", flush=True)
        try:
            run_write(sql)
            print("OK")
            time.sleep(0.4)
            return True
        except SystemExit as e:
            print(f"ОШИБКА (whitelist): {e}")
            return False
        except Exception as e:  # noqa: BLE001 — HTTP 401/таймаут и т.п.
            if attempt + 1 < retries:
                print(f"ретрай ({e.__class__.__name__}), жду "
                      f"{5 * (attempt + 1)} c...")
                time.sleep(5 * (attempt + 1))
                continue
            print(f"ОШИБКА: {e}")
            return False
    return False


def sql_val(c):
    if c == "NULL":
        return "NULL"
    s = html.unescape(c)          # phpMyAdmin экранирует сущности в HTML
    if "\\" in s:
        print(f"    [warn] backslash в значении: {s[:60]!r}")
    return "'" + s.replace("'", "''") + "'"


print("\n=== PHASE A: применение ===")
ok_a = sum(w(s, s[:80]) for s in plan_a)
print(f"  выполнено {ok_a}/{len(plan_a)}")

print("\n=== PHASE B: применение ===")
ok_b = fail_b = 0
for t, (heads, missing, total, skipped) in plan_b.items():
    if t == "saved_searches":
        # строки с обрезанным params: в БД попали битые версии (из прогона
        # выше) — убираем, данные не восстановимы (оригинал обрезан pma)
        trunc_ids = [int(r[0]) for r in dump["tables"][t]["rows"]
                     if is_truncated(r)]
        present = [int(r[0]) for r in fetch(
            f"SELECT id FROM {t} WHERE id IN ({ids(trunc_ids)})")] \
            if trunc_ids else []
        if present:
            w(f"DELETE FROM {t} WHERE id IN ({ids(present)})",
              f"{t}: убрать обрезанные id={present}")
    if not missing:
        print(f"  {t}: уже восстановлено")
        continue
    cols = ", ".join(f"`{h}`" for h in heads)
    # saved_searches — поштучно: возможен конфликт unique-ключа
    step = 1 if t == "saved_searches" else BATCH
    done = 0
    for i in range(0, len(missing), step):
        chunk = missing[i:i + step]
        vals = ",".join(
            "(" + ",".join(sql_val(c) for c in r) + ")" for r in chunk)
        if w(f"INSERT INTO {t} ({cols}) VALUES {vals}",
             f"{t} [{i}..{i + len(chunk) - 1}]"):
            done += len(chunk)
        else:
            fail_b += 1
    print(f"  {t}: вставлено {done}/{total - skipped}"
          + (f", пропущено обрезанных {skipped}" if skipped else ""))
    ok_b += done

# --- Phase C: контроль ------------------------------------------------------
print("\n=== PHASE C: КОНТРОЛЬ ===")
checks = []
for t, (heads, _, total, skipped) in plan_b.items():
    if t == "saved_searches":
        row_ids = [int(r[0]) for r in dump["tables"][t]["rows"]
                   if not is_truncated(r)]
    else:
        row_ids = [int(r[0]) for r in dump["tables"][t]["rows"]]
    n = int(one(f"SELECT COUNT(*) FROM {t} WHERE id IN ({ids(row_ids)})"))
    checks.append((f"{t} (из выгрузки)", n, len(row_ids)))

n = int(one(f"SELECT COUNT(*) FROM users WHERE id IN ({ids(user_ids)}) "
            "AND deleted_at IS NULL"))
checks.append(("наших users живых", n, len(user_ids)))

for st, lst in item_groups.items():
    n = int(one(f"SELECT COUNT(*) FROM items WHERE id IN ({ids(lst)}) "
                f"AND status = '{st}'"))
    checks.append((f"items status={st}", n, len(lst)))

n = int(one(f"SELECT COUNT(*) FROM conversations WHERE id IN ({ids(conv_ids)}) "
            "AND archived_at IS NOT NULL"))
checks.append(("conversations архивных", n, 0))

n = int(one(f"SELECT COUNT(*) FROM purchase_intents WHERE id IN ({ids(pi_ids)}) "
            "AND status = 'active'"))
checks.append(("purchase_intents active", n, len(pi_ids)))

n = int(one(
    "SELECT COUNT(*) FROM auctions WHERE id IN (" + ids(auc_ids) + ") AND "
    "status = IF(end_at > NOW(), 'active', 'finished')"))
checks.append(("auctions = правило end_at", n, len(auc_ids)))

bad = 0
for label, got, want in checks:
    flag = "OK " if str(got) == str(want) else "!!!"
    if str(got) != str(want):
        bad += 1
    print(f"  [{flag}] {label:36s} got={got} want={want}")

print(f"\nИтог: PhaseA {ok_a}/{len(plan_a)}, вставлено строк {ok_b}, "
      f"ошибок вставки {fail_b}, контрольных расхождений {bad}")
sys.exit(0 if bad == 0 and fail_b == 0 else 1)
