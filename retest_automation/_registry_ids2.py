#!/usr/bin/env python3
"""ID дефектов в реестре 30.11.26 через штатный парсер sync_registry_3011."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sync_registry_3011 import prefix, row_map  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(__file__).resolve().parents[1]
sheet = (BASE / "Дефекты_Кроха_30.11.26.xlsx").read_bytes()
import zipfile  # noqa: E402

with zipfile.ZipFile(BASE / "Дефекты_Кроха_30.11.26.xlsx") as z:
    xml = z.read("xl/worksheets/sheet1.xml").decode("utf-8", "replace")
p = prefix(xml)
rows = row_map(xml, p)
ids = sorted(k for k in rows if isinstance(k, int))
print("count:", len(ids), "min:", ids[0], "max:", ids[-1])
print(">=229:", [i for i in ids if i >= 229])
print("пропуски 1..max:", [i for i in range(1, ids[-1] + 1) if i not in ids])
