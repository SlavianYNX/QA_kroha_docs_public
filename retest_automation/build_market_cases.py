#!/usr/bin/env python3
"""build_market_cases.py — извлечь 84 кейса из market-functional-testcases.docx.

Результат: requirements/market_cases.yaml
Каждый кейс: id, title, area, area_ru, priority, roles, preconditions,
steps, expected, dependency, automation_class, automation_note.

Классы автоматизации:
  A — автоматизируется сразу (UI + API/БД, данные есть или готовятся кодом)
  B — нужна фикстура/подготовка данных (роли, статусы, файлы, мок-оплата)
  C — только ручной слой или внешняя интеграция (устройства, SMS, SMTP, TZ)
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml
from docx import Document

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
DOCX = ROOT / "market-functional-testcases.docx"
OUT = BASE / "requirements" / "market_cases.yaml"

AREA_MAP = {
    "Вход и регистрация": "auth",
    "Каталог и фильтры": "catalog",
    "Карточки избранное сравнение и поиски": "select",
    "Размещение и управление объявлениями": "post",
    "Аукционы и ставки": "bid",
    "Сделки и оплата": "deal",
    "Переписка и отзывы": "comm",
    "Профиль и личный кабинет": "account",
    "Администрирование и продвижение": "admin",
    "Адаптивность время и доступность": "ui",
}

# Класс автоматизации и краткое обоснование по каждому кейсу.
CLASSES: dict[str, tuple[str, str]] = {
    "AUTH01": ("B", "уникальный email + сброс квоты/чистка, проверка БД"),
    "AUTH02": ("A", "пустая форма, дубль email, снятое согласие"),
    "AUTH03": ("A", "ошибка -> refresh -> повтор POST (страница и модалка)"),
    "AUTH04": ("A", "неверный/верный пароль, кабинет"),
    "AUTH05": ("A", "выход + прямые ссылки на кабинет/редактирование"),
    "AUTH06": ("C", "нужна тестовая почта (SMTP), одноразовость ссылки"),
    "AUTH07": ("A", "7 символов, 8 строчных, сложность, ведущий пробел"),
    "AUTH08": ("A", "D1a-D1d, вставка без обрезки, Unicode/байты"),
    "CAT01": ("A", "L1-L5, вкладки Все/Объявления/Аукционы, refresh"),
    "CAT02": ("A", "лот с уникальным словом и лот с %/_"),
    "CAT03": ("A", "поднятые лоты + обычные, порядок"),
    "CAT04": ("A", "L1 0-5, L3 6-8, пересечение, пустые поля"),
    "CAT05": ("A", "L1 девочке, L2 любому, L3 мальчику"),
    "CAT06": ("A", "город лота vs город профиля продавца"),
    "CAT07": ("A", "матрица 12 сочетаний тип x состояние"),
    "CAT08": ("A", "платное/бесплатное/аукцион"),
    "CAT09": ("A", "совместные фильтры + активные ярлыки"),
    "CAT10": ("A", ">20 лотов, 2-я страница, сброс, пустая выдача"),
    "SEL01": ("B", "12 сочетаний + старые состояния/NULL"),
    "SEL02": ("B", "несколько фото + допустимый MP4"),
    "SEL03": ("A", "гость -> окно входа, лот не добавлен"),
    "SEL04": ("A", "B: добавить/удалить/обновить"),
    "SEL05": ("A", "4 лота, пятый не добавляется"),
    "SEL06": ("A", "удаление столбца, очистка, повтор"),
    "SEL07": ("A", "история без дублей, очистка"),
    "SEL08": ("A", "сохранение/открытие/удаление поиска"),
    "SEL09": ("B", "14 поисков, ACCOUNT_PER_PAGE=10"),
    "SEL10": ("B", "два поиска B + публикации S"),
    "POST01": ("A", "гость/S, шапка/нижнее меню, типы"),
    "POST02": ("A", "публикация платного, каталог и карточка"),
    "POST03": ("A", "бесплатное + «Новое с биркой»"),
    "POST04": ("A", "пустая форма, границы 4/5, 9/10, минус, возраст"),
    "POST05": ("A", "лимиты 200/20/100/5000, счётчики, blur"),
    "POST06": ("B", "вставка сверх лимита, Отмена/Вставить, выделение"),
    "POST07": ("B", "7 старых фото + 2 новых, 9-е, замена"),
    "POST08": ("B", "MP4 на границах VIDEO_MAX_BYTES/SECONDS"),
    "POST09": ("B", "черновик + имитация сбоя ответа"),
    "POST10": ("B", "проданный лот, скрытие, архивная ссылка"),
    "BID01": ("A", "создание, шаг 5%/мин 50 руб"),
    "BID02": ("A", "старт 99/1000, выкуп ниже старта, пустой выкуп"),
    "BID03": ("A", "малая ставка, минимальная, обновление, «Мои ставки»"),
    "BID04": ("B", "свой/закрытый/служебный/заблокированный продавец"),
    "BID05": ("B", "автоставка B и C, скрытый лимит, цена в каталоге"),
    "BID06": ("B", "выкуп доступный и после достижения цены"),
    "BID07": ("C", "защита последних секунд, продление, обработчик завершения"),
    "BID08": ("B", "копии active/finished/archived/rejected/cancelled + ставка"),
    "DEAL01": ("B", "оформление, способ передачи, состав платежа"),
    "DEAL02": ("B", "reserved_until, повтор B, попытка C"),
    "DEAL03": ("C", "mock/sandbox оплаты, идемпотентность"),
    "DEAL04": ("C", "отмена/отказ провайдера, повтор"),
    "DEAL05": ("B", "оплаченный заказ, передача, подтверждение"),
    "DEAL06": ("B", "две заявки, отзыв B, выбор C"),
    "DEAL07": ("C", "возврат в тестовом платёжном режиме"),
    "DEAL08": ("B", "спор, решение модератора, повторное обращение"),
    "COMM01": ("A", "B<->S, связь с лотом, непрочитанное"),
    "COMM02": ("B", "2000 символов, 10 сообщений/мин"),
    "COMM03": ("A", "пробелы, закрытие ошибки, refresh"),
    "COMM04": ("A", "архив/восстановление, чужой C"),
    "COMM05": ("B", "завершённая сделка, 3 фото, 4-е"),
    "COMM06": ("B", "ответ S, реакции, отказ C"),
    "COMM07": ("B", "жалоба S -> модератор"),
    "COMM08": ("B", "отзыв о площадке -> публикация модератором"),
    "ACC01": ("A", "имя/город, недопустимые символы, 100"),
    "ACC02": ("A", "аватар, профиль, сброс"),
    "ACC03": ("B", "старый пароль 65 символов (bcrypt-сид)"),
    "ACC04": ("C", "SMS/OTP или dev-режим"),
    "ACC05": ("B", "заказы в разных статусах, счётчики/значок"),
    "ACC06": ("B", "правила баллов, идемпотентность"),
    "ACC07": ("A", "история B и C не смешивается"),
    "ACC08": ("B", "одноразовый аккаунт, удаление, обезличивание"),
    "ADM01": ("A", "гость/B/модератор/админ, разделы"),
    "ADM02": ("A", "скрытие/восстановление лота"),
    "ADM03": ("A", "жалоба на лот -> модератор"),
    "ADM04": ("B", "блокировка одноразового S, каталог, снятие"),
    "ADM05": ("C", "два спора, mock-возврат, журнал"),
    "ADM06": ("B", "модерация/импорт отзывов, роли"),
    "ADM07": ("A", "FAQ: создание, порядок, видимость, удаление"),
    "ADM08": ("C", "платное продвижение (mock), служебная роль"),
    "UI01": ("C", "реальный Android, cookie-баннер, поворот"),
    "UI02": ("C", "iPad Safari, 100 букв, поворот"),
    "UI03": ("B", "viewport-эмуляция + видео героя/модалка"),
    "UI04": ("C", "экранная клавиатура (Android/iPhone)"),
    "UI05": ("C", "два часовых пояса + UTC-конфиг"),
    "UI06": ("B", "Tab/Enter/Escape, фокус, a11y, пустые состояния"),
}

CASE_RE = re.compile(r"^([A-Z]{2,4}\d{2})\s+(.+)$")
META_RE = re.compile(r"^(.+?)\s*\|\s*(P\d)\s*\|\s*(.+)$")


def iter_blocks(doc: Document):
    """Параграфы и таблицы в порядке документа."""
    from docx.table import Table
    from docx.text.paragraph import Paragraph
    from docx.oxml.ns import qn

    body = doc.element.body
    for child in body.iterchildren():
        if child.tag == qn("w:p"):
            yield Paragraph(child, doc)
        elif child.tag == qn("w:tbl"):
            yield Table(child, doc)


def paragraph_text(p) -> str:
    return (p.text or "").strip()


def parse_cases(doc: Document) -> list[dict]:
    cases: list[dict] = []
    current: dict | None = None
    mode = None

    for block in iter_blocks(doc):
        if not hasattr(block, "text"):
            continue
        text = paragraph_text(block)
        if not text:
            continue
        style = (block.style.name if getattr(block, "style", None) else "") or ""

        if style.startswith("Heading"):
            m = CASE_RE.match(text)
            if m and style.lower().endswith("2"):
                if current:
                    cases.append(current)
                current = {
                    "id": m.group(1),
                    "title": m.group(2).strip(),
                    "area_ru": "",
                    "area": "",
                    "priority": "",
                    "roles": "",
                    "preconditions": "",
                    "steps": [],
                    "expected": "",
                    "dependency": "",
                }
                mode = "meta"
            else:
                if current:
                    cases.append(current)
                    current = None
                mode = None
            continue

        if current is None:
            continue

        if mode == "meta":
            m = META_RE.match(text)
            if m:
                current["area_ru"] = m.group(1).strip()
                current["area"] = AREA_MAP.get(current["area_ru"], "other")
                current["priority"] = m.group(2)
                current["roles"] = m.group(3).strip()
                mode = "body"
                continue

        if text.startswith("Предусловия:"):
            current["preconditions"] = text.split(":", 1)[1].strip()
        elif text.startswith("Ожидается:"):
            current["expected"] = text.split(":", 1)[1].strip()
        elif text.startswith("Зависимость:"):
            current["dependency"] = text.split(":", 1)[1].strip()
        elif text.startswith("Результат:"):
            continue
        elif re.match(r"^\d+\.\s", text):
            current["steps"].append(re.sub(r"^\d+\.\s*", "", text).strip())

    if current:
        cases.append(current)
    return cases


def enrich(cases: list[dict]) -> list[dict]:
    for c in cases:
        cls, note = CLASSES.get(c["id"], ("C", "класс не задан — уточнить"))
        c["automation_class"] = cls
        c["automation_note"] = note
    return cases


def main() -> int:
    if not DOCX.exists():
        print(f"FAIL: не найден {DOCX}")
        return 1
    doc = Document(str(DOCX))
    cases = enrich(parse_cases(doc))
    if len(cases) != 84:
        print(f"WARN: извлечено {len(cases)} кейсов вместо 84")

    data = {
        "version": "1.0",
        "source": DOCX.name,
        "stand": "https://cu890693.tw1.ru/index.php",
        "generated": "02.12.2026",
        "total": len(cases),
        "cases": cases,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False,
                                  width=120), encoding="utf-8")

    from collections import Counter
    print(f"-> {OUT}")
    print("кейсов:", len(cases))
    print("приоритеты:", dict(Counter(c["priority"] for c in cases)))
    print("классы:", dict(Counter(c["automation_class"] for c in cases)))
    missing = [c["id"] for c in cases if not c["expected"] or not c["priority"]]
    print("без expected/priority:", missing or "нет")
    return 0


if __name__ == "__main__":
    sys.exit(main())
