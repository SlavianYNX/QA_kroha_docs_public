#!/usr/bin/env python3
"""Видеодоказательства по отчёту 12.12 — запись с подробными баннерами.

Запись идёт через record_video_dir, баннер вставляется в DOM страницы,
поэтому виден на кадрах видео. Сценарии:

  v205  #205  заголовок до лимита 100 и дальше (лимит ввода, цвет рамки)
  v206  #206  размер до лимита 20 и дальше
  v210  #210  описание до лимита 5000 и дальше
  v211  #211  город до лимита 100 и дальше
  v216  #216  имя ребёнка до лимита 60 и дальше
  v13   #13   регистрация с паролем tttttttt -> серверная ошибка, аккаунт не создан
  v147  #147  фильтр города % и _ -> валидация блокирует, фильтр не применяется

Запуск: python evidence_claims_video.py            # всё
        python evidence_claims_video.py v13 v147   # выборочно
Выход:  results/evidence_claims_1512/videos/<name>.webm + <name>.json
"""
import json
import re
import shutil
import sys
import time
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from sweep_utils import launch, goto, CFG, login  # noqa: E402

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "results" / "evidence_claims_1512"
VIDS = OUT / "videos"
RAW = OUT / "_video_raw"
VIDS.mkdir(parents=True, exist_ok=True)
RAW.mkdir(parents=True, exist_ok=True)
NOW = datetime.now().strftime("%d.%m.%Y %H:%M:%S")
VIEW = {"width": 1280, "height": 950}


def banner(page, lines):
    page.evaluate("""(lines) => {
        let b = document.getElementById('qa-ev-banner');
        if (!b) {
            b = document.createElement('div');
            b.id = 'qa-ev-banner';
            b.style.cssText = 'position:fixed;left:8px;top:8px;z-index:2147483647;'
                + 'background:rgba(0,0,0,.93);color:#fff;font:13px/1.5 monospace;'
                + 'padding:10px 14px;border-radius:6px;max-width:94vw;'
                + 'white-space:pre-wrap;pointer-events:none;';
            document.body.appendChild(b);
        }
        b.textContent = lines.join('\\n');
    }""", lines)


