import json
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
OUT = Path(__file__).resolve().parent / "results"
old = json.loads((OUT / "sweep_results.bak_07.12.2026.json").read_text(encoding="utf-8"))
new = json.loads((OUT / "sweep_results.json").read_text(encoding="utf-8"))
for n in [7, 8, 17, 18, 24, 52, 85, 99, 108, 126, 160, 169, 178, 193, 204]:
    a, b = old.get(str(n), {}), new.get(str(n), {})
    print(f"#{n:<4} было {a.get('verdict')}({a.get('date')}) -> стало {b.get('verdict')}({b.get('date')})")
