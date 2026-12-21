#!/usr/bin/env python3
"""Сбор данных для MD-дополнения: 19 вёрсточных № из CASES sweep_g10_layout."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_g10_layout import CASES  # noqa: E402

SWEEP = Path(__file__).resolve().parent / "results" / "sweep_results.json"
IDS = [11, 12, 36, 40, 48, 59, 61, 67, 68, 70, 72, 73, 75, 86, 104, 115,
       196, 197, 202]


def main():
    d = json.loads(SWEEP.read_text(encoding="utf-8"))
    lines = ["| № | Раздел / элемент (шаги проверки) | Измерение на 375×812 | "
             "Скриншоты |", "|---|---|---|---|"]
    for n in IDS:
        r = d.get(str(n), {})
        notes = "; ".join(
            f"{c['page']}" + (f" ({c['who']})" if c.get("who") else "")
            + (f": {c['note']}" if c.get("note") else "")
            for c in CASES.get(n, []))
        fact = str(r.get("fact", ""))
        short = fact.split("; ")[0]
        shots = ", ".join(
            f"`{s.strip()}`" for s in str(r.get("shot", "")).split(",")
            if s.strip())
        lines.append(f"| {n} | {notes} | {short} | {shots} |")
    out = Path(__file__).resolve().parent / "results" / "qa" / \
        "layout_table_14.12.md"
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print("->", out)


if __name__ == "__main__":
    main()
