#!/usr/bin/env python3
"""Фаза 2: автоматическая проверка версточных дефектов из 86 непроверенных.

Интерфейс: run(page, log), где log(num, verdict, fact, shot="").
Вердикты: PASS / FAIL / BLOCKED.

Ничего не сохраняется на сервере: длинные строки подставляются только в локальный
DOM через page.evaluate() и восстанавливаются сразу после Measurements/скриншота.
Поиск и переходы — только GET, разрушительных действий нет.
"""
import json
import sys
from pathlib import Path
from urllib.parse import quote

from sweep_utils import CFG, OUT, goto, login, shot

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

ORIGIN = CFG["base_url"].split("/index.php")[0]
CATALOG = CFG["catalog_url"]
ACCOUNT = CFG["account_url"]
ADMIN = ORIGIN + "/admin.php"
HOME = CFG["base_url"]
LOGIN = CFG["login_url"]
SEED = OUT / "seed_data.json"

VIEWPORTS = ((375, 812), (768, 1024), (1024, 768), (1920, 1080))
LONG = "А" * 110          # 110 символов без пробелов
LONG_MID = "А" * 95
LONG_HUGE = "А" * 120

# Все 86 номеров из results/unverified_steps.txt (фиксируем, чтобы покрытие не
# зависело от того, какие файлы создаст параллельная фаза 1).
UNVERIFIED = [
    11, 12, 23, 25, 32, 33, 34, 35, 36, 37, 40, 42, 46, 47, 48, 49, 50, 53,
    54, 59, 60, 61, 62, 64, 66, 67, 68, 69, 70, 72, 73, 75, 76, 77, 78, 79,
    82, 83, 86, 87, 88, 89, 90, 91, 92, 93, 97, 100, 104, 111, 113, 114, 115,
    118, 122, 124, 127, 128, 131, 132, 139, 148, 157, 158, 162, 164, 169, 174,
    175, 183, 184, 185, 186, 187, 191, 192, 194, 195, 196, 197, 200, 201, 202,
    218, 225, 227,
]

LAST_RESULTS = {}


# ---------------------------------------------------------------------------
#Селекторы, общие для разных страниц
# ---------------------------------------------------------------------------
SELLER = [
    "[class*=seller-name]", "[class*=seller-name] a", ".seller-name",
    ".about-seller [class*=name]", "[class*=about-seller] h3",
    "[class*=seller] h4", "[class*=user-name]",
]
CITY = [
    "[class*=seller-city]", ".seller-city", "[class*=city]:not(input)",
    ".chat-user-sub", ".about-seller [class*=city]",
]
TITLE = [
    "h1", "h2", "h3", "h4", "[class*=item-title]", "[class*=lot-title]",
    "[class*=card-title]", "[class*=title]:not(header *)",
]
REVIEW_TEXT = [
    ".review-text", ".review-body", ".longtext", "[class*=review-text]",
    "article.manage-row p", ".review-box p",
]
REVIEW_CARD = ["article.manage-row", ".review-card", "[class*=review-item]"]
BUY_SELL = ["Написать", "Хочу купить", "Купить", "Открыть", "Смотреть"]
ADMIN_ACTIONS = ["Одобрить", "Отклонить", "Открыть", "Смотреть"]
CHAT = [
    ".chat-user-name", ".chat-user-sub", ".chat-topic-text",
    "[class*=chat-user-name]", "[class*=chat-user-sub]",
]
CARD = ["article.card", ".card", ".lot-card", ".item-card", "[data-lot-id]"]


def C(page, who=None, selectors=(), actions=(), mode="inject", require=(),
      note="", **kw):
    """Описание одной проверки в таблице CASES."""
    d = {
        "page": page,
        "who": who,
        "selectors": list(selectors),
        "actions": list(actions),
        "mode": mode,
        "require": list(require),
        "note": note,
    }
    d.update(kw)
    return d


