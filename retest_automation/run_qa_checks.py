#!/usr/bin/env python3
"""Full-stack QA проверки стенда «Кроха» помимо ретеста дефектов.

Режимы:
  api       HTTP-контракты страниц: коды, редиректы, PHP-ошибки
  security  заголовки, cookie-флаги, HTTPS, CSRF, отражённый XSS
  a11y      доступность: alt, labels, заголовки, lang, дубли ID, tabindex
  perf      навигационные метрики и вес ресурсов
  audit     целостность реестра, sweep_results.json и матрицы регресса
  requirements матрица прослеживаемости требований (requirements.yaml -> sweep -> coverage)
  all       всё перечисленное
  db        read-only SELECT через pma_query.py (аргумент в кавычках)

Результаты: retest_automation/results/qa/<mode>.{json,md}
Коды возврата: 0 — нет FAIL, 2 — есть FAIL, 1 — ошибка запуска.
"""
from __future__ import annotations

import csv
import json
import re
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from collections import Counter
from pathlib import Path
from xml.etree import ElementTree as ET

from sweep_utils import BASE, CFG, OUT, body_text, goto, launch, login

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from requirements_traceability import main as requirements_main

QA_DIR = OUT / "qa"
QA_DIR.mkdir(parents=True, exist_ok=True)
ORIGIN = CFG["base_url"].split("/index.php")[0]
REGISTRY = BASE.parent / "Дефекты_Кроха_30.11.26.xlsx"
SWEEP = OUT / "sweep_results.json"
ALL_DEFECTS = OUT / "all_defects.json"
COVERAGE = OUT / "regression_coverage.csv"
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Kroha-QA/1.0"
SSL_CTX = ssl.create_default_context()
SSL_CTX.check_hostname = False
SSL_CTX.verify_mode = ssl.CERT_NONE
DATE = "01.12.2026"

VERDICT_MAP = {"PASS": "PASSED", "FAIL": "FAILED", "BLOCKED": "BLOCKED",
               "NOT CHECKED": "NOT CHECKED"}


# ------------------------------------------------------------------ helpers --
def check(cid, area, verdict, fact, severity="Medium"):
    return {"id": cid, "area": area, "verdict": verdict.upper(),
            "fact": str(fact)[:600], "severity": severity}


def http_get(url, headers=None, redirect=True):
    """GET без падений: возвращает (status, final_url, headers, text)."""
    hdrs = {"User-Agent": UA}
    hdrs.update(headers or {})
    opener = urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=SSL_CTX))
    if not redirect:
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, req, fp, code, msg, hdrs, newurl):
                return None

        opener = urllib.request.build_opener(
            NoRedirect(), urllib.request.HTTPSHandler(context=SSL_CTX))
    req = urllib.request.Request(url, headers=hdrs)
    try:
        with opener.open(req, timeout=40) as r:
            raw = r.read()
            charset = r.headers.get_content_charset() or "utf-8"
            return (r.status, r.geturl(), {k.lower(): v for k, v in r.headers.items()},
                    raw.decode(charset, "replace"))
    except urllib.error.HTTPError as e:
        raw = e.read()
        charset = e.headers.get_content_charset() or "utf-8"
        loc = e.headers.get("Location", "")
        return (e.code, loc or e.geturl(),
                {k.lower(): v for k, v in e.headers.items()},
                raw.decode(charset, "replace"))
    except Exception as e:  # noqa: BLE001 - сеть/SSL
        return 0, url, {}, f"{type(e).__name__}: {e}"


def first_item_url():
    code, _, _, html = http_get(CFG["catalog_url"])
    m = re.search(r'href="(?:' + re.escape(ORIGIN) + r')?/?(item\.php\?id=\d+)"', html)
    if m:
        return ORIGIN + "/" + m.group(1).lstrip("/")
    return ORIGIN + "/item.php?id=16"


