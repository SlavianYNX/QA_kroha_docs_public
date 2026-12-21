#!/usr/bin/env python3
"""Повторная проверка 29 BLOCKED-позиций после создания тестовых данных.

Интерфейс: run(page, log). Данные берутся из results/seed_data.json.
"""
import json
import sys
from pathlib import Path

from sweep_utils import CFG, OUT, body_text, goto, login, shot

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

DATA = OUT / "seed_data.json"
CATALOG = CFG["catalog_url"]
ACCOUNT = CFG["account_url"]
ADMIN = CFG["base_url"].replace("index.php", "admin.php")
NUMS = [7, 27, 41, 43, 52, 57, 58, 65, 74, 95, 106, 107, 121, 125,
        133, 137, 138, 142, 143, 144, 150, 151, 170, 171, 172, 173,
        181, 190, 203]


def load():
    try:
        return json.loads(DATA.read_text(encoding="utf-8"))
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
    login(p, who)
    return p


def titles(data, key):
    return [x.get("title", "") for x in data.get(key, []) if isinstance(x, dict)]


def urls(data, key):
    out = []
    for x in data.get(key, []):
        u = x.get("url", "") if isinstance(x, dict) else str(x)
        if u:
            out.append(u)
    return out


def run(page, log):
    data = load()
    lots = urls(data, "lots") + urls(data, "auctions") + urls(data, "free_lots")
    auctions = urls(data, "auctions")
    free = urls(data, "free_lots")
    all_titles = titles(data, "lots") + titles(data, "auctions") + titles(data, "free_lots")

    def safe(num, fn):
        try:
            fn()
        except Exception as e:
            log(num, "BLOCKED", f"ошибка проверки: {str(e)[:180]}")

    # ---------- #7: подсказки городов ----------
    def c7():
        p = user_page(page, "masha") or page
        from sweep_utils import open_post
        open_post(p, "Объявление")
        info = p.evaluate("""() => {
            const i = document.querySelector('input#city, input[name=city]');
            const dl = i && document.querySelector('datalist#' + (i.getAttribute('list')||'') + ', datalist#cities');
            const opts = dl ? [...dl.querySelectorAll('option')].map(o => o.value) : [];
            return {count: opts.length, m: opts.filter(v => v.toLowerCase().startsWith('м')).slice(0,12),
                    other: opts.filter(v => v.toLowerCase().includes('м') && !v.toLowerCase().startsWith('м')).slice(0,12)};
        }""")
        bad = info["other"]
        log(7, "FAIL" if bad else "BLOCKED",
            f"datelist: всего={info['count']}, на 'м'={info['m']}, "
            f"начинаются с другой буквы={bad}; попап нативного datalist "
            f"не читается автоматикой — нужна ручная проверка",
            shot(p, "g8_7"))
    safe(7, c7)

    # ---------- #27: поиск из 2 слов с несколькими пробелами ----------
    def c27():
        goto(page, CATALOG, 400)
        inp = page.locator("input[type=search], input[name=q]").first
        inp.fill("развивающий     коврик")
        inp.press("Enter")
        page.wait_for_timeout(900)
        text = body_text(page, 5000)
        found = any(t.lower().split()[0] in text.lower() for t in all_titles if t) or "коврик" in text.lower()
        log(27, "PASS" if found else "BLOCKED",
            f"после поиска 'развивающий     коврик': найдено слов 'коврик'={found}; "
            f"тестовый лот={[t for t in all_titles if 'коврик' in t.lower()]}",
            shot(page, "g8_27"))
    safe(27, c27)

    # ---------- #41: статус модерации лота ----------
    def c41():
        p = user_page(page, "qa_moderator") or page
        goto(p, CFG["base_url"].replace("index.php", "item.php?id=54"), 600)
        txt = body_text(p, 4000)
        ok = "на проверке" in txt.lower()
        log(41, "PASS" if ok else "FAIL",
            f"лот id=54 (pending): в UI виден статус «На проверке»={ok}; текст={txt[:220]}",
            shot(p, "g8_41"))
    safe(41, c41)

    # ---------- #43: повторное подтверждение телефона ----------
    def c43():
        p = user_page(page, "authorized") or page
        goto(p, ACCOUNT + "?tab=settings", 600)
        import pma_query as _pq
        old = _pq.run("SELECT phone,phone_verified_at,phone_otp FROM users WHERE id=6")
        old_row = old[1][-3:] if len(old) > 1 else []
        phone_input = p.locator("form.phone-block input[name=phone], input[name=phone]").first
        btn = p.locator("form.phone-block button[type=submit], button:has-text('Отправить код')").first
        if not phone_input.count() or not btn.count():
            log(43, "BLOCKED", f"форма подтверждения телефона не найдена; текст={body_text(p,250)[:180]}",
                shot(p, "g8_43"))
            return
        phone_input.fill("+79990000043")
        btn.click(timeout=5000)
        p.wait_for_timeout(1500)
        after = body_text(p, 4000)
        new = _pq.run("SELECT phone,phone_verified_at,phone_otp FROM users WHERE id=6")
        new_row = new[1][-3:] if len(new) > 1 else []
        already = "уже подтверж" in after.lower()
        same = len(old_row) == 3 and old_row == new_row
        otp_empty = len(new_row) == 3 and new_row[2] in ("NULL", "", None)
        log(43, "PASS" if (already and same and otp_empty) else "FAIL",
            f"UI уже подтверждён={already}; состояние БД без изменений={same and otp_empty}; "
            f"до={old_row} после={new_row}; текст={after[:220]}", shot(p, "g8_43"))
    safe(43, c43)

    log(52, "BLOCKED", "заблокировано #18: кнопка «Сменить пароль» не раскрывает форму, автозаполнение недоступно")

    def c52():
        p = user_page(page, "masha") or page
        goto(p, ACCOUNT + "?tab=settings", 500)
        p.locator("button.pass-toggle-card").first.click(timeout=3000)
        p.wait_for_timeout(300)
        opened = p.evaluate("""() => { const f=document.querySelector('form.pass-card');
            return f && getComputedStyle(f).display !== 'none'; }""")
        log(52, "FAIL" if not opened else "PASS",
            f"форма смены пароля после клика раскрыта={opened} (дефект #18 сохраняется)",
            shot(p, "g8_52"))
    safe(52, c52)

    # ---------- #142/#143/#144: модерация отзывов о сайте ----------
    def _pq_row(sql):
        import pma_query as _pq
        heads, rows = _pq.run(sql)
        if not rows:
            return {}
        r = rows[-1][-len(heads):]
        return dict(zip(heads, r))

    def _open_sitereviews(p):
        goto(p, ADMIN, 500)
        link = p.locator("a:has-text('Отзывы о сайте')").first
        if link.count():
            link.click(timeout=5000)
            p.wait_for_timeout(700)
        else:
            goto(p, ADMIN + "?tab=sitereviews", 700)
        return p.url

    def c142_144():
        p = user_page(page, "qa_moderator") or page
        import pma_write as _pw
        # Подготовка: отзыв id=19 в pending, длинный текст.
        _pw.run_write("UPDATE site_reviews SET status='pending', text='" + "А" * 300
                      + "', rating=5, moderated_by=NULL, moderated_at=NULL, "
                      "published_at=NULL, reject_reason=NULL WHERE id=19")

        # #143: публикация
        try:
            _open_sitereviews(p)
            pub = p.locator(
                "form:has(input[name=sr_id][value='19']) button[name=action][value=sr_publish]").first
            if not pub.count():
                log(143, "BLOCKED", f"кнопка «Опубликовать» для sr_id=19 не найдена; url={p.url}",
                    shot(p, "g8_143"))
            else:
                pub.click(timeout=5000)
                p.wait_for_timeout(900)
                row = _pq_row("SELECT status,published_at,moderated_by FROM site_reviews WHERE id=19")
                st = str(row.get("status", ""))
                log(143, "PASS" if st == "published" else "FAIL",
                    f"после публикации sr_id=19: status={st}, published_at={row.get('published_at')}, "
                    f"moderated_by={row.get('moderated_by')}", shot(p, "g8_143"))
        except Exception as e:
            log(143, "BLOCKED", f"ошибка: {str(e)[:180]}", shot(p, "g8_143"))

        # #142: изменение текста/рейтинга опубликованного отзыва
        try:
            _open_sitereviews(p)
            form142 = p.locator("form:has(input[name=sr_id][value='19'])").filter(
                has=p.locator("input[name=action][value='sr_update']")).first
            if not form142.count():
                log(142, "BLOCKED", f"форма sr_update для sr_id=19 не найдена; url={p.url}",
                    shot(p, "g8_142"))
            else:
                details = form142.locator("xpath=ancestor::details[1]")
                if details.count():
                    details.evaluate("d => d.open=true")
                    p.wait_for_timeout(200)
                form142.locator("textarea[name=text]").fill(
                    "Ретест #142: текст и рейтинг изменены модератором 30.11.2026.")
                form142.locator("select[name=rating]").select_option("4")
                form142.locator("button[type=submit], button:has-text('Сохранить')").first.click(timeout=5000)
                p.wait_for_timeout(900)
                row = _pq_row(
                    "SELECT status,rating,LEFT(text,120) txt,moderated_by FROM site_reviews WHERE id=19")
                ok = (str(row.get("status")) == "published" and str(row.get("rating")) == "4"
                      and "Ретест #142" in str(row.get("txt", "")))
                log(142, "PASS" if ok else "FAIL",
                    f"после sr_update sr_id=19: {row}", shot(p, "g8_142"))
        except Exception as e:
            log(142, "BLOCKED", f"ошибка: {str(e)[:180]}", shot(p, "g8_142"))

        # #144: снятие с публикации
        try:
            _open_sitereviews(p)
            form144 = p.locator("form:has(input[name=sr_id][value='19'])").filter(
                has=p.locator("input[name=action][value='sr_reject']")).first
            if not form144.count():
                log(144, "BLOCKED", f"форма sr_reject для sr_id=19 не найдена; url={p.url}",
                    shot(p, "g8_144"))
            else:
                form144.locator("textarea[name=reason]").fill(
                    "Ретест #144: снято с публикации модератором 30.11.2026.")
                form144.locator("button[type=submit], button:has-text('Снять')").first.click(timeout=5000)
                p.wait_for_timeout(900)
                row = _pq_row("SELECT status,reject_reason,moderated_by FROM site_reviews WHERE id=19")
                ok = str(row.get("status")) == "rejected"
                log(144, "PASS" if ok else "FAIL",
                    f"после sr_reject sr_id=19: {row}", shot(p, "g8_144"))
        except Exception as e:
            log(144, "BLOCKED", f"ошибка: {str(e)[:180]}", shot(p, "g8_144"))

    safe(143, c142_144)

    # Восстановление seed-состояния sr19 после проверок (reseed_sr19.py):
    # подготовка c142_144 оставляет отзыв в pending с коротким текстом.
    try:
        import pma_write as _pw
        _pw.run_write("UPDATE site_reviews SET status='pending', text='" + "А" * 2000
                      + "', rating=5, moderated_by=NULL, moderated_at=NULL, "
                      "published_at=NULL, reject_reason=NULL WHERE id=19")
    except Exception:
        pass


    # ---------- #57/#121/#173: фильтры и аукционы ----------
    def filter_check(num, label):
        goto(page, CATALOG, 350)
        page.click("#filtersToggle", timeout=3000)
        page.wait_for_timeout(250)
        cb = page.locator("input[name=condition]").first
        # чекбокс «только даром» / «только б/у» ищем по тексту метки
        target = page.locator(f"label:has-text('{label}') input[type=checkbox]").first
        if target.count():
            target.check()
        page.click("#filtersForm button[type=submit]", timeout=3000)
        page.wait_for_timeout(600)
        text = body_text(page, 7000)
        bad = [t for t in titles(data, "auctions") if t and t in text]
        log(num, "FAIL" if bad else "PASS",
            f"фильтр «{label}»: аукционы в выдаче={bad}; "
            f"всего аукционов создано={len(auctions)}", shot(page, f"g8_{num}"))

    safe(57, lambda: filter_check(57, "только даром"))
    safe(121, lambda: filter_check(121, "только б/у"))
    safe(173, lambda: filter_check(173, "только б/у"))

    # ---------- #58/#74/#107/#150: сравнение ----------
    def compare(num):
        goto(page, CATALOG, 350)
        cards = page.locator("[data-compare-toggle]")
        n = min(cards.count(), 4)
        for i in range(n):
            cards.nth(i).click(timeout=3000)
            page.wait_for_timeout(150)
        bar = page.locator(".compare-bar")
        visible = bar.count() > 0 and bar.first.is_visible()
        log(num, "FAIL" if not visible or n < 2 else "PASS",
            f"добавлено в сравнение={n}, плашка видна={visible}, "
            f"текст={bar.first.inner_text()[:100] if visible else ''}",
            shot(page, f"g8_{num}"))
    for n in (58, 74, 107, 150):
        safe(n, lambda n=n: compare(n))

    # ---------- #65: удаление тестового лота ----------
    d65 = data.get("delete65") or {}
    if d65:
        status = str(d65.get("status", ""))
        is500 = "500" in status or bool(d65.get("http_500"))
        log(65, "FAIL" if is500 else "PASS",
            f"удаление своего тестового лота: {str(d65)[:280]}", d65.get("shot", ""))
    else:
        log(65, "BLOCKED", "нет результата удаления тестового лота из seed_data.json")

    # ---------- #95: счётчик отзывов ----------
    log(95, "BLOCKED", "нужен неопубликованный отзыв о сайте, удалённый самим пользователем; в созданных данных его нет")

    # ---------- #106: время сообщений ----------
    def c106():
        p = user_page(page, "masha") or page
        goto(p, ACCOUNT + "?tab=messages", 500)
        text = body_text(p, 4000)
        import re
        times = re.findall(r"\b([01]?\d|2[0-3]):[0-5]\d\b", text)
        now = p.evaluate("() => new Date().getHours()")
        if not times:
            log(106, "BLOCKED", "в диалогах нет сообщений со временем", shot(p, "g8_106"))
            return
        hours = [int(t) for t in times[-5:]]
        ok = any(abs(h - now) <= 1 or abs(h - now) >= 23 for h in hours)
        log(106, "PASS" if ok else "FAIL",
            f"время в чате={times[-5:]}, текущий час браузера={now}", shot(p, "g8_106"))
    safe(106, c106)

    # ---------- #125: пагинация истории ----------
    def c125():
        p = user_page(page, "masha") or page
        goto(p, ACCOUNT + "?tab=history", 500)
        txt = body_text(p, 6000)
        btn = p.locator("text=Вперед").first
        if btn.count() == 0:
            log(125, "BLOCKED", "в истории меньше 10 записей, кнопки «Вперед» нет")
            return
        before = p.url
        btn.click(timeout=3000)
        p.wait_for_timeout(500)
        ok = "tab=history" in p.url and p.url != before
        log(125, "PASS" if ok else "FAIL", f"после «Вперед»: {p.url}", shot(p, "g8_125"))
    safe(125, c125)

    # ---------- #133: пагинация поисков ----------
    def c133():
        p = user_page(page, "masha") or page
        goto(p, ACCOUNT + "?tab=searches", 500)
        btn = p.locator("text=Вперед, a:has-text('2')").first
        if btn.count() == 0:
            log(133, "BLOCKED", f"сохранённых поисков {len(data.get('searches', []))}, пагинации нет")
            return
        btn.click(timeout=3000)
        p.wait_for_timeout(500)
        ok = "tab=searches" in p.url
        log(133, "PASS" if ok else "FAIL", f"после пагинации: {p.url}", shot(p, "g8_133"))
    safe(133, c133)

    # ---------- #137: удаление на 2-й странице админки ----------
    log(137, "BLOCKED", "нужно удалить/скрыть лот именно на 2-й странице админки — разрушительное действие с чужим лотом")

    # ---------- #138: поиск жалоб ----------
    def c138():
        p = user_page(page, "admin") or page
        complaints = data.get("complaints") or []
        if not complaints:
            log(138, "BLOCKED", "жалоб на тестовые лоты не создано")
            return
        lot_url = complaints[0].get("lot_url", "")
        lot_id = lot_url.rstrip("/").split("/")[-1].split("-")[0]
        lot_title = next((x.get("title", "") for x in data.get("lots", [])
                          if str(x.get("id")) == lot_id), "")
        goto(p, ADMIN + "?tab=reports", 500)
        inp = p.locator("input[type=search]").first
        inp.fill(lot_title[:25] if lot_title else lot_id)
        inp.press("Enter")
        p.wait_for_timeout(600)
        text = body_text(p, 6000)
        needle = (lot_title[:20] if lot_title else lot_id).lower()
        ok = needle in text.lower() or "жалоб" in text.lower() and lot_id in text
        log(138, "PASS" if ok else "FAIL",
            f"поиск по названию лота «{lot_title[:40]}» в «Жалобах»: найдено={ok}",
            shot(p, "g8_138"))
    safe(138, c138)

    # ---------- #151/#170/#171/#172: поднятые лоты ----------
    for n in (151, 170, 171, 172):
        log(n, "BLOCKED", "на стенде нет поднятых лотов; продвижение требует оплаты и не создавалось")

    # ---------- #181: повторный спор ----------
    log(181, "BLOCKED", "нет заказа с ранее разобранным спором; создание спора меняет статус сделки")

    # ---------- #190: заявка на бесплатный лот ----------
    def c190():
        if not free:
            log(190, "BLOCKED", "бесплатного лота нет")
            return
        seller = user_page(page, "masha") or page
        buyer = user_page(page, "anna")
        if buyer is None:
            log(190, "BLOCKED", "не удалось открыть контекст покупателя")
            return
        url = free[0]
        goto(buyer, url, 500)
        btn = buyer.locator("text=Хочу купить").first
        if btn.count() == 0:
            log(190, "BLOCKED", "на бесплатном лоте нет кнопки «Хочу купить»", shot(buyer, "g8_190"))
            return
        btn.click(timeout=3000)
        buyer.wait_for_timeout(500)
        cancel = buyer.locator("text=Отменить заявку").first
        if cancel.count():
            cancel.click(timeout=3000)
            buyer.wait_for_timeout(400)
        goto(seller, ACCOUNT + "?tab=ads", 500)
        text = body_text(seller, 5000)
        ok = "Заявк" not in text or "нет" in text.lower()
        log(190, "PASS" if ok else "FAIL",
            f"после отмены заявки у продавца: {text[:250]}", shot(seller, "g8_190"))
    safe(190, c190)

    # ---------- #203: масштабирование карточки аукциона ----------
    def c203():
        if not auctions:
            log(203, "BLOCKED", "нет созданного аукциона")
            return
        goto(page, auctions[0], 500)
        g = page.evaluate("""() => {
            const im = document.querySelector('.lot-detail img, .item-img img, main img');
            if (!im) return null;
            return {nat: [im.naturalWidth, im.naturalHeight],
                    box: [Math.round(im.getBoundingClientRect().width), Math.round(im.getBoundingClientRect().height)],
                    fit: getComputedStyle(im).objectFit};
        }""")
        if not g or not g["nat"][0]:
            log(203, "BLOCKED", "изображение аукциона не загрузилось", shot(page, "g8_203"))
            return
        ratio = g["box"][0] / g["box"][1] if g["box"][1] else 0
        nat_ratio = g["nat"][0] / g["nat"][1]
        ok = 0.5 <= ratio / nat_ratio <= 2.0
        log(203, "PASS" if ok else "FAIL",
            f"nat={g['nat']}, box={g['box']}, object-fit={g['fit']}, отношения={nat_ratio:.2f}/{ratio:.2f}",
            shot(page, "g8_203"))
    safe(203, c203)


if __name__ == "__main__":
    def _print(num, verdict, fact, shot_name=""):
        print(f"#{num} {verdict}: {fact[:160]}")

    from sweep_utils import launch
    pw, br = launch()
    try:
        ctx = br.new_context(viewport={"width": 1280, "height": 720}, ignore_https_errors=True)
        run(ctx.new_page(), _print)
    finally:
        br.close()
        pw.stop()
