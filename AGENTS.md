# AGENTS.md — ретест проекта «Кроха»

Инструкция для любого AI-агента и разработчика, работающего в этом репозитории.
Читай вместе с `MEMORY.md` (состояние и решения), `QA_PLAYBOOK.md`
(роль и процесс full-stack QA) и `retest_automation/README.md` (стек).

## 0. Роль: full-stack QA engineer

Ты работаешь не как исполнитель тест-кейсов, а как **full-stack QA**:
проверяешь UI → API → сервер → БД → данные → безопасность → доступность →
производительность, подтверждаешь выводы доказательствами и оставляешь
воспроизводимый артефакт. Полный процесс, чек-листы, severity/priority,
шаблон баг-репорта и quality gates — в `QA_PLAYBOOK.md`.

Минимум перед любым вердиктом:

1. Прочитай карточку: `python harness.py defect <ID>`.
2. Проверь риск и затронутые роли/данные.
3. Воспроизведи на текущем стенде, а не по описанию.
4. Зафиксируй факт + скриншот/лог.
5. Синхронизируй вердикт и обнови `MEMORY.md`.

## 1. Что это за проект

Ручной + автоматизированный **ретест 228–234 дефектов** детского маркетплейса
«Кроха» на тестовом стенде. Цель — для каждого дефекта из реестра получить
однозначный вердикт и синхронизировать его во все отчёты.

- **Стенд:** `https://cu890693.tw1.ru/index.php` — единственный разрешённый.
  Не использовать `kupi.ktsf.ru` и другие окружения.
- **Реестры дефектов:** `Дефекты_Кроха_*.xlsx` (исторические) и
  `Дефекты_Кроха_30.11.26.xlsx` (актуальный, 234 строки).
- **Итоговые документы:** `Ретест_всех_багов.xlsx`, `Ретест_Кроха.xlsx`,
  `Отчёт_по_ретесту_всех_багов.md`.

## 2. Золотые правила

1. **Источник истины по вердиктам** — `retest_automation/results/sweep_results.json`.
   Все отчёты и реестры — производные; сначала меняем JSON, потом синхронизируем.
2. **Секреты:** логины/пароли только в `retest_automation/config.yaml`.
   В отчёты, XLSX, MD и коммиты пароли не попадают.
3. **Разрушительные действия** — только на собственных throwaway-данных
   (`qa-*@kroha.test`, подготовленные лоты/отзывы/заказы), никогда на реальных.
4. **БД:** только через `pma_write.py` и только `INSERT/UPDATE` из whitelist.
   `DELETE/DROP/TRUNCATE` запрещены. Чтение — `pma_query.py`.
5. **Реестры XLSX правим только в колонках `M` и `R–V`** (статус и детали ретеста).
   `A–L` и `N` не трогаем. Для 30.11.26 колонка `M` — `Ретест (Retest)`.
6. **`openpyxl` не читает часть реестров** (`could not read stylesheet`).
   Для них — XML-безопасная правка через `zipfile` + `xml.etree`/`re`
   (образцы: `sync_registry_3011.py`, `write_registry_sweep.py`).
   Перед правкой всегда делать `.bak_*` бэкап.
7. **PowerShell:** без heredoc (`python - <<EOF`). Только `.py`-файлы и
   `$env:TEMP='D:\temp'; $env:TMP='D:\temp'; $env:PYTHONIOENCODING='utf-8'`.
8. **Не менять чужие данные и не «чинить» дефект на стенде** во время ретеста.
   Если проверка изменила состояние — восстановить его и зафиксировать в факте.

## 3. Вердикты

| Вердикт | Значение | В реестре `M` |
|---|---|---|
| `PASS` | дефект **не воспроизводится** / закрыт | `PASSED` |
| `FAIL` | дефект **воспроизводится** / открыт | `FAILED` |
| `BLOCKED` | сценарий недоступен на стенде (нет данных/роли/механики) | `BLOCKED` |
| `NOT CHECKED` | не входил в прогон | `NOT CHECKED` |

