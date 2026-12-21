"""Маркеры кейсов «Маркет»: @case("<ID>") для матрицы покрытия."""
from __future__ import annotations

import pytest


def case(case_id: str):
    """Пометить тест ID кейса из market-functional-testcases.docx."""
    def deco(fn):
        fn.market_case = case_id
        return pytest.mark.market_case(case_id)(fn)
    return deco