# ---------------------------------------------------------------------- api --
def mode_api():
    checks = []
    pages = [
        ("api.home", "Главная", CFG["base_url"], {200}),
        ("api.catalog", "Каталог", CFG["catalog_url"], {200}),
        ("api.register", "Регистрация", CFG["register_url"], {200}),
        ("api.login_page", "Страница входа", CFG["login_url"], {200}),
        ("api.account_anon", "Кабинет без сессии", CFG["account_url"], {200, 301, 302, 303, 307, 308}),
        ("api.post_anon", "Форма лота без сессии", CFG["post_url"], {200, 301, 302, 303, 307, 308}),
        ("api.item_ok", "Карточка лота", first_item_url(), {200}),
        ("api.item_404", "Несуществующий лот", ORIGIN + "/item.php?id=999999999", {200, 404}),
        ("api.not_found", "Несуществующий путь", ORIGIN + "/no-such-page-qa.php", {404}),
    ]
    php_error = re.compile(
        r"(Fatal error|Parse error|Uncaught (?:Error|Exception)|"
        r"Warning: |Notice: |Deprecated: )", re.I)

    for cid, title, url, allowed in pages:
        status, final, headers, html = http_get(url)
        if status in allowed:
            v = "PASS"
        else:
            v = "FAIL"
        extra = ""
        if status and not 200 <= status < 400:
            extra = f", final={final}" if final and final != url else ""
        checks.append(check(cid, "api", v,
                            f"{title}: HTTP {status}{extra}; bytes={len(html)}"))
        if html:
            m = php_error.search(html)
            checks.append(check(cid + ".php_errors", "api",
                                "FAIL" if m else "PASS",
                                f"{title}: PHP-ошибок {'найдено: ' + m.group(0) if m else 'нет'}",
                                severity="Critical"))

    status, final, headers, html = http_get(ORIGIN + "/robots.txt")
    checks.append(check("api.robots", "api", "PASS" if status in (200, 404) else "WARN",
                        f"robots.txt: HTTP {status}"))

    # Контентные контракты: форма входа и защита приватных страниц
    _, _, _, login_html = http_get(CFG["login_url"])
    has_login_form = ('login-password' in login_html or 'type="password"' in login_html
                      or "name=\"password\"" in login_html)
    checks.append(check("api.login_form", "api",
                        "PASS" if has_login_form else "FAIL",
                        f"{CFG['login_url']}: форма входа "
                        f"{'присутствует' if has_login_form else 'НЕ найдена (отдаётся другая страница)'}",
                        severity="High"))

    _, _, _, acc_html = http_get(CFG["account_url"])
    leaked = "Мой кабинет" in acc_html and ("Выйти" in acc_html or "logout" in acc_html)
    checks.append(check("api.account_anon_guard", "api",
                        "FAIL" if leaked else "PASS",
                        "Кабинет без сессии отдаёт авторизованный интерфейс"
                        if leaked else "Кабинет без сессии не раскрывает личный интерфейс",
                        severity="Critical"))

    _, _, _, post_html = http_get(CFG["post_url"])
    post_form = 'id="title"' in post_html
    checks.append(check("api.post_anon_guard", "api",
                        "FAIL" if post_form else "PASS",
                        "Форма лота доступна без сессии" if post_form
                        else "Форма лота без сессии не отдаётся", severity="High"))

    status, _, _, html = http_get(CFG["catalog_url"] + "&page=9999")
    checks.append(check("api.catalog_page_oob", "api",
                        "WARN" if status == 200 and len(html) > 50000 else
                        ("PASS" if status in (200, 404) else "FAIL"),
                        f"Каталог, стр. 9999: HTTP {status}, bytes={len(html)}"
                        + (" (отдаёт контент вместо 404)" if status == 200 and len(html) > 50000 else "")))

    # JSON-контракт: неизвестный API-путь не должен отдавать HTML-стектрейс
    status, _, headers, html = http_get(ORIGIN + "/api/qa-nonexistent")
    ctype = headers.get("content-type", "")
    checks.append(check("api.unknown_api", "api",
                        "FAIL" if "text/html" in ctype and php_error.search(html) else "PASS",
                        f"/api/qa-nonexistent: HTTP {status}, content-type={ctype or '—'}"))
    return checks


