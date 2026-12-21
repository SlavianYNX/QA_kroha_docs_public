"""Дамп указанных дефектов из реестра 02.12.26."""
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dump_registry_0212 import load_shared, parse_row, ROW, XLSX, SHEET

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

IDS = {int(x) for x in sys.argv[1:]} or {108, 126, 160, 178, 193, 214, 215, 220, 222, 224}


def main():
    with zipfile.ZipFile(XLSX) as z:
        sheet = z.read(SHEET).decode("utf-8")
        shared = load_shared(z)
    rows = dict(ROW.findall(sheet))
    for rn, body in rows.items():
        c = parse_row(body, shared)
        num = c.get("A", "")
        if num.isdigit() and int(num) in IDS:
            print("=" * 70)
            print(f"#{num} | {c.get('C','')} / {c.get('D','')} | M={c.get('M')!r}")
            print("SUMMARY:", c.get("B", ""))
            print("PRECOND:", c.get("F", "")[:300])
            print("DESC:", c.get("G", "")[:500])
            print("STEPS:", c.get("H", "")[:600])
            print("ACTUAL:", c.get("I", "")[:400])
            print("EXPECTED:", c.get("J", "")[:400])


if __name__ == "__main__":
    main()
