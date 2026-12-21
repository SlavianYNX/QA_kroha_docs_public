import yaml
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright

CONFIG_PATH = Path(__file__).parent / "config.yaml"

def load_config():
    with open(CONFIG_PATH, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)

def find_selectors(page, tag, selectors):
    results = []
    for selector in selectors:
        try:
            el = page.locator(selector).first
            if el.count() == 0:
                continue
            box = el.bounding_box()
            tag_name = el.evaluate("el => el.tagName")
            cls = el.get_attribute("class") or ""
            el_id = el.get_attribute("id") or ""
            testid = el.get_attribute("data-testid") or ""
            placeholder = el.get_attribute("placeholder") or ""
            name_attr = el.get_attribute("name") or ""
            text = el.inner_text()[:80] if el.inner_text() else ""
            visible = el.is_visible()
            attr = el.get_attribute("type") or ""
            value = el.input_value()[:60] if el.input_value() else ""
            rect = "x={}, y={}, w={}, h={}".format(
                round(box["x"]), round(box["y"]),
                round(box["width"]), round(box["height"])
            ) if box else "N/A"
            results.append({
                "selector": selector, "tag": tag_name, "visible": visible,
                "class": cls, "id": el_id, "data-testid": testid,
                "placeholder": placeholder, "name": name_attr,
                "type": attr, "value": value, "text": text, "rect": rect,
            })
        except Exception:
            continue
    return results

def main():
    config = load_config()
    base_url = config["base_url"]
    print("Открываю стенд:", base_url)
    print("Ожидание...")
    input("Нажмите Enter, чтобы открыть браузер...")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False, slow_mo=500)
        context = browser.new_context(viewport={"width": 1280, "height": 720})
        page = context.new_page()

        try:
            page.goto(base_url, timeout=30000)
            page.wait_for_load_state("domcontentloaded")
            page.wait_for_timeout(3000)
        except Exception as e:
            print("Ошибка загрузки:", e)
            browser.close()
            sys.exit(1)

        checks = [
            ("Элемент Войти", ["text=Войти", "a:has-text(\
Войти\)", "button:has-text(\Войти\)", "input[type=\submit\]", "form > button"]),
            ("Разместить", ["text=Разместить", "a:has-text(\Разместить\)"]),
            ("Объявление", ["text=Объявление", "a:has-text(\Объявление\)"]),
            ("Уведомления", ["text=Уведомления", "a:has-text(\Уведомления\)"]),
            ("Мои покупки", ["text=Мои покупки", "a:has-text(\Мои
покупки\)"]),
            ("Найти вещь", ["text=Найти вещь", "a:has-text(\Найти
вещь\)"]),
            ("Фильтры", ["text=Фильтры", "a:has-text(\Фильтры\)", "button:has-text(\Фильтры\)"]),
            ("Фильтр Цена от", ["input[name=\priceFrom\]", "input[placeholder*=\Цена
от\]", "input[aria-label*=\цена
от\]"]),
            ("Фильтр Цена до", ["input[name=\priceTo\]", "input[placeholder*=\Цена
до\]"]),
            ("Фильтр Возраст от", ["input[name=\ageFrom\]", "input[placeholder*=\Возраст
от\]"]),
            ("Фильтр Возраст до", ["input[name=\ageTo\]", "input[placeholder*=\Возраст
до\]"]),
            ("Применить", ["text=Применить", "button:has-text(\Применить\)"]),
            ("Сбросить", ["text=Сбросить", "button:has-text(\Сбросить\)"]),
            ("Ошибка валидации", [".error", ".error-message", "[role=\alert\]", "[class*=\error\]", "[class*=\error-message\]"]),
            ("Чип фильтра", [".chip", ".filter-chip", "[class*=\chip\]", "[class*=\filter-chip\]"]),
            ("Выбрать другой тип", ["text=Выбрать другой тип", "button:has-text(\Выбрать
другой
тип\)"]),
            ("Аукцион", ["text=Аукцион", "a:has-text(\Аукцион\)", "button:has-text(\Аукцион\)"]),
            ("Ошибка/предупреждение", [".warning", ".alert-warning", "[class*=\warning\]", "[class*=\alert\]"]),
            ("Опубликовать", ["text=Опубликовать", "button:has-text(\Опубликовать\)"]),
            ("Сохранить черновик", ["text=Сохранить черновик", "button:has-text(\Сохранить
черновик\)"]),
            ("Бургер-меню", ["[data-testid=\burger-menu\]", ".burger-menu", "[class*=\burger\]", "[class*=\menu\]"]),
            ("Иконка Глаз", ["[data-testid=\eye-icon\]", ".eye", ".password-toggle", "[class*=\eye\]"]),
            ("Поле пароля", ["input[type=\password\]", "input[placeholder*=\пароль\]", "input[placeholder*=\Password\]"]),
            ("Ошибка пароля", [".error", "text=Неверный пароль", ".alert", "[class*=\error\]", "[class*=\wrong\]"]),
            ("Плашка сравнения", [".compare-bar", "[data-testid=\compare\]", "[class*=\compare\]", "[class*=\compare-bar\]"]),
            ("Нижнее меню", [".bottom-menu", ".navbar-top", "[class*=\bottom\]", "[class*=\menu-bottom\]"]),
            ("Иллюстрация баннера", [".banner-illustration", "[data-testid=\banner-img\]", "[class*=\banner\]", "[class*=\hero\]"]),
            ("Поле причины возврата", ["textarea[placeholder*=\Что
произошло\]", "textarea[name=\reason\]", "textarea[placeholder*=\Описание\]"]),
            ("Счётчик символов", [".char-counter", ".counter", "[data-testid=\char-counter\]", "[class*=\counter\]"]),
            ("Сообщение лимита", ["text=Достигнут лимит: 400 символов", "text=Вы не можете отправить более 400 символов", ".limit-message"]),
        ]

        print("=" * 70)
        print("РЕЗУЛЬТАТЫ ПОИСКА")
        print("=" * 70)

        for title, selectors in checks:
            print("\n[" + title + "]")
            found = find_selectors(page, title, selectors)
            if not found:
                print("  (ничего не найдено — возможно, элемент не отображается на этой странице)")
            else:
                for i, r in enumerate(found, 1):
                    print("  [найден #%d]" % i)
                    print("    selector: \ + r[selector] + \")
                    print("    tag: %s  visible=%s" % (r["tag"], r["visible"]))
                    if r["class"]:
                        print("    class: " + r["class"])
                    if r["id"]:
                        print("    id: " + r["id"])
                    if r["data-testid"]:
                        print("    data-testid: " + r["data-testid"])
                    if r["placeholder"]:
                        print("    placeholder: " + r["placeholder"])
                    if r["name"]:
                        print("    name: " + r["name"])
                    if r["type"]:
                        print("    type: " + r["type"])
                    if r["value"]:
                        print("    value: " + r["value"][:60])
                    if r["text"]:
                        print("    text: " + r["text"])
                    if r["rect"] != "N/A":
                        print("    rect: " + r["rect"])

        print("\n" + "=" * 70)
        print("Готово! Скопируйте working селекторы в config.yaml")
        print("=" * 70)

        input("Нажмите Enter для закрытия браузера...")

        context.close()
        browser.close()

if __name__ == "__main__":
    main()