# ----------------------------------------------------------------- security --
def _cookie_checks(checks):
    pw, br = launch()
    try:
        ctx = br.new_context(viewport={"width": 1280, "height": 720},
                             ignore_https_errors=True)
        page = ctx.new_page()
        ok = login(page, "authorized")
        cookies = ctx.cookies()
        checks.append(check("sec.login_for_cookies", "security",
                            "PASS" if ok else "FAIL",
                            f"Вход для проверки cookie: {ok}"))
        auth = [c for c in cookies if c.get("name") in
                ("PHPSESSID", "kroha_session", "session", "auth")]
        target = auth or cookies
        for c in target:
            flags = []
            if not c.get("httpOnly"):
                flags.append("нет HttpOnly")
            if not c.get("secure"):
                flags.append("нет Secure")
            if not c.get("sameSite") or c.get("sameSite") == "None":
                flags.append(f"SameSite={c.get('sameSite')}")
            checks.append(check(f"sec.cookie.{c['name']}", "security",
                                "FAIL" if flags else "PASS",
                                f"cookie {c['name']}: " + (", ".join(flags) or "флаги в порядке"),
                                severity="High"))
        ctx.close()
    finally:
        br.close()
        pw.stop()


def mode_security():
    checks = []
    status, final, headers, html = http_get(CFG["base_url"])

    expectations = [
        ("sec.csp", "Content-Security-Policy", "Medium"),
        ("sec.xfo", "X-Frame-Options", "Medium"),
        ("sec.nosniff", "X-Content-Type-Options", "Medium"),
        ("sec.referrer", "Referrer-Policy", "Low"),
        ("sec.hsts", "Strict-Transport-Security", "High"),
        ("sec.permissions", "Permissions-Policy", "Low"),
    ]
    for cid, header, sev in expectations:
        val = headers.get(header.lower())
        level = "PASS" if val else ("WARN" if sev == "Low" else "FAIL")
        if header == "X-Frame-Options" and not val:
            csp = headers.get("content-security-policy", "")
            if "frame-ancestors" in csp:
                level, val = "PASS", "в CSP frame-ancestors"
        checks.append(check(cid, "security", level,
                            f"{header}: {val or 'отсутствует'}", severity=sev))

    for header in ("server", "x-powered-by"):
        val = headers.get(header)
        checks.append(check(f"sec.disclosure.{header}", "security",
                            "WARN" if val else "PASS",
                            f"{header}: {val or 'не раскрывается'}"))

    # HTTPS-редирект
    host = ORIGIN.replace("https://", "")
    st, loc, _, _ = http_get("http://" + host + "/", redirect=False)
    checks.append(check("sec.https_redirect", "security",
                        "PASS" if st in (301, 302, 307, 308) and "https://" in loc else "FAIL",
                        f"http://{host}/ -> HTTP {st}, Location={loc or '—'}",
                        severity="High"))

    # Отражённый XSS (безопасный GET, без выполнения)
    payload = "<script>alert(1)</script>"
    url = CFG["base_url"] + "?q=" + urllib.parse.quote(payload)
    _, _, _, body = http_get(url)
    checks.append(check("sec.xss_reflection", "security",
                        "FAIL" if payload in body else "PASS",
                        "Параметр q отражается без экранирования"
                        if payload in body else "Отражения сырого <script> нет",
                        severity="Critical"))

    # CSRF-токены и mixed content через браузер
    pw, br = launch()
    try:
        ctx = br.new_context(viewport={"width": 1280, "height": 720},
                             ignore_https_errors=True)
        page = ctx.new_page()
        goto(page, CFG["base_url"], 500)
        stats = page.evaluate("""() => {
            const forms = [...document.querySelectorAll('form')];
            const post = forms.filter(f => (f.method||'').toLowerCase() === 'post');
            const withToken = post.filter(f => f.querySelector(
                'input[name=csrf],input[name=_token],input[name=token]'));
            const mixed = performance.getEntriesByType('resource')
                .filter(e => e.name.startsWith('http://')).map(e => e.name).slice(0,5);
            return {post: post.length, withToken: withToken.length, mixed};
        }""")
        checks.append(check("sec.csrf", "security",
                            "PASS" if stats["withToken"] == stats["post"] else "FAIL",
                            f"POST-форм: {stats['post']}, с CSRF-токеном: {stats['withToken']}",
                            severity="High"))
        checks.append(check("sec.mixed_content", "security",
                            "FAIL" if stats["mixed"] else "PASS",
                            f"http-ресурсов на https-странице: {len(stats['mixed'])}"
                            + (f"; {stats['mixed'][:2]}" if stats["mixed"] else "")))
        ctx.close()
    finally:
        br.close()
        pw.stop()

    _cookie_checks(checks)
    return checks