# ---------------------------------------------------------------------------
#CASES: только номера с явными признаками верстки в summary/steps
# ---------------------------------------------------------------------------
CASES = {
    11: [
        C("item", selectors=TITLE + ["[class*=description]", ".longtext"],
          note="длинное название/описание без пробелов на странице лота"),
        C("catalog", selectors=TITLE + CARD, actions=BUY_SELL,
          note="длинное название в карточке каталога"),
    ],
    12: [C("account_ads", who="masha", selectors=TITLE + CARD, actions=["Изменить"],
           note="длинное название в «Моих объявлениях»")],
    32: [C("item", who="masha", selectors=SELLER, note="своё объявление: имя продавца")],
    33: [C("item", who="anna", selectors=SELLER, actions=["Написать"],
           note="чужое объявление: имя vs кнопка «Написать продавцу»")],
    34: [C("item", selectors=SELLER + CITY, actions=BUY_SELL, maxTargets=2,
           note="гость: имя/город vs «Хочу купить»/«Написать»")],
    35: [C("message", who="anna", mode="none",
          selectors=[".chat-form", ".msg-form", "#chatThread"],
          actions=["Развернуть"], actionClip=True,
          require=[".chat-head,.msg-row", "#chatThread,.chat-form"],
          note="иконка «Развернуть» у границы формы диалога")],
    36: [
        C("admin_items", who="admin", selectors=TITLE, actions=ADMIN_ACTIONS,
          note="длинное название в «Объявлениях» админки"),
        C("admin_auctions", who="admin", selectors=TITLE, actions=ADMIN_ACTIONS,
          note="длинное название в «Аукционах» админки"),
    ],
    37: [C("profile", selectors=SELLER, actions=["Написать", "Перейти в кабинет"],
           note="профиль продавца: длинное имя и кнопки")],
    40: [
        C("home", selectors=CITY + CARD, actions=["Смотреть"],
          note="город в карточке на главной"),
        C("catalog", selectors=CITY + CARD, actions=["Смотреть"],
          note="город в карточке каталога"),
    ],
    42: [
        C("item", selectors=SELLER + CITY, actions=BUY_SELL, maxTargets=2,
          note="гость: город vs кнопки действия"),
        C("item", who="anna", selectors=SELLER + CITY, actions=["Написать"],
          maxTargets=2, note="авторизованный покупатель"),
        C("item", who="masha", selectors=SELLER + CITY, actions=["Изменить"],
          maxTargets=2, note="сам продавец"),
    ],
    46: [C("search_long", mode="none", selectors=[".active-filters", ".filter-chip",
                                                  ".search-suggest"],
           note="результат поиска по 120 символам без пробелов (прямой GET)")],
    47: [C("order", who="anna", selectors=SELLER,
          require=["[class*=order],[class*=seller]"],
          note="оплаченный заказ: имя продавца")],
    48: [C("account_reviews", who="anna", selectors=REVIEW_CARD + SELLER,
           require=[",".join(REVIEW_CARD)],
           note="вкладка «Отзывы»: имя продавца")],
    49: [C("account_purchases", who="buyer", selectors=SELLER + CARD,
           note="«Мои покупки»: имя продавца в блоке сделки")],
    50: [C("admin_items", who="admin", selectors=SELLER + CARD,
           note="админка «Объявления»: имя продавца в карточке")],
    53: [C("profile_reviews", selectors=[
             'article.review-row .review-who strong[title^="Александр"]'],
           require=["article.review-row"],
           note="профиль продавца, вкладка «Отзывы»: имя написавшего")],
    59: [C("order", who="anna", selectors=TITLE,
          require=["[class*=order],[class*=seller]"],
          note="оплаченный заказ: название лота")],
    61: [C("login", selectors=[".error", ".error-message", "[role=alert]", ".notice"],
           require=[".error,.error-message,[role=alert],.notice"],
           note="текст блокировки при входе (без реальной блокировки аккаунта)")],
    64: [C("account_ads", who="masha", selectors=CITY + CARD,
           note="«Мои объявления»: длинный город")],
    67: [C("item", selectors=CITY + ["[class*=attr]", "[class*=spec]"],
           note="блок атрибутов товара: длинный город")],
    68: [C("account_reviews", who="anna", selectors=TITLE + REVIEW_CARD,
           require=[",".join(REVIEW_CARD)],
           note="«Ожидают отзыва»: длинное название в карточке")],
    69: [C("profile_reviews", selectors=['article.review-row .review-topic a[href="item.php?id=53"]'],
           require=["article.review-row"],
           note="профиль продавца: длинное название в отзыве")],
    70: [C("account_history", who="masha", selectors=TITLE + CARD,
          actions=["Открыть", "Смотреть"], note="«История»: название vs «Открыть»")],
    72: [C("account_bids", who="masha", selectors=TITLE + CARD,
          note="«Мои ставки»: карточка ставки")],
    73: [C("compare", mode="compare",
          selectors=['a.compare-title[href="item.php?id=53"]'],
          require=[".compare-table"], actions=["Удалить", "Открыть"],
          note="таблица сравнения: длинное название/имя/город")],
    75: [C("account_reviews", who="anna", selectors=TITLE + REVIEW_CARD,
          require=[",".join(REVIEW_CARD)],
          note="«Мои отзывы»: название в карточке")],
    76: [C("account_reviews", who="anna", selectors=REVIEW_TEXT + REVIEW_CARD,
          require=[",".join(REVIEW_CARD)],
          note="«Мои отзывы»: длинный текст не переносится")],
    77: [C("profile_reviews", selectors=['article.review-row .review-topic a[href="item.php?id=53"]'],
          require=["article.review-row"],
          note="«Обо мне»: длинное название в отзыве")],
    78: [C("profile_reviews", selectors=["article.review-row p.review-text.is-clamped"],
          require=["article.review-row"],
          note="«Обо мне»: длинный текст отзыва")],
    83: [C("site_reviews", who="anna", selectors=["article.review-row p.review-text.longtext"],
          require=["article.review-row"],
          note="«О площадке»: длинный текст отзыва")],
    86: [C("account_reviews", who="anna", selectors=TITLE + ["form [class*=review]"],
          require=["form [class*=review]," + ",".join(REVIEW_CARD)],
          note="форма «Изменить отзыв»: длинное название лота")],
    88: [C("dispute", who="admin", dispute=3,
          selectors=['p.dispute-meta a[href*="item.php"]'],
          require=["section.dispute", "article.dispute-card"],
          note="разбор спора: длинное название лота (review=3)")],
    89: [C("dispute", who="admin", dispute=4,
          selectors=["p.dispute-quote"],
          require=["section.dispute", "article.dispute-card"],
          note="разбор спора: длинный текст отзыва (review=4)")],
    90: [C("dispute", who="admin", dispute=2,
          selectors=["div.dispute-msg p"],
          require=["section.dispute", "article.dispute-card"],
          note="разбор спора: длинный текст сообщения (review=2)")],
    92: [C("account_ads", who="masha", mode="dropdown",
          selectors=["details [class*=dropdown]", ".dropdown-menu", "details ul",
                     "details [class*=applicant]"],
          obstacles=CARD, openMatch="Без покупателя",
          note="список претендентов у лота «Отдам даром»")],
    104: [C("message", who="anna", selectors=CHAT, actionClip=True,
           actions=["Архив"], require=[".chat-head,.msg-row"],
           note="шапка чата: имя/город обрезаются")],
    114: [C("account_ads", who="masha", mode="dropdown",
           selectors=["details [class*=dropdown]", ".dropdown-menu", "details ul",
                      "details [class*=applicant]"],
           obstacles=CARD, openMatch="Без покупателя",
           note="выпадающий список с длинным именем покупателя")],
    115: [C("message", who="anna", selectors=CHAT + ["[class*=chat-head]"],
           actions=[], require=[".chat-head,.msg-row"],
           note="заголовок контейнера сообщений: имя и город")],
    128: [C("account_ads", who="masha", selectors=["[class*=hide-reason]",
                                                   "[class*=reason]", ".longtext"],
           note="причина скрытия лота без пробелов")],
    131: [C("admin_payments", who="admin", mode="none",
           tabLink="Платежи", selectors=[".admin-pager", ".admin-pager-btn",
                                         ".admin-pager-info"],
           actions=["Вперёд", "Назад"], actionClip=True,
           note="кнопки «Вперёд»/«Назад» за пределами области")],
    157: [C("home", mode="burger", selectors=["#navBurger", ".burger-menu"],
           note="бургер-меню сдвигает контент вниз (планшет/мобильный)")],
    158: [C("account_favorites", who="anna", mode="none",
           selectors=["[role=dialog]", ".modal", ".confirm", ".popup"],
           note="диалог очистки избранного: клик по удалению не выполняется "
                "(риск изменения данных) — только поиск уже открытого диалога")],
    186: [C("home", who="qa_avatar", mode="avatar", burger=True,
           selectors=[".user-avatar.has-photo", ".avatar.user-avatar"],
           avatarSelector=".user-avatar.has-photo", nameSelector=".user-name",
           note="аватар в бургер-меню при длинном имени (имя 90 симв.)")],
    196: [C("message", who="anna", selectors=CHAT + ["[class*=chat-row]"],
           actions=["Архив"], require=[".chat-head,.msg-row"],
           note="шапка диалога vs кнопка «Архив»")],
    197: [C("auction", who="anna", selectors=["[class*=bet]", SELLER[0], CITY[0]],
           require=["[class*=bet], main"],
           note="блок «Ваша ставка»: горизонтальный скролл на планшете")],
    202: [C("auction", selectors=[SELLER[0], "[class*=winner]", "[class*=finished]"],
           note="«Аукцион завершен»: длинное имя победителя")],
}

