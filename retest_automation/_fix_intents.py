#!/usr/bin/env python3
"""Восстановление заявок лота 51 в pending после проверки #113 (14.12.2026)."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pma_write  # noqa: E402

for i in range(3):
    try:
        r = pma_write.run_write(
            "UPDATE purchase_intents SET status='pending' "
            "WHERE id IN (9,10)")
        print("update:", r)
        break
    except Exception as exc:  # noqa: BLE001
        print("retry", i, str(exc)[:100])
        time.sleep(6)

import pma_query  # noqa: E402
for i in range(3):
    try:
        h, rows = pma_query.run(
            "SELECT id, status FROM purchase_intents WHERE item_id=51")
        for x in rows[-4:]:
            print(x)
        break
    except Exception as exc:  # noqa: BLE001
        print("retry", i, str(exc)[:100])
        time.sleep(6)
