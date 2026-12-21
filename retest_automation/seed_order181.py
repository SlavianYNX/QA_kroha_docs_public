#!/usr/bin/env python3
"""Выдать двум throwaway-участникам сделки #7 известные пароли для ретеста #181."""
import bcrypt

import pma_write
from sweep_utils import login, launch, goto

PASSWORD = "QaOrder123!"
hash_b = bcrypt.hashpw(PASSWORD.encode(), bcrypt.gensalt(rounds=10)).decode()
# PHP password_verify принимает и $2y$, и $2b$; используем родной для БД префикс.
HASH = "$2y$" + hash_b[4:]

for uid in (36, 37):
    print("UPDATE", uid, pma_write.run_write(
        f"UPDATE users SET password_hash='{HASH}' WHERE id={uid}"))

pw, br = launch()
try:
    for who in ("qa_order_seller", "qa_order_buyer"):
        ctx = br.new_context(viewport={"width": 1280, "height": 720},
                             ignore_https_errors=True)
        p = ctx.new_page()
        print("LOGIN", who, login(p, who))
        ctx.close()
finally:
    br.close()
    pw.stop()
