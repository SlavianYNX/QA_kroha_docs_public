#!/usr/bin/env python3
"""Подготовка правок для Яндекс-документа: E (только если нет Яндекс 26.8) + N (всегда).

Правило заказчика: если в E уже есть наше окружение (Яндекс 26.8) — E не трогаем.
Выход: results/ya_edits.json + краткая сводка.
"""
import json
import re
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

X = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха\Дефекты_Кроха_YA_11.12.2026.xlsx")
SWEEP = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха\retest_automation\results\sweep_results.json")
OUT = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха\retest_automation\results\ya_edits.json")
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"

OUR_ENV = "Ретест 11.12.2026: Win11, Yandex 26.8.x"

NOTES = {
    "PASS": "Не воспроизводится — Win11/Yandex 26.8",
    "FAIL": "Воспроизводится — Win11/Yandex 26.8",
    "BLOCKED": "Не проверено — нет данных/механики",
}

with zipfile.ZipFile(X) as z:
    try:
        ss = z.read("xl/sharedStrings.xml").decode("utf-8")
    except KeyError:
        ss = ""
    sheet = z.read("xl/worksheets/sheet1.xml").decode("utf-8")

shared = []
if ss:
    root = ET.fromstring(ss)
    for si in root.findall(NS + "si"):
        shared.append("".join(t.text or "" for t in si.iter(NS + "t")))

root = ET.fromstring(sheet)
data = root.find(NS + "sheetData")


def cells(row):
    out = {}
    for c in row:
        ref = c.get("r")
        col = re.match(r"[A-Z]+", ref).group()
        t = c.get("t")
        v = c.find(NS + "v")
        isel = c.find(NS + "is")
        if t == "s" and v is not None:
            val = shared[int(v.text)]
        elif t == "inlineStr" and isel is not None:
            val = "".join(x.text or "" for x in isel.iter(NS + "t"))
        elif v is not None:
            val = v.text or ""
        else:
            val = ""
        out[col] = val
    return out


def has_our_env(e):
    """E уже содержит наше окружение: Яндекс 26.8.x (любой патч)."""
    return bool(re.search(r"Яндекс[^,;]*26\.8", e))


sweep = {int(k): v for k, v in json.loads(SWEEP.read_text(encoding="utf-8")).items()}

edits_e = []      # строки, куда дописываем наше окружение
skip_e = []       # в E уже есть Яндекс 26.8 — пропуск
n_values = []     # все 245: номер, текущее E, новое N

for row in list(data)[1:]:
    cc = cells(row)
    a = cc.get("A", "").strip()
    if not (a and re.fullmatch(r"\d+", a)):
        continue
    i = int(a)
    e = re.sub(r"\s+", " ", cc.get("E", "")).strip()
    v = sweep[i]["verdict"]
    note = NOTES[v]

    if has_our_env(e):
        skip_e.append(i)
        e_new = None
    else:
        e_new = f"{e}; {OUR_ENV}"
        edits_e.append({"id": i, "row": int(row.get("r")), "old": e, "new": e_new})

    n_values.append({"id": i, "row": int(row.get("r")), "N": note, "E_change": e_new is not None})

out = {"our_env": OUR_ENV, "e_edits": edits_e, "n_values": n_values,
       "e_skip_count": len(skip_e)}
OUT.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

print(f"всего строк: {len(n_values)}")
print(f"E дописываем: {len(edits_e)} | E пропускаем (уже Яндекс 26.8): {len(skip_e)}")
print(f"N записываем: {len(n_values)}")

import collections
print("N по статусам:", dict(collections.Counter(v["N"].split(" — ")[0] for v in n_values)))

print("\nстроки без Яндекс 26.8 в E (куда дописываем):")
for e in edits_e:
    print(f"  #{e['id']}: {e['old'][:80]!r}")