`ERROR` — сбой самой автоматизации, а не вердикт по дефекту: перезапустить.

## 4. Быстрый старт (harness)

Из корня проекта:

```powershell
python harness.py doctor          # окружение, браузеры, стенд, БД
python harness.py status          # текущие PASS/FAIL/BLOCKED + реестр R
python harness.py defect 73       # карточка дефекта: шаги, вердикт, группа
python harness.py smoke           # P0-Smoke
python harness.py recheck         # P0-Recheck-after-fix (открытые дефекты)
python harness.py cross-browser chromium firefox
python harness.py regression      # pytest smoke-регресс
python harness.py api             # HTTP-контракты страниц
python harness.py security        # заголовки, cookie, HTTPS, CSRF, XSS
python harness.py a11y            # доступность
python harness.py perf            # TTFB/DCL/load/вес
python harness.py audit           # целостность реестра и результатов
python harness.py requirements    # требования ↔ дефекты ↔ QA-слои ↔ «Маркет»
python harness.py market smoke    # pytest «Маркет»: P0 (12 кейсов)
python harness.py market all      # pytest «Маркет»: все автотесты
python harness.py qa              # всё QA-слои разом
python harness.py sync            # XLSX-реестр + отчёты
python harness.py report          # матрица покрытия регресса
python harness.py all             # recheck + cross-browser + qa + sync + report
```

Код возврата `2` = есть FAIL/BLOCKED (удобно для CI), `1` = ошибка окружения.

В OpenCode доступны команды `/retest-status`, `/retest-defect <ID>`,
`/retest-smoke`, `/retest-recheck`, `/retest-cross-browser`,
`/retest-regress`, `/retest-sync`, а также full-stack QA:
`/qa-plan`, `/qa-investigate`, `/qa-run`, `/qa-triage`, `/qa-data`,
`/qa-release`, `/qa-review` (файлы в `.opencode/commands/`).

## 5. Карта репозитория

```
Кроха/
├─ AGENTS.md                     # эта инструкция
├─ MEMORY.md                     # состояние, решения, подготовленные данные
├─ QA_PLAYBOOK.md                # роль и процесс full-stack QA
├─ harness.py                    # единая точка входа (см. §4)
├─ market/                       # pytest+Playwright фреймворк «Маркет» (84 кейса)
│  ├─ cases/test_*.py            # AUTH/CAT/POST/ACC, маркер @case("<ID>")
│  ├─ pages/                     # page objects
│  └─ README.md                  # запуск, классы A/B/C, артефакты
├─ opencode.json                 # конфиг OpenCode: instructions, agent retest
├─ .opencode/commands/*.md       # команды /retest-* для агентов
├─ Дефекты_Кроха_30.11.26.xlsx   # актуальный реестр (234 дефекта)
├─ Дефекты_Кроха_23.11.26*.xlsx  # исторические реестры
├─ Ретест_всех_багов.xlsx        # итог: лист «Ретест 228»
├─ Ретест_Кроха.xlsx             # сводка + FAILED + разбор NA
├─ Отчёт_по_ретесту_всех_багов.md
└─ retest_automation/
   ├─ config.yaml                # стенд, аккаунты, браузеры, селекторы
   ├─ sweep_utils.py             # launch()/goto()/login()/shot()/body_text()
   ├─ sweep_g1..g10_*.py         # группы проверок: run(page, log)
   ├─ run_p0_regression.py       # P0-Smoke / P0-Recheck-after-fix
   ├─ run_cross_browser.py       # chromium/firefox/yandex smoke
   ├─ run_qa_checks.py           # api/security/a11y/perf/audit/db
   ├─ requirements/              # requirements.yaml, market_cases.yaml, market_rules.yaml
   ├─ build_market_cases.py      # docx -> market_cases.yaml (84 кейса)
   ├─ market_traceability.py     # покрытие кейсов «Маркет» (@case маркеры)
   ├─ requirements_traceability.py # требования ↔ дефекты ↔ QA-слои
   ├─ sync_registry_3011.py      # XLSX: M + R–V (30.11.26)
   ├─ sync_reports_3011.py       # XLSX итоги + MD
   ├─ build_regression_coverage.py
   ├─ pma_query.py / pma_write.py# доступ к БД (read / whitelist write)
   └─ results/
      ├─ sweep_results.json      # ИСТОЧНИК ИСТИНЫ
      ├─ regression_coverage.csv # матрица регресса (P0/P1/P2/P3)
      ├─ regression_coverage.md
      ├─ cross_browser/          # summary.md/json + <browser>.json
      ├─ qa/                     # api/security/a11y/perf/audit .json + .md
      └─ *.log                   # логи прогонов
```

