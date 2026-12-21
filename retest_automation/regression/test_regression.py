#!/usr/bin/env python3
"""Регрессия: для каждого дефекта сверяем текущий вердикт с базовым прогоном."""
import json

import pytest

from conftest import BASELINE, OUT

DEFECTS = {d["num"]: d for d in json.loads(
    (OUT / "all_defects.json").read_text(encoding="utf-8"))}


def test_verdict_matches_baseline(defect, suite_results):
    expected = BASELINE[defect]["verdict"]
    actual = suite_results.get(defect)
    assert actual is not None, (
        f"#{defect} не вернул вердикт (группа {BASELINE[defect].get('group')})")
    assert actual["verdict"] == expected, (
        f"#{defect}: было {expected}, стало {actual['verdict']}. "
        f"Факт: {actual['fact'][:300]}")
