"""Полный дамп новых дефектов 225–235 из реестра 02.12.26."""
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from dump_registry_0212 import load_shared, parse_row, ROW, XLSX, SHEET

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")


def main():
    with zipfile.ZipFile(XLSX) as z:
        sheet = z.read(SHEET).decode("utf-8")
        shared = load_shared(z)
    rows = dict(ROW.findall(sheet))
    for rn, body in rows.items():
        if rn == "1":
            continue
        c = parse_row(body, shared)
        num = c.get("A", "")
        if num.isdigit() and int(num) >= 225:
            print("=" * 80)
            print(f"#{num}  severity={c.get('C','')}  priority={c.get('D','')}")
            print("SUMMARY:", c.get("B", ""))
            print("DESC:", c.get("G", "")[:800])
            print("STEPS:", c.get("H", "")[:800])
            print("ACTUAL:", c.get("I", "")[:600])
            print("EXPECTED:", c.get("J", "")[:600])
            print(f"M={c.get('M')!r}  R={c.get('R')!r}")
            print("S:", c.get("S", "")[:600])
            print("T:", c.get("T", ""))
            print("U:", c.get("U", "")[:400])
            print("V:", c.get("V", "")[:400])


if __name__ == "__main__":
    main()