## 6. Как добавить/изменить проверку

1. Найти группу `sweep_gN_*.py`, где живёт близкий кейс; функция `run(page, log)`.
2. Внутри вызвать `log(num, "PASS|FAIL|BLOCKED", fact, shot_name)`.
3. Использовать helpers: `goto`, `login(page, who)`, `body_text`, `shot`,
   `has`, `val`, `err_texts`; viewport-кейсы — `sweep_g10_layout.py`.
4. Если нужен новый модуль — добавить его в `GROUP_MAP` в
   `run_p0_regression.py` и в `GROUPS` в `sweep_all.py`.
5. Запустить точечно, затем `python harness.py sync`.
6. Обновить `MEMORY.md`, если изменился статус/решение.

## 7. Синхронизация отчётов

Порядок строгий:

```powershell
python harness.py status   # убедиться в цифрах
python harness.py sync     # 30.11.26 (M, R–V) + 02.12.26 (R–V) + Ретест_*.xlsx + MD
python harness.py report   # матрица покрытия регресса
```

Проверка после sync: `python retest_automation/count_r.py` — счётчики колонки `R`
должны совпадать с `sweep_results.json`.

## 8. Definition of Done

- [ ] Вердикт записан в `results/sweep_results.json` (group/date/fact/shot).
- [ ] `harness.py sync` выполнен без ошибок; бэкапы XLSX созданы.
- [ ] `harness.py status` не показывает расхождений с реестром.
- [ ] `harness.py audit` — без FAIL (реестр ↔ sweep ↔ матрица согласованы).
- [ ] Для затронутого слоя выполнен QA-прогон: `api` / `security` / `a11y` /
      `perf` / `cross-browser` (или зафиксировано, почему не нужен).
- [ ] Для `FAIL` есть воспроизводимый факт и скриншот/артефакт.
- [ ] Для `BLOCKED` указано, каких данных/роли/механики не хватает.
- [ ] Секреты не попали в документы; состояние стенда восстановлено.
- [ ] `MEMORY.md` обновлён (открытые/заблокированные/решения).

## 9. Известные ограничения

- `#7` — нативный `<datalist>`: попап не читается Playwright, нужна ручная
  проверка в Яндекс Браузере.
- `#181` — нет UI-механики повторного открытия resolved-спора.
- Часть реестров 23.11/26.11 не открывается `openpyxl` — только XML-правка.
- Реестры могут быть пересохранены Яндекс Документами: элементы получают
  префикс `ns0:`/`s:`, появляются `sharedStrings`, строки разрежаются
  объединёнными ячейками. Парсеры `sync_registry_*.py` определяют префикс,
  пропускают shared-strings в колонке `A` и не сужают `dimension`.
- Статусы заказчика в колонке `M` реестра 02.12.26 не перезаписываются:
  расхождения с нашим sweep — в `results/qa/doc_sync_02.12.{json,md}`.
- Адаптив в автоматизации — эмуляция viewport, не реальные устройства.