# --------------------------------------------------------------------- a11y --
A11Y_JS = r"""() => {
  const name = el => (el.getAttribute('aria-label') ||
      el.getAttribute('aria-labelledby') ||
      el.innerText || el.textContent || el.getAttribute('title') ||
      el.value || '').trim();
  const visible = el => !!(el.offsetParent || el.getClientRects().length);
  const issues = [];
  const add = (type, detail) => issues.push({type, detail: String(detail).slice(0, 160)});

  if (!document.documentElement.lang) add('lang', 'html без атрибута lang');
  const title = (document.title || '').trim();
  if (!title) add('title', 'пустой <title>');
  if (!document.querySelector('meta[name=viewport]')) add('viewport', 'нет meta viewport');

  const imgs = [...document.images].filter(visible);
  const noAlt = imgs.filter(i => !i.hasAttribute('alt'));
  if (noAlt.length) add('img_alt', `${noAlt.length} img без alt: ` +
      noAlt.slice(0,3).map(i => i.getAttribute('src') || '?').join(', '));

  const fields = [...document.querySelectorAll('input,select,textarea')]
      .filter(e => visible(e) && !['hidden','submit','button','reset','image'].includes(e.type));
  const unlabeled = [];
  for (const f of fields) {
    const id = f.id;
    const hasLabel = (id && document.querySelector(`label[for="${CSS.escape(id)}"]`)) ||
        f.closest('label') || f.getAttribute('aria-label') ||
        f.getAttribute('aria-labelledby') || f.getAttribute('title');
    if (!hasLabel) unlabeled.push(f.id || f.name || f.type);
  }
  if (unlabeled.length) add('field_label', `${unlabeled.length} полей без label/aria-label: ` +
      unlabeled.slice(0,4).join(', '));

  const clickable = [...document.querySelectorAll('a,button,[role=button]')].filter(visible);
  const unnamed = clickable.filter(e => !name(e));
  if (unnamed.length) add('control_name', `${unnamed.length} кликабельных элементов без имени`);

  const ids = [...document.querySelectorAll('[id]')].map(e => e.id);
  const dup = [...new Set(ids.filter((x,i) => ids.indexOf(x) !== i))];
  if (dup.length) add('dup_id', `дубли ID: ${dup.slice(0,5).join(', ')}`);

  const hs = [...document.querySelectorAll('h1,h2,h3,h4,h5,h6')].filter(visible);
  const h1 = hs.filter(h => h.tagName === 'H1').length;
  if (h1 !== 1) add('h1_count', `H1 на странице: ${h1}`);
  let prev = 0;
  for (const h of hs) {
    const lvl = +h.tagName[1];
    if (prev && lvl > prev + 1) add('heading_skip', `${'H'+prev} -> ${'H'+lvl}: ${name(h)}`);
    prev = lvl;
  }

  const positiveTab = [...document.querySelectorAll('[tabindex]')]
      .filter(e => +e.getAttribute('tabindex') > 0);
  if (positiveTab.length) add('tabindex', `${positiveTab.length} элементов с tabindex > 0`);

  const blank = [...document.querySelectorAll('a[target=_blank]')]
      .filter(a => !/noopener|noreferrer/.test(a.rel || ''));
  if (blank.length) add('blank_rel', `${blank.length} target=_blank без rel=noopener`);

  const noNameLinks = [...document.querySelectorAll('a')].filter(visible)
      .filter(a => !name(a) && !a.querySelector('img[alt]:not([alt=""])'));
  if (noNameLinks.length) add('link_name', `${noNameLinks.length} ссылок без текста`);

  return {issues, counts: {imgs: imgs.length, fields: fields.length,
                            clickable: clickable.length, headings: hs.length}};
}"""


