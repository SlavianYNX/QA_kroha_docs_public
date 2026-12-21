#!/usr/bin/env python3
"""Кросс-таблица: окружение заказчика (E) × наш вердикт (sweep).

Классифицирует E по воспроизводимости в нашем окружении:
- DESKTOP   — desktop Win + Yandex/Chrome/Firefox → у нас есть (Playwright/Яндекс)
- MIXED     — desktop + ADAPTIVE Android → desktop-часть покрыта
- ANDROID   — только мобильное устройство (эмуляция viewport ≠ реальное устройство)
- IOS       — iPadOS/Safari → у нас нет
- FIREFOX   — только Firefox desktop → у нас есть Playwright Firefox
"""
import json
import re
import collections
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

X = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха\Дефекты_Кроха_YA_11.12.2026.xlsx")
SWEEP = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха\retest_automation\results\sweep_results.json")
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"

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


env = {}
for row in list(data)[1:]:
    cc = cells(row)
    a = cc.get("A", "").strip()
    if a and re.fullmatch(r"\d+", a):
        env[int(a)] = re.sub(r"\s+", " ", cc.get("E", "")).strip()

sweep = {int(k): v for k, v in json.loads(SWEEP.read_text(encoding="utf-8")).items()}


def classify(s):
    up = s.upper()
    has_and = "ANDROID" in up or "CHROME 15" in up and "ADAPTIVE" in up
    has_ios = "IPADOS" in up or "SAFARI" in up
    has_desk = any(k in up for k in ("WINDOWS", "WIN 10", "WIN 11", "CHROMIUM", "PLAYWRIGHT"))
    if has_ios:
        return "IOS/SAFARI"
    if has_and and has_desk:
        return "MIXED(desktop+android)"
    if has_and:
        return "ANDROID-only"
    if "FIREFOX" in up:
        return "FIREFOX-desktop"
    if has_desk:
        return "DESKTOP"
    return "OTHER"


tab = collections.defaultdict(collections.Counter)
cls_of = {}
for i in sorted(env):
    c = classify(env[i])
    cls_of[i] = c
    v = sweep.get(i, {}).get("verdict", "?")
    tab[c][v] += 1

print(f"{'категория':26s} {'PASS':>5} {'FAIL':>5} {'BLOCKED':>7} {'всего':>6}")
for c in sorted(tab, key=lambda k: -sum(tab[k].values())):
    row = tab[c]
    print(f"{c:26s} {row['PASS']:5d} {row['FAIL']:5d} {row['BLOCKED']:7d} {sum(row.values()):6d}")

tot = collections.Counter()
for c in tab:
    tot.update(tab[c])
print(f"{'ИТОГО':26s} {tot['PASS']:5d} {tot['FAIL']:5d} {tot['BLOCKED']:7d} {sum(tot.values()):6d}")

for c in ("ANDROID-only", "IOS/SAFARI", "FIREFOX-desktop"):
    ids = sorted(i for i in env if cls_of[i] == c)
    print(f"\n{c} ({len(ids)}): {ids}")
    for i in ids:
        print(f"   #{i} [{sweep.get(i,{}).get('verdict','?')}] {env[i][:90]}")
