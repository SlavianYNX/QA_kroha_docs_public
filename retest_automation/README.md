# Автоматизация ретеста «Кроха»

Стек: **Python + Pytest + Playwright**. Запуск вручную.

## 1. Установка

```bash
cd d:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха\retest_automation
pip install -r requirements.txt
playwright install chromium
```

## 2. Настройка под стенд

Отредактируйте `config.yaml`:
- `base_url` — адрес тестового стенда;
- `accounts` — логин/пароль авторизованного аккаунта и модератора;
- `test_data` — ID лота, уведомления и заказа;
- `selectors` — реальные CSS-селекторы элементов на вашем стенде.

## 3. Запуск

### Все этапы
```bash
python run_retest.py --all
```

### Конкретный этап
```bash
python run_retest.py --stage 1   # Этап 1: фильтры (#219–222)
python run_retest.py --stage 2   # Этап 2: форма лота (#108)
python run_retest.py --stage 3   # Этап 3: уведомления (#126)
python run_retest.py --stage 4   # Этап 4: вёрстка/UI
python run_retest.py --stage 5   # Этап 5: возврат денег (#224)
```

### С окном браузера (удобно для отладки)
```bash
python run_retest.py --all --headed
```

### С Allure-отчётом
```bash
python run_retest.py --all --alluredir ./allure-results
# потом: allure serve ./allure-results
```

## 4. Соответствие тестов дефектам

| Тест | Маркер | Дефекты | Этап |
|------|--------|---------|------|
| `test_filters.py` | `filters` | #219, #220, #221, #222 | 1 |
| `test_lot_form.py` | `lot` | #108 | 2 |
| `test_notifications.py` | `notifications` | #126 | 3 |
| `test_ui.py` | `ui` | #160, #178, #193, #214, #215 | 4 |
| `test_returns.py` | `returns` | #224 | 5 |

## 5. Результаты

- Консольный вывод pytest показывает PASSED/FAILED по каждому дефекту.
- При `--alluredir` формируется отчёт Allure со скриншотами на падения.
- Окончательные результаты перенесите в `Ретест_Кроха.xlsx` (лист «Ретест FAILED»).