def mode_a11y():
    checks = []
    pages = [
        ("home", CFG["base_url"]),
        ("catalog", CFG["catalog_url"]),
        ("item", first_item_url()),
        ("register", CFG["register_url"]),
    ]
    pw, br = launch()
    try:
        ctx = br.new_context(viewport={"width": 1280, "height": 720},
                             ignore_https_errors=True)
        page = ctx.new_page()
        for name, url in pages:
            try:
                goto(page, url, 700)
                data = page.evaluate(A11Y_JS)
            except Exception as e:  # noqa: BLE001
                checks.append(check(f"a11y.{name}", "a11y", "ERROR",
                                    f"{url}: {type(e).__name__}: {e}"))
                continue
            issues = data["issues"]
            critical = [i for i in issues if i["type"] in
                        ("lang", "title", "field_label", "control_name", "dup_id")]
            checks.append(check(f"a11y.{name}", "a11y",
                                "FAIL" if critical else ("WARN" if issues else "PASS"),
                                f"{url}: " + ("; ".join(
                                    f"{i['type']}: {i['detail']}" for i in issues[:5]) or "проблем нет"),
                                severity="High" if critical else "Low"))
        # Форма создания лота — самая насыщенная форма
        if login(page, "authorized"):
            goto(page, CFG["base_url"], 500)
            page.locator("a.nav-cta").first.click()
            page.wait_for_timeout(800)
            card = page.locator(".post-kind-card:has-text('Объявление')").first
            if card.count():
                card.click()
                page.wait_for_timeout(800)
                data = page.evaluate(A11Y_JS)
                issues = data["issues"]
                checks.append(check("a11y.post_form", "a11y",
                                    "FAIL" if issues else "PASS",
                                    "Форма лота: " + ("; ".join(
                                        f"{i['type']}: {i['detail']}" for i in issues[:6])
                                        or "проблем нет")))
        else:
            checks.append(check("a11y.post_form", "a11y", "SKIP",
                                "Форма лота: не удалось авторизоваться"))
        ctx.close()
    finally:
        br.close()
        pw.stop()
    return checks


# --------------------------------------------------------------------- perf --
PERF_JS = r"""() => {
  const nav = performance.getEntriesByType('navigation')[0] || {};
  const res = performance.getEntriesByType('resource') || [];
  const bytes = res.reduce((s, r) => s + (r.transferSize || 0), 0);
  return {
    ttfb: Math.round(nav.responseStart || 0),
    dcl: Math.round(nav.domContentLoadedEventEnd || 0),
    load: Math.round(nav.loadEventEnd || 0),
    requests: res.length,
    transfer: bytes,
    domNodes: document.querySelectorAll('*').length
  };
}"""