# Остальные 40 номеров: в summary/steps нет перечисленных признаков верстки.
BLOCK_REASONS = {
    23: "Ввод апострофов в «Имя» — проверка валидации, а не геометрии.",
    25: "Дата размещения — логика модерации/публикации, не верстка.",
    54: "Блокировка входа в другом браузере — сценарий авторизации/браузеров.",
    60: "Заглушка вместо фото в заказах — контент/данные, нет признака перекрытия или выхода за границы.",
    62: "Лишние символы в кабинете — текст/данные, нет геометрического признака.",
    66: "Ставка при цене 1 000 000 ₽ — логика аукциона.",
    79: "Содержимое вкладки «О площадке» — логика выборки отзывов.",
    82: "Реакции/ответ/жалоба на свой отзыв — логика прав пользователя.",
    87: "Стиль подсказки «Пустое поле удалит ответ» — косметика текста, нет признака выхода за границы.",
    91: "Изменение лота после «Продано» — логика статусов.",
    93: "Тултип «Развернуть список» — в steps нет ключевого признака «перекры/обреза/выходит за пределы»; тултип может быть псевдоэлементом.",
    97: "Страница черновика без CSS — загрузка стилей, не перечисленные версточные признаки.",
    100: "Форма создания не закрывается / дублируется кнопка — логика формы.",
    111: "Синхронизация localStorage между вкладками — логика браузера.",
    113: "Переход после выбора покупателя — логика навигации.",
    118: "Поле без стилей в блоке «Оплата» — стилизация, не геометрия.",
    122: "Пропущенный пробел между «до» и датой — текстовый дефект.",
    124: "Отсутствие уведомления по сохранённому поиску — логика уведомлений.",
    127: "«Длиннее 20 секунд» относится к длительности видео, а не к длине строки; версточного признака нет.",
    132: "Имя/город модератора в сообщениях — данные отправителя, не верстка.",
    139: "Состояние интерфейса после авторизации через «Разместить» — логика.",
    148: "Переход на главную из пагинации — логика навигации.",
    162: "Подтверждение под иконкой корзины — в steps нет ключевого признака «перекры/выходит за пределы».",
    164: "Заголовок накладывается на иллюстрацию — в steps нет перечисленных признаков верстки.",
    169: "Латинские символы в городе при регистрации — валидация.",
    174: "Повтор сообщения о лимите регистрации — логика формы/флеш-сообщений.",
    175: "Список сохранённых поисков не отображается — логика данных.",
    183: "HTTP 500 при публикации — серверная ошибка.",
    184: "Клик по аватару на «Поисках» — логика меню.",
    185: "4-е фото в отзыве — валидация вложений.",
    187: "Сохранённые поиски в кабинете — логика данных.",
    191: "Пересечение текста и рисунка баннера — в steps нет ключевого признака «перекры/выходит за пределы».",
    192: "Текст ошибки при 9 фото — валидация.",
    194: "Кнопка «Найти вещь» съезжает вверх — в steps нет перечисленных признаков верстки.",
    195: "Повтор ошибки «Сообщение не может быть пустым» — логика флеш-сообщений.",
    200: "Несовпадение скруглений рамки и карточки — косметика, нет признака выхода за границы/перекрытия.",
    201: "Уведомления под ролью модератора — логика прав/выборки.",
    218: "Выделение введённой строки при лимите — логика ввода.",
    225: "Отсутствие кнопки «Удалить» в «Моих аукционах» — логика прав.",
    227: "Спецсимволы в названии дают 404 — серверная логика маршрутизации.",
}
# #158 и #196 отнесены к версточным (см. CASES), поэтому страховочные KEY
# удалены; #128 — версточный, в BLOCK_REASONS его нет.


