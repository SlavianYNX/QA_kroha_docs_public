#!/usr/bin/env python3
"""Пересобрать Ретест_всех_багов.xlsx из актуальной базы вердиктов.

merge_169.py передал в sweep_all.write_reports() ключи-строки, поэтому
сводный XLSX был записан без вердиктов. Здесь ключи приводятся к int.
"""
import json
import shutil
import sys
from pathlib import Path

import sweep_all
from sweep_utils import OUT

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

BASE = Path(__file__).resolve().parent.parent
TARGET = BASE / "Ретест_всех_багов.xlsx"
BACKUP = BASE / "Ретест_всех_багов.bak_before_fix.xlsx"

if not BACKUP.exists():
    shutil.copy2(TARGET, BACKUP)

data = json.loads((OUT / "sweep_results.json").read_text(encoding="utf-8"))
sweep_all.verdicts = {int(k): v for k, v in data.items()}
sweep_all.write_reports()
print("вердиктов в XLSX:", len(sweep_all.verdicts))