def mode_perf():
    checks = []
    pages = [("home", CFG["base_url"]), ("catalog", CFG["catalog_url"]),
             ("item", first_item_url())]
    pw, br = launch()
    try:
        ctx = br.new_context(viewport={"width": 1280, "height": 720},
                             ignore_https_errors=True)
        page = ctx.new_page()
        thresholds = {"ttfb": 1000, "dcl": 3500, "load": 6000,
                      "requests": 150, "transfer": 5 * 1024 * 1024}
        for name, url in pages:
            failed = []

            def on_response(r, bucket=failed):
                if r.status >= 500:
                    bucket.append((r.status, r.url))

            page.on("response", on_response)
            try:
                goto(page, url, 500)
                page.wait_for_load_state("load", timeout=30000)
                m = page.evaluate(PERF_JS)
            except Exception as e:  # noqa: BLE001
                checks.append(check(f"perf.{name}", "perf", "ERROR",
                                    f"{url}: {type(e).__name__}: {e}"))
                continue
            finally:
                page.remove_listener("response", on_response)
            bad = [k for k, limit in thresholds.items() if m.get(k, 0) > limit]
            checks.append(check(f"perf.{name}", "perf",
                                "FAIL" if bad else "PASS",
                                f"{url}: TTFB={m['ttfb']}ms, DCL={m['dcl']}ms, "
                                f"load={m['load']}ms, requests={m['requests']}, "
                                f"transfer={m['transfer'] // 1024}KB, DOM={m['domNodes']}"
                                + (f"; превышено: {', '.join(bad)}" if bad else ""),
                                severity="Medium" if bad else "Low"))
            if failed:
                checks.append(check(f"perf.{name}.5xx", "perf", "FAIL",
                                    f"HTTP 5xx: {failed[:3]}", severity="High"))
        ctx.close()
    finally:
        br.close()
        pw.stop()
    return checks


# -------------------------------------------------------------------- audit --
NS = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def read_registry(path):
    """Возвращает список строк {номер, M, R, S, T, U} из реестра."""
    z = zipfile.ZipFile(path)
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        root = ET.fromstring(z.read("xl/sharedStrings.xml"))
        for si in root.findall(NS + "si"):
            shared.append("".join(t.text or "" for t in si.iter(NS + "t")))
    sheet = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    rows = []
    for row in sheet.iter(NS + "row"):
        cells = {}
        for c in row.findall(NS + "c"):
            ref = c.get("r")
            col = re.match(r"[A-Z]+", ref).group(0)
            v = c.find(NS + "v")
            if c.get("t") == "s" and v is not None:
                cells[col] = shared[int(v.text)]
            elif v is not None:
                cells[col] = v.text
            else:
                isel = c.find(NS + "is")
                if isel is not None:
                    cells[col] = "".join(t.text or "" for t in isel.iter(NS + "t"))
        a = (cells.get("A") or "").strip()
        if a.isdigit():
            rows.append({"num": int(a), "M": cells.get("M"), "R": cells.get("R"),
                         "S": cells.get("S"), "T": cells.get("T"),
                         "U": cells.get("U")})
    return rows


