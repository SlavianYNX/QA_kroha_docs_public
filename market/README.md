# market/ — pytest + Playwright фреймворк «Маркет»

Автотесты 84 функциональных кейсов из `market-functional-testcases.docx`
(43 P0 / 41 P1) на стенде `https://cu890693.tw1.ru/index.php`.

Реестр кейсов и бизнес-правил — `retest_automation/requirements/`:

| Файл | Что внутри |
|---|---|
| `market_cases.yaml` | 84 кейса: ID, область, приоритет, роли, шаги, ожидаемый результат, класс автоматизации A/B/C |
| `market_rules.yaml` | 24 бизнес-правила из «Описания функционала» со ссылками на кейсы |
| `results/qa/market_traceability.{json,md}` | матрица покрытия: AUTOMATED / PLANNED / MANUAL |

## Запуск

```powershell
python harness.py market smoke      # P0-smoke (~10 мин)
python harness.py market p0         # все P0
python harness.py market p1         # все P1
python harness.py market all        # всё
python harness.py market auth       # одна область: auth/catalog/post/account/...
```

Напрямую:

```powershell
cd market
python -m pytest cases -q
python -m pytest cases -m p0 -q
python -m pytest cases/test_auth.py -q
```

Выбор браузера: `MARKET_BROWSER=firefox` (по умолчанию — `browser_default`
из `retest_automation/config.yaml`, сейчас Yandex/Chromium).

## Структура

```
market/
├─ settings.py          конфиг стенда, роли S/B/C/moderator/admin -> аккаунты
├─ conftest.py          browser/context/page, login, артефакты падений
├─ pytest.ini           маркеры p0/p1/needs_*/destructive/market_case
├─ pages/               page objects: base, auth, register, catalog, post, account
├─ data/factory.py      D1-пароли, L1–L5, матрица 12 сочетаний, uniq()
└─ cases/
   ├─ test_auth.py      AUTH02/03/04/05/07/08
   ├─ test_catalog.py   CAT01/02/07/08, SEL01
   ├─ test_post.py      POST01/04/05
   ├─ test_account.py   ACC01
   └─ test_ui.py        UI01/02
```

Каждый тест помечен `@case("<ID>")` — по этому маркеру
`retest_automation/market_traceability.py` считает покрытие.

## Принципы

1. **Один кейс = один тест**, без зависимости от порядка.
2. **Ожидание из документа**, а не из текущего поведения: если стенд
   расходится — тест падает, это дефект (например, латиница в имени).
3. **Безопасные данные:** регистрация — только заведомо занятый/невалидный
   email (аккаунты не создаются); профиль восстанавливается в `finally`.
4. **Неразрушающие проверки** по умолчанию; деструктивные — маркер
   `destructive` и только на `qa-*`.
5. **На падении** сохраняются `artifacts/<nodeid>/failure.png`,
   `console.log`, `page.html`.
6. **Секреты только в конфиге**: тесты берут логины из
   `settings.account(role)`, в артефакты пароли не пишутся.

## Классы автоматизации

| Класс | Значение | Как учитывается |
|---|---|---|
| A | автоматизируется сразу | `PLANNED` → `AUTOMATED` после появления `@case` |
| B | нужна фикстура/данные (роли, статусы, файлы, mock) | то же, данные готовит тест |
| C | ручной слой/внешняя интеграция (устройства, SMTP, SMS, TZ) | `MANUAL`, причина в матрице |

## Артефакты и отчёты

- `artifacts/` — скриншоты и HTML падений (в git не нужны).
- `retest_automation/results/qa/market_traceability.md` — покрытие кейсов.
- `retest_automation/results/qa/requirements_traceability.md` — общая
  матрица требований (дефекты реестра + QA-слои + «Маркет»).

Пересобрать матрицы:

```powershell
python retest_automation/build_market_cases.py
python retest_automation/market_traceability.py
python harness.py requirements
```

## Как добавить кейс

1. Взять ID и ожидаемый результат из `market_cases.yaml`.
2. Добавить тест в `cases/test_<area>.py` с `@case("<ID>")` и маркером
   `p0`/`p1`.
3. Если нужны данные — фикстура/фабрика, не ручная подготовка.
4. Прогнать точечно, затем `python harness.py market <area>`.
5. Пересчитать `market_traceability.py` и обновить `MEMORY.md`.

## Текущее состояние (02.12.2026)

- Автоматизировано 17 кейсов (20.2%): AUTH02/03/04/05/07/08,
  CAT01/02/07/08, SEL01, POST01/04/05, ACC01, UI01/02.
- Последний полный прогон `python harness.py market all`: **15 PASS, 2 FAIL**,
  отчёт — `retest_automation/results/qa/market_run.{json,md}`.
- 2 теста падают на реальных дефектах стенда:
  - **ACC01** — латиница в имени профиля сохраняется без ошибки (реестр #4);
  - **AUTH07** — ведущий пробел пароля удаляется автоматически, хотя
    документ требует сохранять его.
- AUTH02/AUTH03 уходят в `pytest.skip`, если исчерпана квота регистрации по IP.
- Остальные кейсы классов A/B — `PLANNED`, класс C — `MANUAL`
  (SMTP, SMS/OTP, mock-оплата, устройства, часовые пояса, таймеры).