# ---------------------------------------------------------------------------
#Измерение геометрии: один вызов page.evaluate на вьюпорт
# ---------------------------------------------------------------------------
MEASURE_JS = r"""(cfg) => {
  const out = {
    error: '', vw: innerWidth, vh: innerHeight, candidates: [], actions: [],
    obstacles: [], actionClip: [], baseScrollWidth: 0, docScrollWidth: 0,
    scrollDelta: 0, injected: 0, modal: null, contentShift: null,
    avatarBefore: null, avatarAfter: null
  };
  const rect = e => {
    const r = e.getBoundingClientRect();
    return {x: Math.round(r.left), y: Math.round(r.top),
            right: Math.round(r.right), bottom: Math.round(r.bottom),
            w: Math.round(r.width), h: Math.round(r.height)};
  };
  const visible = e => {
    const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
    return r.width > 1 && r.height > 1 && cs.visibility !== 'hidden' &&
           cs.display !== 'none' && (e.offsetParent !== null || cs.position === 'fixed');
  };
  const area = (a, b) => {
    const w = Math.min(a.right, b.right) - Math.max(a.x, b.x);
    const h = Math.min(a.bottom, b.bottom) - Math.max(a.y, b.y);
    return (w > 2 && h > 2) ? Math.round(w * h) : 0;
  };
  const containerOf = (el, re) => {
    let c = el.parentElement, i = 0;
    while (c && c !== document.body && c !== document.documentElement && i < 6 &&
           !(re.test((c.className || '').toString()) && c.clientWidth > 0)) {
      c = c.parentElement; i++;
    }
    if (!c || c === document.body || c === document.documentElement) {
      c = el.parentElement || document.body;
    }
    return c;
  };
  window.__g10_nodes = [];
  out.baseScrollWidth = document.documentElement.scrollWidth;

  // Бургер: смещение основного контента.
  if (cfg.mode === 'burger') {
    const main = document.querySelector('main, #main, .container');
    const btn = document.querySelector('#navBurger, [data-testid="burger-menu"], .burger-menu, .nav-burger');
    if (!main || !btn) { out.error = 'бургер или main не найдены'; return out; }
    const before = rect(main).y;
    try { btn.click(); } catch (e) {}
    out.contentShift = rect(main).y - before;
    out.candidates = [{tag: btn.tagName.toLowerCase(), cls: (btn.className||'').toString().slice(0,60),
                       text: (btn.innerText||'').trim().slice(0,40), rect: rect(btn),
                       sw: btn.scrollWidth, cw: btn.clientWidth, selfOverflow: false,
                       outsideRight: false, outsideLeft: false, containerClip: false,
                       overlaps: [], obstacleOverlaps: [], container: {rect: rect(main)}}];
    return out;
  }

  // Аватар в бургер-меню при длинном имени.
  if (cfg.mode === 'avatar') {
    const name = document.querySelector(cfg.nameSelector || '[class*=user-name]');
    const av = document.querySelector(cfg.avatarSelector || '[class*=avatar], .avatar');
    if (!name || !av || !name.getBoundingClientRect().width) {
      out.error = 'имя пользователя или аватар не найдены/не видны'; return out;
    }
    const before = rect(av);
    window.__g10_nodes.push({el: name, html: name.innerHTML});
    name.textContent = cfg.long || 'А'.repeat(110);
    out.injected = 1;
    const after = rect(av);
    out.avatarBefore = before; out.avatarAfter = after;
    out.candidates = [{tag: name.tagName.toLowerCase(), cls: (name.className||'').toString().slice(0,60),
                       text: (name.innerText||'').trim().slice(0,40), rect: rect(name),
                       sw: name.scrollWidth, cw: name.clientWidth,
                       wrap: getComputedStyle(name).overflowWrap,
                       wordBreak: getComputedStyle(name).wordBreak,
                       selfOverflow: name.scrollWidth > name.clientWidth + 2,
                       outsideRight: rect(name).right > innerWidth + 2,
                       outsideLeft: rect(name).x < -2,
                       containerClip: false, overlaps: [], obstacleOverlaps: [],
                       container: {rect: rect(containerOf(name, /nav|burger|menu|user/i))}}];
    out.docScrollWidth = document.documentElement.scrollWidth;
    out.scrollDelta = out.docScrollWidth - out.baseScrollWidth;
    return out;
  }

  // Диалог подтверждения (только уже существующий в DOM).
  if (cfg.mode === 'modal') {
    const modals = [...document.querySelectorAll('[role=dialog], .modal, .confirm, .popup, .dialog')].filter(visible);
    if (!modals.length) { out.error = 'открытый диалог подтверждения не найден'; return out; }
    const m = modals[0];
    out.modal = {rect: rect(m), sw: m.scrollWidth, cw: m.clientWidth,
                 text: (m.innerText||'').trim().slice(0,80)};
    out.docScrollWidth = document.documentElement.scrollWidth;
    out.scrollDelta = out.docScrollWidth - out.baseScrollWidth;
    return out;
  }

  // Выпадающий список заявок: открываем DOM-свойство, без отправки форм.
  if (cfg.mode === 'dropdown') {
    document.querySelectorAll('details').forEach(d => {
      if (!cfg.openMatch || (d.innerText || '').indexOf(cfg.openMatch) >= 0) d.open = true;
    });
  }

  // Кандидаты: сначала явные селекторы, затем эвристика по тексту.
  let nodes = [];
  for (const sel of (cfg.selectors || [])) {
    try { document.querySelectorAll(sel).forEach(e => { if (visible(e)) nodes.push(e); }); } catch (e) {}
  }
  let unique = [...new Set(nodes)];
  // Берём самые глубокие из найденных узлов: подстановка в контейнер
  // уничтожила бы вложенные кнопки, с которыми проверяется пересечение.
  const leaf = arr => arr.filter(e => !arr.some(o => o !== e && e.contains(o)));
  unique = leaf(unique);
  if (!unique.length && cfg.fallback !== false) {
    const chrome = document.querySelector('header, nav, footer');
    const pool = [...document.querySelectorAll('h1,h2,h3,h4,p,span,div,td,th,a,label')].filter(e => {
      const t = (e.innerText || '').trim();
      return visible(e) && e.children.length <= 3 && t.length >= 3 && t.length <= 140 &&
             /[А-Яа-яЁёA-Za-z]{3}/.test(t) && !(chrome && chrome.contains(e)) &&
             !/^(Кроха|Каталог|Разместить|Мой кабинет|Найти|Войти|Зарегистрируйтесь)$/i.test(t);
    });
    const score = e => {
      const cls = ((e.className || '') + ' ' + (e.parentElement ? e.parentElement.className : '')).toString();
      return /name|seller|city|title|topic|review|text|desc|chip|longtext/i.test(cls) ? 1 : 0;
    };
    pool.sort((a, b) => score(b) - score(a));
    unique = leaf(pool);
  }
  unique = unique.slice(0, cfg.maxTargets || 2);

  // Локальная подстановка длинной строки (сервер не видит этих изменений).
  if (cfg.inject !== false) {
    unique.forEach(el => {
      const tag = el.tagName.toLowerCase();
      if (tag === 'input' || tag === 'textarea') {
        window.__g10_nodes.push({el: el, value: el.value});
        el.value = cfg.long || 'А'.repeat(110);
        el.dispatchEvent(new Event('input', {bubbles: true}));
      } else {
        window.__g10_nodes.push({el: el, html: el.innerHTML});
        el.textContent = cfg.long || 'А'.repeat(110);
      }
    });
    out.injected = window.__g10_nodes.length;
  }

  const pats = cfg.actions || [];
  const actionEls = [...document.querySelectorAll('button,a,summary,[role=button]')]
    .filter(visible)
    .filter(e => {
      const t = ((e.innerText || '') + ' ' + (e.getAttribute('aria-label') || '')).toLowerCase();
      return pats.some(p => t.indexOf(p.toLowerCase()) >= 0);
    }).slice(0, 10);
  out.actions = actionEls.map((e, idx) => ({text: (e.innerText || '').trim().slice(0, 40),
                                            idx: idx, rect: rect(e)}));

  const obstEls = [];
  for (const sel of (cfg.obstacles || [])) {
    try { document.querySelectorAll(sel).forEach(e => { if (visible(e)) obstEls.push(e); }); } catch (e) {}
  }
  out.obstacles = [...new Set(obstEls)].slice(0, 12).map(e =>
    ({text: (e.innerText || '').trim().slice(0, 40), rect: rect(e)}));

  const re = /card|block|seller|box|panel|wrap|review|chat|table|row|chip|msg|bet/i;
  out.candidates = unique.map(el => {
    const cont = containerOf(el, re), cs = getComputedStyle(el), ccs = getComputedStyle(cont);
    const cc = {tag: cont.tagName.toLowerCase(), cls: (cont.className || '').toString().slice(0, 60),
                rect: rect(cont), sw: cont.scrollWidth, cw: cont.clientWidth,
                clip: /hidden|clip|auto|scroll/.test(ccs.overflowX)};
    return {
      tag: el.tagName.toLowerCase(), cls: (el.className || '').toString().slice(0, 60),
      text: (el.innerText || '').trim().slice(0, 60), rect: rect(el),
      sw: el.scrollWidth, cw: el.clientWidth,
      wrap: cs.overflowWrap, wordBreak: cs.wordBreak,
      container: cc,
      selfOverflow: el.scrollWidth > el.clientWidth + 2,
      outsideRight: rect(el).right > innerWidth + 2,
      outsideLeft: rect(el).x < -2,
      containerClip: rect(el).right > cc.rect.right + 2 && (cc.clip || cc.sw > cc.cw + 2),
      overlaps: [], obstacleOverlaps: []
    };
  });
  out.candidates.forEach((c, i) => {
    const el = unique[i];
    out.actions.forEach(a => {
      const ae = actionEls[a.idx];
      if (ae === el || ae.contains(el) || el.contains(ae)) return;
      const v = area(c.rect, a.rect); if (v) c.overlaps.push({text: a.text, area: v});
    });
    out.obstacles.forEach(o => {
      if (o.rect.x === c.rect.x && o.rect.right === c.rect.right) return;
      const v = area(c.rect, o.rect); if (v) c.obstacleOverlaps.push({text: o.text, area: v});
    });
  });

  if (cfg.actionClip) {
    out.actionClip = out.actions.map(a => {
      const el = actionEls.find(e => (e.innerText || '').trim().slice(0, 40) === a.text);
      const cont = el ? containerOf(el, /form|chat|pager|pagination|bar|block|wrap|box/i) : null;
      const cr = cont ? rect(cont) : null;
      return {text: a.text, rect: a.rect,
              container: cr ? {rect: cr, cls: (cont.className || '').toString().slice(0, 60)} : null,
              outside: !!(cr && (a.rect.right > cr.right + 2 || a.rect.x < cr.x - 2)) ||
                       a.rect.right > innerWidth + 2 || a.rect.x < -2};
    });
  }

  out.docScrollWidth = document.documentElement.scrollWidth;
  out.scrollDelta = out.docScrollWidth - out.baseScrollWidth;
  return out;
}"""