def mode_audit():
    checks = []
    if not REGISTRY.exists():
        return [check("audit.registry", "audit", "FAIL", f"нет файла {REGISTRY}")]
    rows = read_registry(REGISTRY)
    nums = [r["num"] for r in rows]
    checks.append(check("audit.registry_rows", "audit",
                        "PASS" if len(rows) == 234 else "FAIL",
                        f"строк-дефектов: {len(rows)} (ожидается 234)"))
    checks.append(check("audit.registry_unique", "audit",
                        "PASS" if len(nums) == len(set(nums)) else "FAIL",
                        f"уникальных ID: {len(set(nums))} из {len(nums)}"))
    checks.append(check("audit.registry_sequence", "audit",
                        "PASS" if sorted(nums) == list(range(1, 235)) else "WARN",
                        f"диапазон ID: {min(nums) if nums else '—'}..{max(nums) if nums else '—'}"))

    allowed = {"PASSED", "FAILED", "BLOCKED", "NOT CHECKED"}
    bad_m = [r["num"] for r in rows if (r["M"] or "") not in allowed]
    bad_r = [r["num"] for r in rows if (r["R"] or "") not in allowed]
    checks.append(check("audit.m_allowed", "audit",
                        "PASS" if not bad_m else "FAIL",
                        f"недопустимые M: {bad_m[:10]}" if bad_m else "M в допустимых значениях"))
    checks.append(check("audit.r_allowed", "audit",
                        "PASS" if not bad_r else "FAIL",
                        f"недопустимые R: {bad_r[:10]}" if bad_r else "R в допустимых значениях"))

    sweep = json.loads(SWEEP.read_text(encoding="utf-8")) if SWEEP.exists() else {}
    reg_ids = {str(n) for n in nums}
    # ID вне реестра (например #235 только в реестре 02.12.26) в сверку
    # не входят: колонок для них в этом файле нет
    sweep_only = sorted((n for n in sweep if n not in reg_ids),
                        key=lambda x: int(x) if x.isdigit() else 0)
    sweep_cnt = Counter(
        VERDICT_MAP.get(v.get("verdict"), v.get("verdict"))
        for nid, v in sweep.items() if nid in reg_ids)
    reg_cnt = Counter(r["R"] for r in rows)
    same = all(reg_cnt.get(k, 0) == sweep_cnt.get(k, 0)
               for k in ("PASSED", "FAILED", "BLOCKED"))
    checks.append(check("audit.counts_match", "audit",
                        "PASS" if same else "FAIL",
                        f"реестр R={dict(reg_cnt)} vs sweep(только ID реестра)="
                        f"{dict(sweep_cnt)}"
                        + (f"; вне реестра: {sweep_only}" if sweep_only else ""),
                        severity="High"))

    mism = []
    for r in rows:
        if str(r["num"]) not in sweep:
            continue
        expected = VERDICT_MAP.get(sweep[str(r["num"])].get("verdict"))
        if r["R"] != expected:
            mism.append(f"#{r['num']}: R={r['R']} != {expected}")
    checks.append(check("audit.per_defect_match", "audit",
                        "PASS" if not mism else "FAIL",
                        "; ".join(mism[:8]) if mism else "R совпадает по каждому ID",
                        severity="High"))

    no_fact = [r["num"] for r in rows if r["R"] in ("FAILED", "BLOCKED") and not (r["S"] or "").strip()]
    no_date = [r["num"] for r in rows if r["R"] in ("FAILED", "BLOCKED") and not (r["U"] or "").strip()]
    checks.append(check("audit.fail_blocked_evidence", "audit",
                        "FAIL" if no_fact else "PASS",
                        f"FAILED/BLOCKED без факта: {no_fact[:10]}" if no_fact else "факт заполнен"))
    checks.append(check("audit.fail_blocked_date", "audit",
                        "WARN" if no_date else "PASS",
                        f"FAILED/BLOCKED без даты: {no_date[:10]}" if no_date else "дата заполнена"))

    if ALL_DEFECTS.exists():
        defects = json.loads(ALL_DEFECTS.read_text(encoding="utf-8"))
        dnums = {int(d["num"]) for d in defects}
        checks.append(check("audit.defects_count", "audit",
                            "PASS" if len(defects) == 228 else "WARN",
                            f"all_defects.json: {len(defects)} дефектов (ожидается 228)"))
        checks.append(check("audit.defects_subset", "audit",
                            "PASS" if dnums <= set(nums) else "FAIL",
                            f"ID вне реестра: {sorted(dnums - set(nums))[:10] or 'нет'}"))
        uncovered = sorted(dnums - {int(k) for k in sweep})
        checks.append(check("audit.coverage", "audit",
                            "PASS" if not uncovered else "WARN",
                            f"без вердикта: {len(uncovered)} ({uncovered[:12]})"))

    if COVERAGE.exists():
        with COVERAGE.open(encoding="utf-8-sig") as f:
            cov = list(csv.DictReader(f))
        cnums = [int(r["num"]) for r in cov]
        checks.append(check("audit.coverage_rows", "audit",
                            "PASS" if len(cnums) == len(set(cnums)) == 228 else "FAIL",
                            f"regression_coverage.csv: строк={len(cnums)}, "
                            f"уникальных={len(set(cnums))}"))
        no_suite = [r["num"] for r in cov if not (r.get("regression_suite") or "").strip()]
        checks.append(check("audit.coverage_suite", "audit",
                            "PASS" if not no_suite else "FAIL",
                            f"без набора регресса: {no_suite[:10]}" if no_suite else "набор указан у всех"))
    else:
        checks.append(check("audit.coverage_rows", "audit", "WARN",
                            "нет regression_coverage.csv"))
    return checks


