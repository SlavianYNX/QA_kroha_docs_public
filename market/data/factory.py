"""Тестовые данные и эталонные строки из документа «Маркет»."""
from __future__ import annotations

import random
import re

# Пароли D1 из раздела «Граничные пароли»
D1A = "Ab1" + "x" * 61          # 64 символа / 64 байта
D1B = D1A + "x"                 # 65 символов
D1C = "Ab1" + "a" * 57 + "😀" * 3   # 63 символа / 72 байта
D1D = D1C + "x"                 # 64 символа / 73 байта

DESCRIPTION = "Описание тестового лота: состояние хорошее, самовывоз."

# L1–L5 из документа
LOTS = {
    "L1": {"title": "L1 платное", "price": "1000", "condition": "Хорошее",
           "age_min": "0", "age_max": "5", "gender": "Девочке",
           "city": "Санкт-Петербург", "size": "92", "season": "Зима",
           "delivery": "Самовывоз"},
    "L2": {"title": "L2 даром", "price": "0", "condition": "Есть следы носки",
           "age_min": "3", "age_max": "7", "gender": "Любому",
           "city": "Москва"},
    "L3": {"title": "L3 платное", "price": "2000", "condition": "Новое с биркой",
           "age_min": "6", "age_max": "8", "gender": "Мальчику",
           "city": "Санкт-Петербург"},
    "L4": {"title": "L4 аукцион", "price": "1000", "condition": "Как новое",
           "kind": "auction", "owner_role": "S", "city_profile": "Москва"},
    "L5": {"title": "L5 аукцион", "price": "1000", "condition": "Новое с биркой",
           "kind": "auction"},
}

# Матрица 12 сочетаний: тип продажи x состояние
SELL_TYPES = ("paid", "free", "auction")
CONDITIONS = ("Новое с биркой", "Как новое", "Хорошее", "Есть следы носки")


def uniq(prefix: str) -> str:
    """Заголовок, который проходит валидатор «слово из 3+ букв».

    Цифры в слове валидатор не считает буквами, поэтому оставляем только
    буквы, а уникальность даём буквенным суффиксом.
    """
    word = re.sub(r"\d+", "", prefix).strip() or "лот"
    suffix = "".join(random.choice("абвгдежзиклмнопрстуфхцчшщэюя")
                     for _ in range(6))
    return f"М {word} {suffix}"


def label_matrix() -> list[dict]:
    return [{"sell_type": t, "condition": c} for t in SELL_TYPES for c in CONDITIONS]
