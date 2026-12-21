#!/usr/bin/env python3
"""Проверка: создались ли аккаунты при пробах #13 (p13*/deep13*@kroha.test)."""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pma_query import run  # noqa: E402

for i in range(4):
    try:
        h, rows = run("SELECT id, email, created_at FROM users "
                      "WHERE email LIKE 'p13%@kroha.test' "
                      "OR email LIKE 'deep13%@kroha.test'")
        print("heads:", h)
        for r in rows:
            cells = r[-len(h):] if len(r) >= len(h) else r
            print(cells)
        if not rows:
            print("аккаунтов нет — слабый пароль НЕ создал аккаунт")
        break
    except Exception as e:
        print("retry", i, str(e)[:80])
        time.sleep(6)
