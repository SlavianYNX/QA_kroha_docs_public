"""Факты по новым/изменённым вердиктам 07.12.2026 для MEMORY (чтение)."""
import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
p = Path(__file__).resolve().parent / "results" / "sweep_results.json"
d = json.loads(p.read_text(encoding="utf-8"))

NEW_BLOCKED = [13, 18, 27, 39, 43, 52, 54, 83, 106, 125, 133, 138, 142,
               143, 144, 151, 170, 171, 172]
NEW_FAIL = [147, 155]
CHANGED_PASS = [17, 224]

for title, ids in (("NEW BLOCKED", NEW_BLOCKED), ("NEW FAIL", NEW_FAIL),
                   ("NEW PASS", CHANGED_PASS)):
    print(f"\n=== {title}")
    for n in ids:
        r = d.get(str(n), {})
        print(f"#{n} [{r.get('verdict')}] {r.get('group')}: {r.get('fact', '')[:300]}")
