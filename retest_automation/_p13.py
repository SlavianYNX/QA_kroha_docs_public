#!/usr/bin/env python3
"""Точечная проба #13: слабый пароль tttttttt — что реально показывает стенд.

Фиксирует: все видимые ошибки, URL, создан ли аккаунт, текст лимита регистраций.
Ничего не создаёт (слабый пароль должен быть отклонён); при успехе — БД не трогаем,
аккаунт удалять нельзя (DELETE запрещён), поэтому email делаем одноразовым
и при ПССЕ (создании) сразу логаутимся и помечаем факт в логе.
"""
import json
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_utils import launch, goto, CFG  # noqa: E402

OUT = Path(__file__).resolve().parent / "results" / "evidence_1212"


def now():
    return datetime.now().strftime("%d.%m.%Y %H:%M:%S")


def main():
    p, b = launch()
    rec = {"at": now(), "checks": []}
    try:
        ctx = b.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.set_default_timeout(30000)
        # сеть к стенду периодически «моргает» — ретраи goto
        for i in range(6):
            try:
                goto(page, CFG["register_url"], 1500)
                break
            except Exception as e:
                print(f"goto retry {i}: {str(e)[:80]}")
                time.sleep(4)
        else:
            raise SystemExit("register.php недоступен (6 попыток)")

        uniq = f"p13{int(time.time())}@kroha.test"
        page.fill('input[name="name"]', "Проба 13")
        page.fill('input[name="email"]', uniq)
        page.fill('input[name="city"]', "Москва")
        page.fill('input[name="password"]', "tttttttt")
        page.fill('input[name="password2"]', "tttttttt")
        chk = page.locator("input[type=checkbox][name=agree]").first
        if chk.count() and not chk.is_checked():
            chk.check()
        page.wait_for_timeout(300)

        page.click('form:has(input[name="password2"]) button[type=submit]')
        # серверная валидация с редиректом — ждём дольше официального чекера
        page.wait_for_timeout(4000)

        errors = page.evaluate("""() => {
            const out = [];
            document.querySelectorAll('.field-error,.alert,[role=alert],'
                + '[id*=error],[class*=error],[class*=invalid]')
                .forEach(el => {
                    const r = el.getBoundingClientRect();
                    if (r.width > 0 && r.height > 0 && el.innerText.trim()) {
                        out.push({cls: el.className.slice(0, 60),
                                  txt: el.innerText.trim().slice(0, 300)});
                    }
                });
            return out;
        }""")
        txt = page.evaluate("() => document.body.innerText")
        rec["checks"].append({
            "url": page.url,
            "errors": errors,
            "rate_limit": "Слишком много регистраций" in txt,
            "created": ("account" in page.url or "kabinet" in page.url
                        or "добро пожаловать" in txt.lower()),
            "pwd_error_text": [e["txt"] for e in errors if "Пароль" in e["txt"]],
            "at": now(),
        })
        print(json.dumps(rec["checks"][-1], ensure_ascii=False, indent=1))
    finally:
        b.close()
        p.stop()

    (OUT / "p13_15.12.json").write_text(
        json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    print("saved", OUT / "p13_15.12.json")


if __name__ == "__main__":
    main()