# ----------------------------------------------------------------------- db --
def mode_db(sql):
    if not re.match(r"\s*(select|show|describe|explain|with)\b", sql, re.I):
        return [check("db.guard", "db", "FAIL",
                      "разрешены только SELECT/SHOW/DESCRIBE/EXPLAIN/WITH")]
    import pma_query

    try:
        heads, rows = pma_query.run(sql)
    except Exception as e:  # noqa: BLE001
        return [check("db.query", "db", "FAIL", f"{type(e).__name__}: {e}")]
    preview = " | ".join(heads) + " || " + " ; ".join(
        ", ".join(r) for r in rows[:3])
    return [check("db.query", "db", "PASS",
                  f"строк={len(rows)}; {preview[:500]}")]


# --------------------------------------------------------------------- save --
def save(mode, checks):
    payload = {"mode": mode, "date": DATE, "stand": CFG["base_url"],
               "checks": checks,
               "summary": dict(Counter(c["verdict"] for c in checks))}
    (QA_DIR / f"{mode}.json").write_text(
        json.dumps(payload, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = [f"# QA {mode} — {DATE}", "", f"Стенд: `{CFG['base_url']}`", "",
             f"Итог: " + ", ".join(f"{k}={v}" for k, v in
                                   Counter(c["verdict"] for c in checks).items() or {"—": 0}),
             "", "| Проверка | Область | Вердикт | Факт |", "|---|---|---|---|"]
    for c in checks:
        fact = c["fact"].replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {c['id']} | {c['area']} | **{c['verdict']}** | {fact} |")
    (QA_DIR / f"{mode}.md").write_text("\n".join(lines), encoding="utf-8")
    print(f"\n[{mode}] " + ", ".join(
        f"{k}={v}" for k, v in Counter(c["verdict"] for c in checks).items()))
    print(f"  -> {QA_DIR / (mode + '.md')}")


def mode_requirements():
    """Матрица прослеживаемости требований + покрытие кейсов «Маркет»."""
    from market_traceability import main as market_main
    market_main()
    print()
    return requirements_main([])


def main(argv):
    mode = (argv[0] if argv else "all").lower()
    if mode == "db":
        sql = " ".join(argv[1:]).strip()
        if not sql:
            print('Использование: python run_qa_checks.py db "SELECT ..."')
            return 1
        checks = mode_db(sql)
    elif mode == "api":
        checks = mode_api()
    elif mode == "security":
        checks = mode_security()
    elif mode == "a11y":
        checks = mode_a11y()
    elif mode == "perf":
        checks = mode_perf()
    elif mode == "audit":
        checks = mode_audit()
    elif mode == "requirements":
        return mode_requirements()
    elif mode == "all":
        checks = []
        for fn in (mode_api, mode_security, mode_a11y, mode_perf, mode_audit):
            checks.extend(fn())
        requirements_main([])
        try:
            from market_traceability import main as market_main
            market_main()
        except Exception as exc:
            print(f"market_traceability: {type(exc).__name__}: {exc}")
    else:
        print(__doc__)
        return 1
    save(mode, checks)
    failed = [c for c in checks if c["verdict"] == "FAIL"]
    if failed:
        print("\nFAIL:", ", ".join(c["id"] for c in failed))
    return 2 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