RESTORE_JS = r"""() => {
  const arr = window.__g10_nodes || [];
  arr.forEach(x => {
    try {
      if (x.value !== undefined) x.el.value = x.value;
      else x.el.innerHTML = x.html;
    } catch (e) {}
  });
  window.__g10_nodes = [];
  return arr.length;
}"""


# ---------------------------------------------------------------------------
#Вспомогательные функции
# ---------------------------------------------------------------------------
def load_seed():
    try:
        return json.loads(SEED.read_text(encoding="utf-8"))
    except Exception:
        return {}


def _first_url(data, key, fallback):
    for x in data.get(key, []) or []:
        if isinstance(x, dict) and x.get("url"):
            return x["url"]
    return fallback


def _abs(href):
    if not href:
        return ""
    if href.startswith("http"):
        return href
    return ORIGIN + "/" + href.lstrip("/")


def _session(root, who, vp, cache, owned):
    key = (who or "anon", vp["width"], vp["height"])
    if key in cache:
        return cache[key]
    browser = getattr(getattr(root, "context", None), "browser", None)
    if browser is None:
        try:
            root.set_viewport_size(vp)
        except Exception:
            pass
        if who and not login(root, who):
            return None
        cache[key] = root
        return root
    ctx = browser.new_context(viewport=vp, ignore_https_errors=True)
    owned.append(ctx)
    p = ctx.new_page()
    p.set_default_timeout(10000)
    if who and not login(p, who):
        return None
    cache[key] = p
    return p