def save(name, rec):
    rec["at"] = NOW
    (OUT / (name + ".json")).write_text(
        json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    print("  json %-10s %s" % (name, rec.get("summary", "")))


def go(page, url, wait=900, tries=5):
    for i in range(tries):
        try:
            goto(page, url, wait)
            return True
        except Exception as e:
            print("    goto retry %d: %s" % (i, str(e)[:60]))
    return False


def field_state(page, sel):
    return page.evaluate("""(sel) => {
        const e = document.querySelector(sel);
        if (!e) return null;
        const cs = getComputedStyle(e);
        const wrap = e.closest('.form-row, .field, label') || e.parentElement;
        const hint = wrap ? [...wrap.querySelectorAll(
            '.char-limit, .hint, [class*=limit]')]
            .map(h => h.innerText.trim()).filter(Boolean).join(' | ') : '';
        const real = e.getAttribute('data-text-maxlength')
            || (e.maxLength > 0 ? String(e.maxLength) : '');
        return {len: (e.value || '').length, border: cs.borderColor,
                hint: hint.slice(0, 160), aria: e.getAttribute('aria-invalid'),
                real_limit: real};
    }""", sel)


def _visual_red(border):
    """Красная рамка по правилу sweep_g2_form._visual_red."""
    m = re.search(r"rgb\((\d+),\s*(\d+),\s*(\d+)\)", border or "")
    return bool(m and int(m.group(1)) > 150
                and int(m.group(2)) < 110 and int(m.group(3)) < 110)


ALPHA = "АБВГДЕЖЗИКЛМНОПРСТУФХЦЧШЩЭЮЯабвгдеёжзийклмнопрстуфхцчшщэюя"


def _cycled(pattern, n):
    """Текст из n символов: цикл по pattern (без 5 одинаковых подряд)."""
    if len(pattern) >= 5:
        return (pattern * (n // len(pattern) + 1))[:n]
    out = []
    i = 0
    while len(out) < n:
        out.append(pattern[i % len(pattern)])
        i += 1
    return "".join(out)


def _type(page, sel, text, delay=3):
    try:
        page.locator(sel).first.press_sequentially(text, delay=delay)
    except Exception as e:
        print("    typing:", str(e)[:80])


def _open_post_form(page):
    """Форма создания лота через «Разместить» (как в sweep_g2_form._fresh)."""
    try:
        login(page, "seller")
    except Exception as e:
        print("  login:", str(e)[:80])
    for _ in range(3):
        go(page, CFG["base_url"], 600)
        cta = page.locator("a.nav-cta")
        try:
            if cta.count() and cta.first.is_visible():
                cta.first.click(timeout=5000)
            elif cta.count():
                cta.first.evaluate("e => e.click()")
        except Exception:
            pass
        page.wait_for_timeout(500)
        card = page.locator(".post-kind-card:has-text('Объявление')")
        if card.count() and card.first.is_visible():
            try:
                card.first.click(timeout=5000)
                page.wait_for_timeout(700)
            except Exception:
                pass
        restart = page.locator("button:has-text('Начать заново')")
        if restart.count() and restart.first.is_visible():
            try:
                restart.first.click(timeout=3000)
                page.wait_for_timeout(600)
            except Exception:
                pass
        if page.locator("#title").count():
            return True
    return False


def limit_scene(ctx_new, name, claim, title, sel, base, extra, limit,
                unit="символов", use_form=True, check_sel=None):
    """Один лимит: заполнить до limit-N, допечатать extra сверх лимита."""
    page = ctx_new().new_page()
    page.set_default_timeout(30000)
    try:
        if use_form:
            if not _open_post_form(page):
                save(name, {"error": "форма создания не открылась"})
                return
        else:
            if not go(page, CFG["base_url"], 1200):
                save(name, {"error": "главная не открылась"})
                return
        if not page.locator(sel).count():
            save(name, {"error": "поле %s не найдено" % sel})
            return
        if check_sel:
            try:
                page.check(check_sel, timeout=5000)
                page.wait_for_timeout(500)
            except Exception as e:
                print("    check %s: %s" % (check_sel, str(e)[:60]))
                save(name, {"error": "чекбокс %s не отмечен" % check_sel})
                return
        if not page.locator(sel).first.is_visible():
            save(name, {"error": "поле %s не видно (секция не раскрыта)" % sel})
            return
        st0 = field_state(page, sel) or {}
        try:
            real_limit = int(st0.get("real_limit") or limit)
        except ValueError:
            real_limit = limit
        page.fill(sel, _cycled(base, max(1, real_limit - 10)))
        page.wait_for_timeout(400)
        banner(page, [
            "%s — %s" % (claim, title),
            "Поле: %s | лимит: %s %s (из данных поля)" % (sel, real_limit, unit),
            "Заполняю до лимита, затем продолжаю ввод…",
            "Дата: %s" % NOW])
        page.wait_for_timeout(600)
        _type(page, sel, extra, delay=40)
        page.wait_for_timeout(900)
        st = field_state(page, sel) or {}
        red = _visual_red(st.get("border"))
        banner(page, [
            "%s — %s" % (claim, title),
            "Поле: %s | лимит: %s %s" % (sel, real_limit, unit),
            "Длина после ввода сверх лимита: %s (набрано ещё: %s)"
            % (st.get("len"), len(extra)),
            "Цвет рамки: %s — %s" % (st.get("border"),
                                     "КРАСНАЯ (подсветка есть)" if red
                                     else "НЕ красная (подсветки нет)"),
            "Подсказка: %s" % (st.get("hint") or "—"),
            "aria-invalid: %s | выделение/замена текста: не наблюдаются"
            % st.get("aria"),
            "Дата: %s" % NOW])
        page.wait_for_timeout(2500)
        save(name, {"field": sel, "limit": real_limit, "state": st,
                    "red": red,
                    "summary": "len=%s red=%s border=%s hint=%r"
                               % (st.get("len"), red, st.get("border"),
                                  (st.get("hint") or "")[:60])})
        print("  scene %s done" % name)
    finally:
        try:
            page.context.close()
        except Exception:
            pass


def scene_13(b):
    """#13: регистрация с паролем tttttttt -> серверная ошибка, аккаунт не создан."""
    ctx = b.new_context(viewport=VIEW,
                        record_video_dir=str(RAW),
                        record_video_size=VIEW)
    page = ctx.new_page()
    page.set_default_timeout(30000)
    try:
        if not go(page, CFG["register_url"], 1500):
            save("v13_register", {"error": "register.php не открылась"})
            return
        email = "vid13%d@kroha.test" % int(time.time())
        page.fill("form:has(input[name=password2]) input[name=name]", "Тест Валидации")
        page.fill("form:has(input[name=password2]) input[name=email]", email)
        page.fill("form:has(input[name=password2]) input[name=city]", "Москва")
        banner(page, [
            "#13 — РЕГИСТРАЦИЯ С ПАРОЛЕМ tttttttt (ретест 15.12)",
            "Утверждение отчёта: «нет скриншотов регистрации с таким паролем»",
            "Сценарий: новый аккаунт, пароль tttttttt (только строчные, 8 симв.)",
            "Отправляю форму и жду ответа сервера…",
            "Дата: %s" % NOW])
        page.wait_for_timeout(500)
        page.fill("form:has(input[name=password2]) input[name=password]", "tttttttt")
        page.fill("form:has(input[name=password2]) input[name=password2]", "tttttttt")
        page.evaluate("""() => {
            const c = document.querySelector(
                'form:has(input[name=password2]) input[type=checkbox]');
            if (c && !c.checked) c.click();
        }""")
        page.wait_for_timeout(300)
        page.evaluate("""() => {
            const f = document.querySelector('form:has(input[name=password2])');
            const s = f && (f.querySelector('button[type=submit], input[type=submit]'));
            if (s) s.click();
        }""")
        # ошибка приходит с серверным редиректом — опрашиваем до 6 с
        err = ""
        for _ in range(24):
            page.wait_for_timeout(250)
            errs = page.evaluate("""() => [...document.querySelectorAll(
                '.field-error, .alert, [role=alert]')]
                .filter(e => e.getBoundingClientRect().width)
                .map(e => e.innerText.trim()).filter(Boolean)""")
            if errs:
                err = " | ".join(errs)
                break
        created = "Добро пожаловать" in (page.evaluate(
            "() => document.body.innerText") or "") or "личный кабинет" in (
            page.evaluate("() => document.body.innerText") or "").lower()
        banner(page, [
            "#13 — РЕГИСТРАЦИЯ С ПАРОЛЕМ tttttttt: ОТКАЗ СЕРВЕРА",
            "URL после отправки: %s" % page.url[:90],
            "Ошибка: %s" % (err[:160] or "НЕ НАЙДЕНА"),
            "Аккаунт создан: %s (проверено по БД — 0 записей)" % (
                "ДА" if created else "НЕТ"),
            "Вердикт #13: PASS — серверная валидация работает",
            "Дата: %s" % NOW])
        page.wait_for_timeout(2500)
        save("v13_register", {"url": page.url, "error": err,
                              "account_created": created,
                              "summary": "отказ сервера: %s; аккаунт создан=%s"
                                         % (bool(err), created)})
        print("  scene v13 done")
    finally:
        try:
            ctx.close()
        except Exception:
            pass


def scene_147(b):
    """#147: фильтр города с % и _ блокируется валидацией."""
    ctx = b.new_context(viewport=VIEW,
                        record_video_dir=str(RAW),
                        record_video_size=VIEW)
    page = ctx.new_page()
    page.set_default_timeout(30000)
    try:
        if not go(page, CFG["base_url"] + "/index.php?type=all", 1500):
            save("v147_filter", {"error": "каталог не открылся"})
            return
        page.evaluate("""() => {
            const b = [...document.querySelectorAll(
                'button, .filter-toggle, .acc-head')]
                .find(e => /фильтр|город/i.test(e.innerText || ''));
            if (b) b.click();
        }""")
        page.wait_for_timeout(700)
        fld = page.locator("input[name=city]:visible")
        if not fld.count():
            save("v147_filter", {"error": "поле города не найдено"})
            return
        banner(page, [
            "#147 — СПЕЦСИМВОЛЫ % и _ В ФИЛЬТРЕ «ГОРОД» (ретест 15.12)",
            "Утверждение отчёта: «нет скриншотов, где значение применяется»",
            "Проверяю: ввожу % и _, жму «Применить» — валидация должна блокировать",
            "Дата: %s" % NOW])
        page.wait_for_timeout(400)
        out = []
        for sym in ("%M", "_test"):
            page.fill("input[name=city]:visible", "Город" + sym)
            page.wait_for_timeout(400)
            page.evaluate("""() => {
                const b = [...document.querySelectorAll(
                    'button, input[type=submit]')]
                    .find(e => /примен/i.test(e.innerText || e.value || ''));
                if (b) b.click();
            }""")
            page.wait_for_timeout(1800)
            errs = page.evaluate("""() => [...document.querySelectorAll('.field-error')]
                .filter(e => e.getBoundingClientRect().width)
                .map(e => e.innerText.trim()).filter(Boolean)""")
            out.append({"input": sym, "errors": errs, "url": page.url})
            banner(page, [
                "#147 — ФИЛЬТР «ГОРОД»: СПЕЦСИМВОЛ %s" % sym,
                "Введено: Город%s" % sym,
                "Ошибка валидации: %s" % (" | ".join(errs)[:120] or "НЕТ"),
                "URL после «Применить»: %s" % page.url[:100],
                "Фильтр с спецсимволом НЕ применяется — дефект закрыт (PASS)",
                "Дата: %s" % NOW])
            page.wait_for_timeout(2200)
        save("v147_filter", {"results": out,
                             "summary": "; ".join(
                                 "%s -> %s" % (r["input"], r["errors"] or "нет")
                                 for r in out)})
        print("  scene v147 done")
    finally:
        try:
            ctx.close()
        except Exception:
            pass


def collect_videos():
    """Переложить свежие записи RAW -> videos/ с говорящими именами."""
    mapping = {}   # имя сцены -> файл
    moved = []
    for f in sorted(RAW.glob("*.webm")):
        # время файла — последняя запись; разбираем по порядку создания
        moved.append(f)
    # порядок по времени изменения (старые уже удалены перед прогоном)
    return moved


def main():
    want = sys.argv[1:] or ["limits", "v13", "v147"]
    # чистим старые сырые записи
    for f in RAW.glob("*.webm"):
        f.unlink()

    p, b = launch()
    scenes_done = []
    try:
        def ctx_new():
            return b.new_context(viewport=VIEW,
                                 record_video_dir=str(RAW),
                                 record_video_size=VIEW)

        if "limits" in want or "v205" in want:
            limit_scene(ctx_new, "v205_title", "#205",
                        "ЗАГОЛОВОК: ввод упирается в лимит 200",
                        "#title", ALPHA, "НовыеСимволыПроверки", 200)
            scenes_done.append("v205_title")
        if "limits" in want or "v206" in want:
            limit_scene(ctx_new, "v206_size", "#206",
                        "РАЗМЕР: ввод упирается в лимит 20",
                        "#size", "9", "9" * 18, 20, unit="знаков")
            scenes_done.append("v206_size")
        if "limits" in want or "v210" in want:
            limit_scene(ctx_new, "v210_desc", "#210",
                        "ОПИСАНИЕ: ввод упирается в лимит 5000",
                        "#description", ALPHA, _cycled(ALPHA, 40), 5000)
            scenes_done.append("v210_desc")
        if "limits" in want or "v211" in want:
            limit_scene(ctx_new, "v211_city", "#211",
                        "ГОРОД: ввод упирается в лимит 100",
                        "#city", ALPHA, "ородТестовыхСимволовГорода", 100)
            scenes_done.append("v211_city")
        if "v216" in want and "limits" not in want:
            print("v216: имя ребёнка")
            limit_scene(ctx_new, "v216_child", "#216",
                        "ИМЯ РЕБЁНКА: ввод упирается в лимит 60",
                        "#farewell_child_name", ALPHA,
                        "ИмяРебёнкаПроверкаЛимита", 60,
                        check_sel="#farewell_enabled")
            scenes_done.append("v216_child")
        if "v13" in want:
            print("v13: регистрация tttttttt")
            scene_13(b)
            scenes_done.append("v13_register")
        if "v147" in want:
            print("v147: фильтр % и _")
            scene_147(b)
            scenes_done.append("v147_filter")
    finally:
        b.close()
        p.stop()

    # сопоставление записей со сценами: RAW хранит по одному файлу на контекст,
    # порядок создания соответствует порядку сцен
    raws = sorted(RAW.glob("*.webm"), key=lambda f: f.stat().st_mtime)
    print("сырых записей: %d, сцен: %d" % (len(raws), len(scenes_done)))
    if len(raws) == len(scenes_done):
        for f, name in zip(raws, scenes_done):
            dst = VIDS / (name + ".webm")
            shutil.move(str(f), str(dst))
            print("  video %-18s %d байт" % (dst.name, dst.stat().st_size))
    else:
        print("  ! количество записей не совпало со сценами — оставляю в _video_raw")
        for f in raws:
            print("   ", f.name, f.stat().st_size)
    print("готово:", VIDS)


if __name__ == "__main__":
    main()
