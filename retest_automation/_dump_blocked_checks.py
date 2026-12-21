import re
import sys
from pathlib import Path

base = Path(__file__).parent
ids = [int(x) for x in sys.argv[1].split(",")]
files = sys.argv[2].split(",") if len(sys.argv) > 2 else None
for f in sorted(base.glob("sweep_*.py")):
    if files and not any(f.match(x) for x in files):
        continue
    lines = f.read_text(encoding="utf-8").splitlines()
    hits = []
    for i, l in enumerate(lines):
        for n in ids:
            if re.search(rf"log\({n}\b", l) or re.search(rf"#\b{n}\b", l):
                hits.append((i, n))
    seen = set()
    for i, n in hits:
        start = max(0, i - 35)
        key = (start // 20)
        if key in seen:
            continue
        seen.add(key)
        print(f"\n===== {f.name}:{i+1} (#{n}) =====")
        for j in range(start, min(len(lines), i + 6)):
            print(f"{j+1:4}: {lines[j][:180]}")
