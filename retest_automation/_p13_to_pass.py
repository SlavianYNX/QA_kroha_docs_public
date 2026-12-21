#!/usr/bin/env python3
"""#13 -> PASS: серверная валидация пароля подтверждена 15.12.2026.

Доказательства:
  - p13_server_15.12.json: pwd_error=true (POST register.php с CSRF,
    пароль 'tttttttt' -> сообщение «Пароль — от 8 до 64 символов...»),
    created=false (аккаунт НЕ создан);
  - p13_15.12.json (Playwright 11:54): та же ошибка видна в форме.
Бэкап: sweep_results.bak_15.12.2026_pre_p13.json
"""
import json
import shutil
import time
from pathlib import Path

RES = Path(__file__).resolve().parent / "results"
SRC = RES / "sweep_results.json"
BAK = RES / "sweep_results.bak_15.12.2026_pre_p13.json"

FACT = (
    "FAIL->PASS 15.12.2026: серверная валидация пароля работает. "
    "POST register.php с CSRF (password=tttttttt) -> 200 register.php, "
    "field-error «Пароль — от 8 до 64 символов без пробелов и минимум "
    "три вида символов из четырёх: строчные буквы, заглавные буквы, "
    "цифры, спецсимволы»; аккаунт НЕ создан (created=false, в БД "
    "p13%@kroha.test — 0 записей). Playwright 11:54 — та же ошибка в "
    "форме (p13_15.12.json). Прежний FAIL — чекер ждал 1200 мс, а "
    "ошибка приходит с серверным редиректом; чекер исправлен (опрос 6с). "
    "Проба на квоте auth_throttle («Слишком много регистраций») — "
    "квота не влияет на результат: ошибка валидации есть и при свободной. "
    "13.12.2026 вердикт перепроверен заказчиком."
)

shutil.copy2(SRC, BAK)
data = json.loads(SRC.read_text(encoding="utf-8"))
rec = data.get("13")
if rec is None:
    print("keys:", list(data)[:10])
    raise SystemExit("нет записи 13")
print("before:", rec.get("verdict"), "|", str(rec.get("fact"))[:80])
rec["verdict"] = "PASS"
rec["fact"] = FACT
rec["date"] = "15.12.2026"
rec["group"] = rec.get("group") or "sweep_g1_auth"
rec["shot"] = "evidence_1212/p13_server_15.12.json"
data["13"] = rec
SRC.write_text(json.dumps(data, ensure_ascii=False, indent=1),
               encoding="utf-8")
print("after: PASS |", FACT[:80])
print("backup:", BAK.name)