def _resolve_page(kind, p, data, ch=None):
    """Только GET-запросы; возвращает URL или None, если данных нет."""
    item = _first_url(data, "lots", ORIGIN + "/item/16")
    auction = _first_url(data, "auctions", ORIGIN + "/auction/2")
    simple = {
        "home": HOME,
        "catalog": CATALOG,
        "login": LOGIN,
        "item": item,
        "item19": _first_url(data, "lots", ORIGIN + "/item/19"),
        "free": _first_url(data, "free_lots", ORIGIN + "/item/17"),
        "auction": auction,
        "account_ads": ACCOUNT + "?tab=ads",
        "account_items": ACCOUNT + "?tab=items",
        "account_purchases": ACCOUNT + "?tab=purchases",
        "account_history": ACCOUNT + "?tab=history",
        "account_bids": ACCOUNT + "?tab=bids",
        "account_reviews": ACCOUNT + "?tab=reviews",
        "site_reviews": ACCOUNT + "?tab=reviews&sub=site",
        "account_favorites": ACCOUNT + "?tab=favorites",
        "account_messages": ACCOUNT + "?tab=messages",
        "admin_items": ADMIN + "?tab=items",
        "admin_auctions": ADMIN + "?tab=auctions",
        "admin_payments": ADMIN + "?tab=payments",
        # #46: #header-q ограничивает ввод 100 символами, поэтому длинный
        # запрос передаётся сразу в URL ( сервер сохраняет 120 символов ).
        "search_long": HOME + "?type=all&q=" + quote("А" * 120),
    }
    if kind in simple:
        return simple[kind]
    if kind == "message":
        dialogs = data.get("messages") or []
        for d in dialogs:
            if isinstance(d, dict) and d.get("dialog_url"):
                return d["dialog_url"]
        return ACCOUNT + "?tab=messages"
    if kind == "profile" or kind == "profile_reviews":
        goto(p, item, 300)
        href = p.evaluate("""() => {
            const a = [...document.querySelectorAll('a[href]')].find(e =>
                /profile|seller|user/i.test(e.getAttribute('href') || '') ||
                /профиль|продавц/i.test(e.innerText || ''));
            return a ? a.getAttribute('href') : '';
        }""")
        if not href:
            return None
        url = _abs(href)
        return url + ("&tab=reviews" if kind == "profile_reviews" and "?" in url else
                      ("?tab=reviews" if kind == "profile_reviews" else ""))
    if kind == "order":
        goto(p, ACCOUNT + "?tab=purchases", 350)
        href = p.evaluate("""() => {
            const a = [...document.querySelectorAll('a[href]')].find(e =>
                /order\\.php/i.test(e.getAttribute('href') || '') ||
                /заказ|подробнее/i.test(e.innerText || ''));
            return a ? a.getAttribute('href') : '';
        }""")
        return _abs(href) if href else None
    if kind == "dispute":
        # Три готовых спора с длинными данными созданы в results/probe_ready.json.
        if ch and ch.get("dispute"):
            return ORIGIN + "/review_dispute.php?review=" + str(ch["dispute"])
        # Запасной путь: реальная вкладка жалоб — «Отзывы о сайте» → «Жалобы».
        goto(p, ADMIN, 350)
        link = p.locator("a:has-text('Жалобы')").first
        if link.count():
            try:
                link.click(timeout=3000)
                p.wait_for_timeout(500)
            except Exception:
                pass
        if "tab=reports" not in p.url:
            goto(p, ADMIN + "?tab=reports", 500)
        href = p.evaluate("""() => {
            const a = document.querySelector('a[href*="review_dispute.php"]');
            return a ? a.getAttribute('href') : '';
        }""")
        return _abs(href) if href else None
    if kind == "compare":
        # Состояние сравнения хранится в браузерном контексте: добавляем
        # товары на странице каталога перед открытием compare.php.
        goto(p, CATALOG, 350)
        p.evaluate("""() => [...document.querySelectorAll('[data-compare-toggle]')]
          .slice(0, 4).forEach(b => {
            if (!b.classList.contains('is-active') &&
                b.getAttribute('aria-pressed') !== 'true') b.click();
          })""")
        p.wait_for_timeout(450)
        return ORIGIN + "/compare.php"
    return None


def _cfg_for(ch, num):
    cfg = {
        "selectors": ch.get("selectors", []),
        "actions": ch.get("actions", []),
        "obstacles": ch.get("obstacles", []),
        "mode": ch.get("mode", "inject"),
        "inject": ch.get("mode", "inject") not in ("none", "input", "modal",
                                                   "burger", "avatar"),
        "avatarSelector": ch.get("avatarSelector", ""),
        "maxTargets": ch.get("maxTargets", 2),
        "long": ch.get("long", LONG),
        "actionClip": bool(ch.get("actionClip")),
        "openMatch": ch.get("openMatch", ""),
        "nameSelector": ch.get("nameSelector", ""),
        "fallback": ch.get("fallback", True),
        "num": num,
    }
    return cfg


