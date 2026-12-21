import json
from pathlib import Path

res = Path(__file__).parent / "results"
reg = json.loads((res / "registry_15_12_dump.json").read_text(encoding="utf-8"))
by = {}
for r in reg.values():
    a = str(r.get("A", "")).strip()
    if a.isdigit():
        by[int(a)] = r
m = json.loads((res / "sweep_results.json").read_text(encoding="utf-8"))
ids = [7, 18, 52, 54, 57, 65, 66, 95, 106, 117, 121, 125, 126, 132, 133,
       137, 138, 144, 148, 151, 170, 171, 172, 174, 181, 185, 190, 197, 200,
       201, 203, 205, 223, 225]
for i in ids:
    r = by.get(i, {})
    print(f"#{i}: {str(r.get('B',''))[:160]} || {str(r.get('C',''))}")
