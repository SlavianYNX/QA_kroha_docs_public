#!/usr/bin/env python3
"""Факты sweep по утверждениям отчёта 12.12 (для индекса доказательств)."""
import json
from pathlib import Path

RES = Path(__file__).resolve().parent / "results"
GROUPS = {
    "fixed (нужен ретест)": [242, 238, 244],
    "not_a_bug": [4, 8, 14, 85, 169, 219, 221, 234, 243],
    "not_confirmed": [5, 13, 24, 233, 56, 113, 147, 198, 229, 241],
    "not_confirmed_layout": [11, 12, 36, 40, 48, 59, 61, 67, 68, 70, 72,
                             73, 75, 86, 104, 115, 196, 197, 202],
    "not_confirmed_limits": [205, 206, 210, 211, 216],
    "deferred": [236, 237, 239, 240, 245],
}

data = {int(k): v for k, v in
        json.loads((RES / "sweep_results.json").read_text("utf-8")).items()}

for name, ids in GROUPS.items():
    print("\n=== %s ===" % name)
    for i in ids:
        r = data.get(i, {})
        fact = str(r.get("fact", "")).replace("\n", " ")
        print("#%-4s %-8s %s" % (i, r.get("verdict", "?"), fact[:220]))
