import json
from pathlib import Path

HERE = Path(__file__).parent
reg = json.loads((HERE / "results" / "registry_15_12_dump.json").read_text(encoding="utf-8"))
ids = [27, 57, 66, 106, 117, 121, 125, 126, 132, 133, 138, 148, 151, 170, 171, 172, 173, 185, 190, 197, 200, 201, 203, 223, 224, 225]
by = {}
for k, r in reg.items():
    a = str(r.get("A", "")).strip()
    if a.isdigit():
        by[int(a)] = r
for i in ids:
    r = by.get(i, {})
    print("=" * 20, "#" + str(i))
    for col in "BCDEFGHIJKLMNOPQ":
        v = str(r.get(col, "") or "").strip()
        if v:
            print(f"{col}: {v}")