def _fmt_rect(r):
    if not r:
        return "нет"
    return (f"x={r['x']},y={r['y']},right={r['right']},bottom={r['bottom']},"
            f"w={r['w']},h={r['h']}")


def _judge(m, cfg, vp):
    """Возвращает (вердикт, факт) по измеренной геометрии одного вьюпорта."""
    prefix = f"{vp[0]}×{vp[1]}: "
    if m.get("error"):
        return "BLOCKED", prefix + str(m["error"])
    if cfg.get("actionClip") and not m.get("actionClip"):
        return ("BLOCKED", prefix +
                "кнопки для проверки пересечения с границей не найдены "
                f"({', '.join(cfg.get('actions', []))})")
    issues = []
    details = []

    if m.get("modal"):
        r = m["modal"]["rect"]
        if r["x"] < -2 or r["right"] > m["vw"] + 2 or r["y"] < -2:
            issues.append(f"диалог обрезан ({_fmt_rect(r)}, окно {m['vw']}×{m['vh']})")
        else:
            details.append(f"диалог {_fmt_rect(r)} в пределах окна")

    if m.get("contentShift") is not None:
        d = m["contentShift"]
        if abs(d) > 8:
            issues.append(f"контент сдвинулся по vertical на {d}px")
        else:
            details.append(f"сдвиг контента {d}px")

    if m.get("avatarBefore") and m.get("avatarAfter"):
        b, a = m["avatarBefore"], m["avatarAfter"]
        rb = b["w"] / b["h"] if b["h"] else 0
        ra = a["w"] / a["h"] if a["h"] else 0
        if abs(rb - ra) > 0.15 or abs(b["w"] - a["w"]) > 8 or abs(b["h"] - a["h"]) > 8:
            issues.append(f"аватар исказился: {_fmt_rect(b)} → {_fmt_rect(a)}, "
                          f"отношение {rb:.2f} → {ra:.2f}")
        else:
            details.append(f"аватар {_fmt_rect(a)}, отношение {ra:.2f}")

    # У #186 оцениваем именно пропорции аватара: длинное имя само по себе
    # обрезается многоточием, и его scrollWidth не является признаком дефекта.
    if cfg.get("mode") == "avatar":
        if issues:
            return "FAIL", prefix + "; ".join(issues[:6]) + ". " + " ".join(details[:2])
        return "PASS", prefix + ("; ".join(details) or "аватар без искажений")

    for a in m.get("actionClip", []) or []:
        if a.get("outside"):
            issues.append(f"кнопка «{a['text']}» вне области: {_fmt_rect(a['rect'])} "
                          f"vs контейнер {_fmt_rect((a.get('container') or {}).get('rect'))}")
        else:
            details.append(f"«{a['text']}» внутри области ({_fmt_rect(a['rect'])})")

    cands = m.get("candidates", []) or []
    if cfg.get("mode") == "input":
        # само поле ввода всегда прокручивает длинное значение — это не дефект
        cands = [c for c in cands if c["tag"] not in ("input", "textarea")]
    if not cands and not issues:
        return ("BLOCKED", prefix +
                f"не найдены элементы для измерения (селекторы: "
                f"{', '.join(cfg.get('selectors', []))[:180]})")
    for c in cands:
        label = f"<{c['tag']} class={c['cls']!r} текст={c['text']!r}>"
        if c.get("selfOverflow") and c["tag"] not in ("input", "textarea"):
            issues.append(f"{label} scrollWidth={c['sw']} > clientWidth={c['cw']}")
        if c.get("outsideRight"):
            issues.append(f"{label} выходит за окно справа: right={c['rect']['right']} > {m['vw']}")
        if c.get("outsideLeft"):
            issues.append(f"{label} выходит за окно слева: x={c['rect']['x']}")
        if c.get("containerClip"):
            issues.append(f"{label} выходит за контейнер: right={c['rect']['right']} > "
                          f"{c['container']['rect']['right']} "
                          f"(scroll={c['container']['sw']}/{c['container']['cw']}, "
                          f"clip={c['container']['clip']})")
        for o in c.get("overlaps", []) or []:
            issues.append(f"{label} пересекает «{o['text']}» на {o['area']}px²")
        for o in c.get("obstacleOverlaps", []) or []:
            issues.append(f"{label} перекрывается карточкой «{o['text']}» на {o['area']}px²")
        details.append(f"{label} rect={_fmt_rect(c['rect'])}, "
                       f"scroll={c['sw']}/{c['cw']}, wrap={c.get('wrap')}, "
                       f"контейнер={_fmt_rect(c['container']['rect'])}")

    if m.get("scrollDelta", 0) > 2:
        issues.append(f"появился горизонтальный скролл: scrollWidth "
                      f"{m['baseScrollWidth']} → {m['docScrollWidth']} (+{m['scrollDelta']}px)")

    if issues:
        return "FAIL", prefix + "; ".join(issues[:6]) + ". " + " ".join(details[:2])
    return "PASS", prefix + ("; ".join(details[:3]) or "геометрия в пределах окна") + \
        f"; скролл {m['docScrollWidth']}/{m['vw']}"


