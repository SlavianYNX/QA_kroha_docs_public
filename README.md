# QA_kroha_docs_public — доказательства ретеста «Кроха»

## Отчёты

- **Актуальный — `QA_22_12_26` (22.12.2026):**
  https://slavianynx.github.io/QA_kroha_docs_public/qa_22_12_26/index.html
  — все 245 ID: **183 PASS / 19 FAIL / 43 BLOCKED**, обновлённый реестр
  `Дефекты_Кроха_22_12_26.xlsx` (колонка N) и сверка с колонкой M заказчика.
- **Архив — `QA_16_12_26` (16.12.2026):**
  https://slavianynx.github.io/QA_kroha_docs_public/qa_16_12_26/index.html
  — 245 ID: 173 PASS / 44 FAIL / 28 BLOCKED.

Публичная копия папки доказательств **`QA_16_12_26`** для проверки утверждений
отчёта `market-tester-report-2026-12-12` на тестовом стенде
`https://cu890693.tw1.ru/index.php`.

## Как смотреть

- **Онлайн:** https://slavianynx.github.io/QA_kroha_docs_public/qa_16_12_26/index.html
- **Локально:** скачать репозиторий (или папку `docs/qa_16_12_26`) и открыть
  `index.html` в браузере — все ссылки на доказательства кликабельны.
- **`index.docx`** — то же в Word (ссылки относительные, работают при открытии
  из папки; в Google Docs ссылки на локальные файлы не работают).

## Состав `docs/qa_22_12_26/` (актуальный отчёт)

| Папка | Содержимое |
|---|---|
| `index.html` / `index.docx` / `index.json` | все 245 ID → вердикт, факт, дата, доказательства, статусы M/N реестра 22.12.26 |
| `01_registry/` | обновлённый `Дефекты_Кроха_22_12_26.xlsx`, `ya_edits_22_12.json` (40 изменённых ячеек N), `registry_reconcile_22_12.json` |
| `02_facts/` | `sweep_results_22_12_26.json`, JSON проверок 18–21.12, `regression_coverage.csv` |
| `03_screenshots/` | кадры 18–21.12, текущие кадры sweep, архив 15–16.12 |
| `04_http/`, `05_videos/`, `06_evidence_1212/` | HTTP-заголовки, видео, архив доказательств 14–16.12 |

## Состав `docs/qa_16_12_26/` (архив)

| Папка | Содержимое |
|---|---|
| `index.html` / `index.docx` / `index.json` | утверждение отчёта → вердикт ретеста → файлы доказательств; колонки «Реестр M»/«Реестр N» (⚠ — расхождение со sweep) |
| `02_screenshots/` | кадры с подробными баннерами (№, факт, дата) + `facts/` (JSON) + `layout/` |
| `03_videos/` | 7 видео с баннерами в кадре + `preview_*.png` |
| `04_http/` | HTTP-доказательства |
| `05_evidence_1212/`, `06_evidence_1212_deep/` | артефакты глубокой проверки 14.12 |

Источник вердиктов: `retest_automation/results/sweep_results.json`
(проект «Кроха»). Итог ретеста на 16.12.2026: **173 PASS / 44 FAIL /
28 BLOCKED** (всего 245). Секретов (логины/пароли) в папке нет.

Сборка: `python retest_automation/build_qa_folder.py --site-dir <папка> --base-url <https-адрес>/`.
