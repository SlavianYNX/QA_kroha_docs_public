#!/usr/bin/env python3
"""Проверка доступности phpMyAdmin и статусов лотов 51/89 для #113."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pma_query import run  # noqa: E402

for i in range(4):
    try:
        h, rows = run("SELECT id, title, status FROM items WHERE id IN (51,89)")
        print(h)
        for r in rows:
            print(r)
        break
    except Exception as exc:  # noqa: BLE001
        print("retry", i, str(exc)[:100])
        time.sleep(8)
else:
    print("phpMyAdmin недоступен")