def _run_check(num, ch, p, vp, data):
    """Один вьюпорт, одна проверка."""
    vp_str = f"{vp['width']}x{vp['height']}"
    where = ch.get("note") or ch["page"]
    try:
        url = _resolve_page(ch["page"], p, data, ch)
        if not url:
            snap = shot(p, f"g10_{num}_{vp['width']}")
            return ("BLOCKED",
                    f"{vp_str}: нет данных для страницы «{ch['page']}» ({where})", snap)
        goto(p, url, 450)
        # Прямой GET вкладки админки иногда открывает содержимое «Объявлений».
        if ch.get("tabLink"):
            goto(p, ADMIN, 350)
            link = p.locator(f"a:has-text('{ch['tabLink']}')").first
            if link.count():
                link.click(timeout=4000)
                p.wait_for_timeout(550)
            elif "tab=payments" not in p.url:
                goto(p, url, 450)
        if ch.get("burger"):
            p.evaluate("""() => {const b=document.querySelector('#navBurger, .nav-burger');
                              if (b) b.click();}""")
            p.wait_for_timeout(400)
        who = ch.get("who")
        if who and "login.php" in p.url:
            snap = shot(p, f"g10_{num}_{vp['width']}")
            return ("BLOCKED",
                    f"{vp_str}: после входа {who!r} страница перенаправила на логин ({p.url})",
                    snap)
        if ch["page"] in ("item", "auction", "free") and \
                "/item/" not in p.url and "/auction/" not in p.url:
            snap = shot(p, f"g10_{num}_{vp['width']}")
            return ("BLOCKED", f"{vp_str}: лот/аукцион недоступен, открылся {p.url}", snap)
        for sel in ch.get("require", []):
            n = 0
            for s in sel.split(","):
                try:
                    n += p.locator(s.strip()).count()
                except Exception:
                    pass
            if not n:
                snap = shot(p, f"g10_{num}_{vp['width']}")
                return ("BLOCKED",
                        f"{vp_str}: на {ch['page']} нет обязательных элементов {sel!r} ({where})",
                        snap)
        cfg = _cfg_for(ch, num)
        if ch.get("mode") == "input":
            inp = p.locator(ch.get("inputSelector") or "#header-q, input[type=search]").first
            if not inp.count():
                snap = shot(p, f"g10_{num}_{vp['width']}")
                return ("BLOCKED", f"{vp_str}: поисковая строка не найдена", snap)
            inp.fill("А" * int(ch.get("inputLen", 110)))
            p.wait_for_timeout(450)
        m = p.evaluate(MEASURE_JS, cfg)
        snap = shot(p, f"g10_{num}_{vp['width']}")
        try:
            p.evaluate(RESTORE_JS)
        except Exception:
            pass
        verdict, fact = _judge(m, cfg, (vp["width"], vp["height"]))
        return verdict, f"{fact} [{where}]", snap
    except Exception as e:
        try:
            snap = shot(p, f"g10_{num}_{vp['width']}")
        except Exception:
            snap = ""
        return ("BLOCKED", f"{vp_str}: ошибка проверки {ch['page']}: {str(e)[:180]}", snap)


def _aggregate(parts):
    """FAIL > PASS > BLOCKED; PASS допустим, если часть вьюпортов недоступна."""
    verdicts = [x[0] for x in parts]
    if "FAIL" in verdicts:
        return "FAIL"
    if "PASS" in verdicts:
        return "PASS"
    return "BLOCKED"


def _run_case(num, checks, root, sessions, owned, data):
    viewports = {}
    facts = []
    shots = []
    for w, h in VIEWPORTS:
        vp = {"width": w, "height": h}
        parts = []
        for ch in checks:
            who = ch.get("who")
            p = _session(root, who, vp, sessions, owned)
            if p is None:
                parts.append(("BLOCKED", f"{w}x{h}: авторизация {who!r} не удалась", ""))
                continue
            parts.append(_run_check(num, ch, p, vp, data))
        v = _aggregate(parts)
        f = " | ".join(x[1] for x in parts)
        s = ", ".join(dict.fromkeys(x[2] for x in parts if x[2]))
        viewports[f"{w}x{h}"] = {
            "verdict": v,
            "fact": f,
            "shot": s,
            "details": [{"verdict": x[0], "fact": x[1]} for x in parts],
        }
        facts.append(f)
        if s:
            shots.append(s)
    verdict = _aggregate([(x["verdict"], "") for x in viewports.values()])
    fact = " || ".join(facts)
    return {
        "verdict": verdict,
        "fact": fact[:4000],
        "shot": ", ".join(dict.fromkeys(shots)),
        "viewports": viewports,
    }


def run(page, log):
    """Прогнать все 86 непроверенных номеров. log(num, verdict, fact, shot='')."""
    global LAST_RESULTS
    LAST_RESULTS = {}
    data = load_seed()
    sessions = {}
    owned = []
    try:
        for num in UNVERIFIED:
            if num in CASES:
                res = _run_case(num, CASES[num], page, sessions, owned, data)
            else:
                reason = BLOCK_REASONS.get(
                    num, "в summary/steps нет явных признаков верстки из списка; "
                         "вердикт не выставляется во избежание ложного срабатывания")
                res = {"verdict": "BLOCKED", "fact": reason, "shot": "", "viewports": {}}
            LAST_RESULTS[num] = res
            log(num, res["verdict"], res["fact"], res["shot"])
    finally:
        for ctx in owned:
            try:
                ctx.close()
            except Exception:
                pass


if __name__ == "__main__":
    def _print(num, verdict, fact, shot_name=""):
        print(f"#{num} {verdict}: {fact[:180]}")

    from sweep_utils import launch

    pw, br = launch()
    try:
        ctx = br.new_context(viewport={"width": 1280, "height": 720},
                             ignore_https_errors=True)
        run(ctx.new_page(), _print)
        path = OUT / "sweep_g10_results.json"
        path.write_text(json.dumps(LAST_RESULTS, ensure_ascii=False, indent=2),
                        encoding="utf-8")
        print(f"Записано {len(LAST_RESULTS)} вердиктов: {path}")
    finally:
        br.close()
        pw.stop()
