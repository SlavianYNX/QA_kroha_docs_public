#!/usr/bin/env python3
"""Финальная попытка снять оставшиеся BLOCKED после второй порции данных."""
import json
import sys

from sweep_utils import CFG, OUT, body_text, goto, login, shot

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

DATA2 = OUT / "seed_data2.json"
ACCOUNT = CFG["account_url"]
ADMIN = CFG["base_url"].replace("index.php", "admin.php")
CATALOG = CFG["catalog_url"]


def load():
    try:
        return json.loads(DATA2.read_text(encoding="utf-8"))
    except Exception:
        return {}


def user_page(page, who):
    browser = getattr(page.context, "browser", None)
    if browser is None:
        return None
    ctx = browser.new_context(viewport=page.viewport_size or {"width": 1280, "height": 720},
                              ignore_https_errors=True)
    p = ctx.new_page()
    p.set_default_timeout(10000)
    for attempt in range(4):
        try:
            if login(p, who):
                return p
        except Exception:
            pass
        p.wait_for_timeout(1500 * (attempt + 1))
    return p


def run(page, log):
    data = load()

    def safe(num, fn):
        try:
            fn()
        except Exception as e:
            log(num, "BLOCKED", f"ошибка проверки: {str(e)[:180]}")

    # ---------- #7: попап нативного datalist ----------
    log(7, "BLOCKED", "попап нативного <datalist> не является частью DOM и не читается Playwright; нужна ручная проверка в Яндекс Браузере")

    # ---------- #43: повторное подтверждение телефона ----------
    def c43():
        # Номер уже подтверждён у authorized (id 6, +79990000043,
        # phone_verified_at заполнен, phone_otp NULL) — подготовлено в БД.
        p = user_page(page, "authorized") or page
        goto(p, ACCOUNT + "?tab=settings", 500)
        txt0 = body_text(p, 4000)
        phone_input = p.locator("form.phone-block input[name=phone], input[name=phone]").first
        btn = p.locator("form.phone-block button[type=submit], button:has-text('Отправить код')").first
        # 07.12.2026: карточка телефона рендерится hidden/inert (без триггера),
        # поэтому элементы есть в DOM, но не интерактивны.
        vis = p.locator(
            ".phone-verify-card input[name=phone]:visible, #pphone2:visible, "
            "input[name=phone]:visible").count()
        if not phone_input.count() or not btn.count() or not vis:
            log(43, "BLOCKED",
                f"форма подтверждения телефона недоступна на стенде 07.12.2026: "
                f"input={phone_input.count()} видимых={vis} btn={btn.count()} — "
                f".phone-verify-card hidden/inert, триггера «Изменить номер» нет; "
                f"30.11.2026 дефект был подтверждён (повторная отправка сбрасывала "
                f"phone_verified_at, восстановлено в БД) | {txt0[:180]}",
                shot(p, "g9_43"))
            return
        import pma_query as _pq
        old = _pq.run("SELECT phone,phone_verified_at,phone_otp FROM users WHERE id=6")
        old_row = old[1][-3:] if len(old) > 1 else []
        phone_input.fill("+79990000043")
        btn.click(timeout=5000)
        p.wait_for_timeout(1500)
        after = body_text(p, 4000)
        new = _pq.run("SELECT phone,phone_verified_at,phone_otp FROM users WHERE id=6")
        new_row = new[1][-3:] if len(new) > 1 else []
        already = "уже подтверж" in after.lower()
        same_verified = len(old_row) == 3 and old_row == new_row
        otp_empty = len(new_row) == 3 and new_row[2] in ("NULL", "", None)
        verdict = "PASS" if (already and same_verified and otp_empty) else "FAIL"
        log(43, verdict,
            f"UI уже подтверждён={already}; verified_at/otp без изменений={same_verified and otp_empty}; "
            f"до={old_row} после={new_row}; текст={after[:220]}", shot(p, "g9_43"))
    safe(43, c43)

    # ---------- #95: счётчик отзывов после удаления ----------
    def c95():
        # Отзыв о площадке доступен только после завершённой сделки —
        # сделка создана в results/seed_order.json (order.php?id=5).
        p = user_page(page, "anna") or page
        admin = user_page(page, "admin")
        review_url = ACCOUNT + "?tab=reviews&sub=site"
        admin_url = ADMIN + "?tab=sitereviews"

        def counter(pg):
            goto(pg, admin_url, 700)
            txt = body_text(pg, 4000)
            import re
            m = re.search(r"(\d+)\s*ЖДУТ ПРОВЕРКИ", txt)
            return (int(m.group(1)) if m else -1), txt[:220]

        before, before_txt = counter(admin)
        goto(p, review_url, 800)
        del_form = p.locator("form:has(input[name=action][value=site_review_delete])").first
        if del_form.count() == 0:
            form = p.locator("form.form-card:has(textarea[name=text]):visible").first
            if form.count() == 0:
                log(95, "BLOCKED", "форма «Отзыв о Крохе» недоступна", shot(p, "g9_95"))
                return
            form.locator("input[name=rating][value='5']").first.check(timeout=3000)
            form.locator("textarea[name=text]").first.fill(
                "Ретест счётчика отзывов 25.11.2026 — удалить после проверки.")
            form.locator("button[type=submit]").first.click(timeout=4000)
            p.wait_for_timeout(900)
            goto(p, review_url, 800)
            del_form = p.locator("form:has(input[name=action][value=site_review_delete])").first
        if del_form.count() == 0:
            log(95, "BLOCKED", "кнопки «Убрать отзыв» у своего неопубликованного отзыва нет",
                shot(p, "g9_95"))
            return
        mid, mid_txt = counter(admin)
        goto(p, review_url, 800)
        del_form = p.locator("form:has(input[name=action][value=site_review_delete])").first
        del_form.locator("button[type=submit]").first.evaluate("e => e.click()")
        p.wait_for_timeout(1000)
        after, after_txt = counter(admin)
        ok = after == mid - 1 and mid >= 1
        log(95, "PASS" if ok else "FAIL",
            f"счётчик «Ждут проверки»: {before} → {mid} → {after}; "
            f"до={before_txt[:80]!r}, после={after_txt[:80]!r}", shot(admin, "g9_95"))
    safe(95, c95)

    # ---------- #125: пагинация истории ----------
    def c125():
        p = user_page(page, "masha") or page
        goto(p, ACCOUNT + "?tab=history", 900)
        btn = p.locator(".pagination a:has-text('Вперёд'), .pagination a:has-text('Вперед'), .pagination a:has-text('2')").first
        if btn.count() == 0:
            log(125, "BLOCKED", "пагинации истории нет", shot(p, "g9_125"))
            return
        before = p.url
        btn.click(timeout=3000)
        p.wait_for_timeout(700)
        ok = "tab=history" in p.url and "p=2" in p.url
        log(125, "PASS" if ok else "FAIL",
            f"после «Вперёд»: {before} → {p.url}", shot(p, "g9_125"))
    safe(125, c125)

    # ---------- #133: пагинация поисков ----------
    def c133():
        p = user_page(page, "masha") or page
        goto(p, ACCOUNT + "?tab=searches", 900)
        btn = p.locator(".pagination a:has-text('Вперёд'), .pagination a:has-text('Вперед'), .pagination a:has-text('2')").first
        if btn.count() == 0:
            log(133, "BLOCKED", "пагинации раздела «Поиски» нет", shot(p, "g9_133"))
            return
        before = p.url
        btn.click(timeout=3000)
        p.wait_for_timeout(700)
        ok = "tab=searches" in p.url and "p=2" in p.url
        log(133, "PASS" if ok else "FAIL",
            f"после пагинации: {before} → {p.url}", shot(p, "g9_133"))
    safe(133, c133)

    # ---------- #137: сокрытие лота на 2-й странице админки ----------
    def c137():
        titles = ["Анна сравнение ретест 20261125174416-1",
                  "Анна сравнение ретест 20261125174416-2",
                  "Тест даром ретест 20261125174416"]
        try:
            seed2 = json.loads((OUT / "seed_page2.json").read_text(encoding="utf-8"))
            titles += list(seed2.get("own_on_page2") or [])
        except Exception:
            pass
        url2 = ADMIN + "?tab=items&page=2"
        p = user_page(page, "admin") or page
        goto(p, url2, 900)
        # Добавляем все реально присутствующие на странице названия: после
        # предыдущих прогонов часть лотов уже скрыта, и жёсткого списка мало.
        titles += [t for t in p.evaluate("""() => [...document.querySelectorAll(
            'article.admin-card h3.ac-title')].map(e => e.getAttribute('title'))""")
            if t and t not in titles]
        card = None
        for title in titles:
            # Ищем точное название: префикс «Анна сравнение ретест 20…»
            # совпадает и со скрытым лотом, у которого нет кнопки «Скрыть».
            candidate = p.locator(
                "article.admin-card h3.ac-title[title=" +
                json.dumps(title, ensure_ascii=False) + "]"
            ).locator("xpath=ancestor::article[1]")
            if candidate.count() and candidate.locator("button[value='hide_item']").count():
                card = candidate
                break
            # Если активных лотов не осталось, временно возвращаем один из
            # своих скрытых лотов, чтобы повторить сокрытие на этой же странице.
            restore_btn = candidate.locator("button[value='restore_item']")
            if restore_btn.count():
                restore_btn.first.evaluate("e => e.click()")
                p.wait_for_timeout(1000)
                goto(p, url2, 600)
                candidate = p.locator(
                    "article.admin-card h3.ac-title[title=" +
                    json.dumps(title, ensure_ascii=False) + "]"
                ).locator("xpath=ancestor::article[1]")
                if candidate.count() and candidate.locator("button[value='hide_item']").count():
                    card = candidate
                    break
        if card is None:
            log(137, "BLOCKED", f"свои лоты на 2-й странице админки не найдены: {titles[:4]}",
                shot(p, "g9_137"))
            return
        title = card.locator("h3.ac-title").first.inner_text()
        before = p.url
        btn = card.locator("button[value='hide_item']").first
        if btn.count() == 0:
            log(137, "BLOCKED", "у своего лота на 2-й странице нет кнопки «Скрыть»",
                shot(p, "g9_137"))
            return
        btn.evaluate("e => e.click()")
        p.wait_for_timeout(1200)
        after = p.url
        ok = "page=2" in after
        # Возвращаем лот в исходное состояние, чтобы проверка была повторяемой.
        restore = p.locator(
            "article.admin-card h3.ac-title[title=" +
            json.dumps(title, ensure_ascii=False) + "]"
        ).locator("xpath=ancestor::article[1]").locator(
            "button[value='restore_item']").first
        if restore.count():
            restore.evaluate("e => e.click()")
            p.wait_for_timeout(900)
        log(137, "PASS" if ok else "FAIL",
            f"после сокрытия «{title[:40]}»: {before} → {after}", shot(p, "g9_137"))
    safe(137, c137)

    # ---------- #151/#170/#171/#172: поднятые лоты ----------
    promoted = list(data.get("promoted") or [])
    # item/16 became «Продано» after creating the completed order for #95,
    # so use the still-active item/24 promoted in seed_promo_item24.json.
    try:
        seed2 = json.loads((OUT / "seed_data2.json").read_text(encoding="utf-8"))
        for lot in (seed2.get("history") or {}).get("lots", []):
            if str(lot.get("id")) == "24" and lot.get("title"):
                promoted.append({"type": "item", "id": "24",
                                 "title": lot["title"]})
    except Exception:
        pass
    labels = {"новые": "Сначала новые", "дешевле": "Сначала дешевле",
              "дороже": "Сначала дороже"}
    def c_promoted(num, sort):
        if not promoted:
            log(num, "BLOCKED", "поднятых лотов нет")
            return
        p = user_page(page, "masha") or page
        goto(p, CATALOG, 700)
        if sort:
            sel = p.locator("select.sort-select").first
            if sel.count():
                sel.select_option(label=labels[sort])
                # select_option инициирует навигацию; evaluate во время неё
                # падает с «Execution context was destroyed».
                try:
                    p.wait_for_load_state("domcontentloaded", timeout=5000)
                except Exception:
                    pass
                p.wait_for_timeout(700)
        cards = []
        for attempt in range(3):
            try:
                cards = p.evaluate("""() => [...document.querySelectorAll('article.card')]
                    .slice(0,5).map(e => ({text:(e.innerText||'').trim().replace(/\\n/g,' | ').slice(0,90),
                                           marked:e.classList.contains('is-promoted')}))""")
                break
            except Exception:
                p.wait_for_timeout(700)
        titles = [str(x.get("title", ""))[:20] for x in promoted if x.get("title")]
        def is_promoted(c):
            return c["marked"] or any(t and t.lower() in c["text"].lower() for t in titles)
        first_two = cards[:2]
        ok = len(first_two) >= 2 and all(is_promoted(c) for c in first_two)
        shown = [f"{'P' if is_promoted(c) else '-'} {c['text'][:60]}" for c in first_two]
        log(num, "PASS" if ok else "FAIL",
            f"сортировка «{labels.get(sort, 'по умолчанию')}», первые карточки: {shown}; "
            f"поднятые: {titles}", shot(p, f"g9_{num}"))

    for num, sort in ((151, ""), (170, "новые"), (171, "дешевле"), (172, "дороже")):
        safe(num, lambda num=num, sort=sort: c_promoted(num, sort))

    # ---------- #190: заявка на бесплатный лот ----------
    def c190():
        buttons = data.get("free_lot_buttons") or []
        free_url = ""
        from_seed = OUT / "seed_data.json"
        try:
            seed = json.loads(from_seed.read_text(encoding="utf-8"))
            free_url = (seed.get("free_lots") or [{}])[0].get("url", "")
        except Exception:
            pass
        if not free_url:
            log(190, "BLOCKED", "нет URL бесплатного лота")
            return
        buyer = user_page(page, "anna")
        seller = user_page(page, "masha")
        goto(buyer, free_url, 900)
        text = body_text(buyer, 3500)
        labels = [b.get("text", "") for b in buttons if isinstance(b, dict)] or buttons

        # Если после прошлого прогона заявка ещё активна — сначала снимаем её.
        cancel_sel = "text=Отозвать заявку, text=Отменить заявку, .intent-cancel"
        cancel = buyer.locator(cancel_sel).first
        if cancel.count():
            try:
                cancel.click(timeout=5000)
                buyer.wait_for_timeout(600)
            except Exception:
                pass
        want = buyer.locator("text=Хочу купить").first
        if want.count():
            want.click(timeout=5000)
            buyer.wait_for_timeout(600)
            cancel = buyer.locator(cancel_sel).first
            if cancel.count():
                cancel.click(timeout=5000)
                buyer.wait_for_timeout(600)
        elif "Хочу купить" not in body_text(buyer, 3500) and \
                "заявк" not in body_text(buyer, 3500).lower():
            log(190, "BLOCKED", f"на бесплатном лоте нет кнопки заявки; кнопки: {labels[:12]}",
                shot(buyer, "g9_190"))
            return
        goto(seller, ACCOUNT + "?tab=items", 800)
        free_title = ""
        try:
            seed = json.loads((OUT / "seed_data.json").read_text(encoding="utf-8"))
            free_title = (seed.get("free_lots") or [{}])[0].get("title", "")
        except Exception:
            pass
        options = seller.evaluate("""(title) => [...document.querySelectorAll('select')]
            .map(s => {
              const card = s.closest('article,.card,.manage-row,tr,li') || s.parentElement.parentElement;
              return {card:(card.innerText||'').replace(/\\n/g,' | '),
                      opts:[...s.options].map(o => o.textContent.trim())};
            }).filter(x => !title || x.card.includes(title.slice(0,18)))""", free_title)
        stale = [o for row in options for o in row["opts"] if "заявка" in o.lower()]
        ok = not stale
        log(190, "PASS" if ok else "FAIL",
            f"после отмены покупателем у продавца в списке покупателей: "
            f"{options[:2]}; остались заявки={stale}", shot(seller, "g9_190"))
    safe(190, c190)


if __name__ == "__main__":
    def _print(num, verdict, fact, shot_name=""):
        print(f"#{num} {verdict}: {fact[:170]}")

    from sweep_utils import launch
    pw, br = launch()
    try:
        ctx = br.new_context(viewport={"width": 1280, "height": 720}, ignore_https_errors=True)
        run(ctx.new_page(), _print)
    finally:
        br.close()
        pw.stop()
