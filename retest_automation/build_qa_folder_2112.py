#!/usr/bin/env python3
"""Сборка папки доказательств QA_21_12_26 (сверка с отчётом 17.12.2026).

Содержимое — только подтверждённые артефакты и вердикты:
  01_report_17_12/  — исходный отчёт разработчика + текст + карта разделов
  02_facts/         — sweep_results.json, JSON перепроверок 18-21.12, реестр/сверка
  03_screenshots/   — кадры 18-21.12 + архив 15-16.12 (archive_16_12/)
  04_http/          — заголовки безопасности 18.12 + сводка
  05_videos/        — видео лимитов/#13/#147 (архив 15-16.12)
  06_evidence_1212/ — архивные скриншоты 14-16.12 по отдельным ID

Секреты вычищаются при копировании.
"""
import json
import re
import shutil
from datetime import datetime
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.shared import Cm, Pt

ROOT = Path(r"D:\ПРОЕКТЫ_АКАТОСФЕРА\Кроха")
RES = ROOT / "retest_automation" / "results"
SWEEP_DIR = RES / "sweep"
QA = ROOT / "QA_21_12_26"
QA16 = ROOT / "QA_16_12_26"
NOW = "21.12.2026"
STAND = "https://cu890693.tw1.ru/index.php"
BASE = ""  # для публикации на хостинге: абсолютный префикс

SECRET_PATTERNS = [
    (re.compile(r"Demo123!|Retest123!|QaOrder123!|QaMod123!|QaAvatar123!|admin123AA!"), "<redacted>"),
    (re.compile(r'name="csrf"[^>]*value="[0-9a-f]{16,}"'), 'name="csrf" value="<redacted>"'),
    (re.compile(r'value="[0-9a-f]{32}"'), 'value="<redacted>"'),
]


def sanitize_text(s):
    for rx, rep in SECRET_PATTERNS:
        s = rx.sub(rep, s)
    return s


def sanitize_json(obj):
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if re.search(r"password|passwd|secret|token|csrf|cookie|auth", str(k), re.I):
                out[k] = "<redacted>"
            else:
                out[k] = sanitize_json(v)
        return out
    if isinstance(obj, list):
        return [sanitize_json(x) for x in obj]
    if isinstance(obj, str):
        return sanitize_text(obj)
    return obj


def copy_file(src, dst, text=True):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if text and src.suffix.lower() in (".json", ".txt", ".md", ".html", ".htm", ".csv", ".log"):
        try:
            s = src.read_text(encoding="utf-8-sig")
        except UnicodeDecodeError:
            s = src.read_text(encoding="utf-8", errors="replace")
        if src.suffix.lower() == ".json":
            try:
                s = json.dumps(sanitize_json(json.loads(s)), ensure_ascii=False, indent=2)
            except Exception:
                s = sanitize_text(s)
        else:
            s = sanitize_text(s)
        dst.write_text(s, encoding="utf-8")
    else:
        shutil.copy2(src, dst)


# ---------- docx helpers ----------
def _u(path):
    if not path:
        return ""
    return (BASE.rstrip("/") + "/" + path.lstrip("/")) if BASE else path


def _hyperlink(paragraph, url, text, size=8):
    part = paragraph.part
    r_id = part.relate_to(_u(url), RT.HYPERLINK, is_external=True)
    hl = OxmlElement("w:hyperlink")
    hl.set(qn("r:id"), r_id)
    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    c = OxmlElement("w:color")
    c.set(qn("w:val"), "0563C1")
    rPr.append(c)
    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rPr.append(u)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(size * 2)))
    rPr.append(sz)
    new_run.append(rPr)
    t = OxmlElement("w:t")
    t.text = text
    new_run.append(t)
    hl.append(new_run)
    paragraph._p.append(hl)


def _cell(cell, text, size=8, bold=False):
    cell.text = ""
    p = cell.paragraphs[0]
    run = p.add_run(str(text))
    run.font.size = Pt(size)
    run.bold = bold
    run.font.name = "Calibri"


def _cell_links(cell, links, size=7):
    cell.text = ""
    p = cell.paragraphs[0]
    for i, (text, url) in enumerate(links):
        if i:
            r = p.add_run("; ")
            r.font.size = Pt(size)
        _hyperlink(p, url, text, size=size)


def _shade(cell, color="EDF2F7"):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tcPr.append(shd)


def _widths(table, widths_cm):
    for row in table.rows:
        for i, w in enumerate(widths_cm):
            if i < len(row.cells):
                row.cells[i].width = Cm(w)


def _esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


ARCHIVE_MAIN = [
    "b14_jfif", "b169_moscow", "b219_221_zeros", "b234_crop", "b243_popup",
    "b4_latin_name", "b8_city_manual", "b85_n229_catalog", "d237_iframe",
    "f238_244_headers", "f242_headings", "n198_avatar", "n24_reset", "n243_page",
    "n5_email_paste", "n5_email_typed", "n5_email320",
]
ARCHIVE_FACTS = [
    "b14_jfif", "b169_moscow", "b219_221_zeros", "b234_crop", "b243_popup",
    "b4_latin_name", "b8_city_manual", "b85_n229_catalog", "d237_iframe",
    "f238_244_headers", "f242_headings", "n198_avatar", "n24_reset",
    "n243_page", "n5_email_typed", "n5_email320", "v13_register", "v147_filter",
]
ARCHIVE_EV = [
    "ev_05_field.png", "ev_05_submit.png", "ev_113_sold.png",
    "ev_113_unavailable.png", "ev_113.json", "ev_147_pct.png",
    "ev_147_und.png", "ev_147.json", "ev_198_header.png",
    "ev_198_settings.png", "ev_198.json", "ev_237_iframe.png",
    "ev_24_error.png", "ev_24_response.png", "ev_241_page9999.png",
    "ev_242_headings.png", "p13_15.12.json", "p13_diag_15.12.json",
    "p13_server_15.12.html", "p13_server_15.12.json", "p13_timing_15.12.json",
]
ARCHIVE_DEEP = [
    "ev113_catalog.png", "ev113_listing.png", "ev13_result.png",
    "ev13c_result.png", "ev234_crop.png", "ev243c_register.png",
    "ev56_after.png", "ev56_form.png", "ev56_loading.png",
]
VIDEOS = [
    "v13_register.webm", "preview_v13_register.png",
    "v147_filter.webm", "preview_v147_filter.png",
    "v205_title.webm", "preview_v205_title.png",
    "v206_size.webm", "preview_v206_size.png",
    "v210_desc.webm", "preview_v210_desc.png",
    "v211_city.webm", "preview_v211_city.png",
    "v216_child.webm", "preview_v216_child.png",
]

LAYOUT18 = [36, 59, 61, 68, 70, 75]
LAYOUT21 = [11, 12, 40, 48, 67, 72, 73, 86, 104, 115, 196, 202]
LIMITS = [205, 206, 210, 211, 216]
VIDEO_BY_ID = {205: "v205_title", 206: "v206_size", 210: "v210_desc",
               211: "v211_city", 216: "v216_child"}

ARCHIVE_BY_ID = {
    237: ["03_screenshots/archive_16_12/d237_iframe.png",
          "02_facts/archive_16_12/d237_iframe.json",
          "06_evidence_1212/ev_237_iframe.png"],
    242: ["03_screenshots/archive_16_12/f242_headings.png",
          "02_facts/archive_16_12/f242_headings.json",
          "06_evidence_1212/ev_242_headings.png"],
    238: ["03_screenshots/archive_16_12/f238_244_headers.png",
          "02_facts/archive_16_12/f238_244_headers.json"],
    244: ["03_screenshots/archive_16_12/f238_244_headers.png",
          "02_facts/archive_16_12/f238_244_headers.json"],
    13: ["06_evidence_1212/p13_server_15.12.json",
         "06_evidence_1212/p13_server_15.12.html",
         "06_evidence_1212/p13_diag_15.12.json",
         "06_evidence_1212/ev13c_result.png",
         "05_videos/v13_register.webm", "05_videos/preview_v13_register.png"],
    113: ["06_evidence_1212/ev_113.json", "06_evidence_1212/ev_113_sold.png",
          "06_evidence_1212/ev_113_unavailable.png",
          "06_evidence_1212/ev113_catalog.png",
          "06_evidence_1212/ev113_listing.png"],
    147: ["06_evidence_1212/ev_147.json", "06_evidence_1212/ev_147_pct.png",
          "06_evidence_1212/ev_147_und.png", "05_videos/v147_filter.webm",
          "05_videos/preview_v147_filter.png"],
    4: ["03_screenshots/archive_16_12/b4_latin_name.png",
        "02_facts/archive_16_12/b4_latin_name.json"],
    8: ["03_screenshots/archive_16_12/b8_city_manual.png",
        "02_facts/archive_16_12/b8_city_manual.json"],
    14: ["03_screenshots/archive_16_12/b14_jfif.png",
         "02_facts/archive_16_12/b14_jfif.json"],
    85: ["03_screenshots/archive_16_12/b85_n229_catalog.png",
         "02_facts/archive_16_12/b85_n229_catalog.json"],
    169: ["03_screenshots/archive_16_12/b169_moscow.png",
          "02_facts/archive_16_12/b169_moscow.json"],
    219: ["03_screenshots/archive_16_12/b219_221_zeros.png",
          "02_facts/archive_16_12/b219_221_zeros.json"],
    221: ["03_screenshots/archive_16_12/b219_221_zeros.png",
          "02_facts/archive_16_12/b219_221_zeros.json"],
    234: ["03_screenshots/archive_16_12/b234_crop.png",
          "02_facts/archive_16_12/b234_crop.json",
          "06_evidence_1212/ev234_crop.png"],
    243: ["03_screenshots/archive_16_12/b243_popup.png",
          "03_screenshots/archive_16_12/n243_page.png",
          "02_facts/archive_16_12/b243_popup.json",
          "02_facts/archive_16_12/n243_page.json",
          "06_evidence_1212/ev243c_register.png"],
    5: ["03_screenshots/archive_16_12/n5_email_paste.png",
        "03_screenshots/archive_16_12/n5_email_typed.png",
        "03_screenshots/archive_16_12/n5_email320.png",
        "02_facts/archive_16_12/n5_email320.json",
        "02_facts/archive_16_12/n5_email_typed.json",
        "06_evidence_1212/ev_05_field.png",
        "06_evidence_1212/ev_05_submit.png"],
    198: ["03_screenshots/archive_16_12/n198_avatar.png",
          "02_facts/archive_16_12/n198_avatar.json",
          "06_evidence_1212/ev_198_settings.png",
          "06_evidence_1212/ev_198_header.png",
          "06_evidence_1212/ev_198.json"],
    24: ["03_screenshots/archive_16_12/n24_reset.png",
         "02_facts/archive_16_12/n24_reset.json",
         "06_evidence_1212/ev_24_response.png",
         "06_evidence_1212/ev_24_error.png"],
    233: ["03_screenshots/archive_16_12/n24_reset.png",
          "02_facts/archive_16_12/n24_reset.json"],
    56: ["02_facts/recheck_1218.json", "06_evidence_1212/ev56_loading.png",
         "06_evidence_1212/ev56_form.png", "06_evidence_1212/ev56_after.png"],
    241: ["04_http/headers_check_18.12.json",
          "06_evidence_1212/ev_241_page9999.png"],
    229: ["03_screenshots/archive_16_12/b85_n229_catalog.png",
          "02_facts/archive_16_12/b85_n229_catalog.json"],
    236: ["04_http/headers_check_18.12.json", "04_http/http_headers_summary.md"],
    239: ["04_http/headers_check_18.12.json", "04_http/http_headers_summary.md"],
    240: ["04_http/headers_check_18.12.json", "04_http/http_headers_summary.md"],
    245: ["04_http/headers_check_18.12.json", "04_http/http_headers_summary.md"],
}


def build_evidence():
    """Копирует доказательства в QA_21_12_26; возвращает число файлов."""
    n = 0
    for sub in ("01_report_17_12", "02_facts", "03_screenshots",
                "04_http", "05_videos", "06_evidence_1212",
                "02_facts/archive_16_12", "03_screenshots/archive_16_12"):
        (QA / sub).mkdir(parents=True, exist_ok=True)

    def cp(src, rel):
        nonlocal n
        if src.exists():
            copy_file(src, QA / rel)
            n += 1
        else:
            print("  MISSING:", src)

    cp(ROOT / "market-tester-report-2026-12-17.docx",
       "01_report_17_12/market-tester-report-2026-12-17.docx")
    cp(RES / "market-tester-report-2026-12-17_v21.txt",
       "01_report_17_12/report_text.txt")
    cp(RES / "report1712_map.json", "01_report_17_12/report1712_map.json")
    cp(RES / "report1712_map.json", "02_facts/report1712_map.json")

    # факты 18-21.12
    cp(RES / "sweep_results.json", "02_facts/sweep_results_21_12_26.json")
    for name in ("recheck_layout_final_1221.json", "recheck_1218.json",
                 "recheck_1218_b.json", "recheck_1218_c.json",
                 "recheck_1218_d.json", "headers_check_18.12.json",
                 "layout_probe_1221_f.json", "layout_probe_1221_g.json",
                 "layout_probe_1221_h.json", "layout_probe_1221_d.json",
                 "layout_probe_1221_e.json", "layout_diag_1221.json",
                 "registry_15_12_dump.json", "regression_coverage.csv"):
        cp(RES / name, f"02_facts/{name}")
    cp(RES / "recheck_layout_1218.json",
       "02_facts/recheck_layout_1218.json")
    cp(RES / "qa" / "doc_sync_02.12.json", "02_facts/doc_sync_02.12.json")

    # скриншоты 18-21.12
    if SWEEP_DIR.exists():
        for p in sorted(SWEEP_DIR.glob("vera1221_*.png")):
            cp(p, f"03_screenshots/{p.name}")
        for p in sorted(SWEEP_DIR.glob("recheck1218L_*.png")):
            cp(p, f"03_screenshots/{p.name}")
        for p in sorted(SWEEP_DIR.glob("recheck1218*.png")):
            cp(p, f"03_screenshots/{p.name}")
        for p in sorted(SWEEP_DIR.glob("probe1221_chat_*.png")):
            cp(p, f"03_screenshots/{p.name}")
        cp(SWEEP_DIR / "recheck1221_197_1024x768.png",
           "03_screenshots/recheck1221_197_1024x768.png")

    # архив 15-16.12
    for name in ARCHIVE_MAIN:
        cp(QA16 / "02_screenshots" / f"{name}.png",
           f"03_screenshots/archive_16_12/{name}.png")
    for name in ARCHIVE_FACTS:
        cp(QA16 / "02_screenshots" / "facts" / f"{name}.json",
           f"02_facts/archive_16_12/{name}.json")
    for name in ARCHIVE_EV:
        cp(QA16 / "05_evidence_1212" / name, f"06_evidence_1212/{name}")
    for name in ARCHIVE_DEEP:
        cp(QA16 / "06_evidence_1212_deep" / name,
           f"06_evidence_1212/{name}")
    for name in VIDEOS:
        cp(QA16 / "03_videos" / name, f"05_videos/{name}")

    cp(RES / "headers_check_18.12.json", "04_http/headers_check_18.12.json")

    # 04_http: сводка по заголовкам
    hd = json.loads((RES / "headers_check_18.12.json").read_text(encoding="utf-8"))
    lines = [
        "# HTTP-заголовки и контент (проверка 18.12.2026)",
        "",
        f"Стенд: {STAND}",
        "",
        "| URL | HTTP | Размер | X-Frame-Options | X-Content-Type-Options | "
        "CSP | HSTS | Referrer-Policy | Permissions-Policy | Server |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for url, h in hd.items():
        if url == "http_redirect":
            continue
        lines.append(
            f"| `{url}` | {h.get('status')} | {h.get('size')} | {h.get('xfo')} | "
            f"{h.get('nosniff')} | {h.get('csp')} | {h.get('hsts')} | "
            f"{h.get('referrer')} | {h.get('perms')} | `{h.get('server')}` |")
    hr = hd.get("http_redirect", {})
    lines += [
        "",
        f"**HTTP→HTTPS:** `http://cu890693.tw1.ru/index.php` → HTTP {hr.get('status')}, "
        f"URL {hr.get('url')}, редиректа на HTTPS нет.",
        "",
        "## Выводы по ID",
        "",
        "| ID | Проверка | Факт | Вердикт |",
        "|---|---|---|---|",
        "| 236 | Content-Security-Policy | заголовок отсутствует на всех страницах | FAIL |",
        "| 237 | X-Frame-Options | `SAMEORIGIN` присутствует на всех страницах | PASS |",
        "| 238 | X-Content-Type-Options | `nosniff` присутствует на всех страницах | PASS |",
        "| 239 | Strict-Transport-Security (HSTS) | заголовок отсутствует | FAIL |",
        "| 240 | HTTP→HTTPS | HTTP 200 без редиректа | FAIL |",
        "| 241 | `/index.php?page=9999` | HTTP 200, полный контент вместо 404 | FAIL |",
        "| 243 | H1 на `register.php` | H1 отсутствует, только H2 «Регистрация» (recheck_1218_b.json) | FAIL |",
        "| 244 | Referrer-Policy, Permissions-Policy | `strict-origin-when-cross-origin`, `camera=(), microphone=(), geolocation=()` | PASS |",
        "| 245 | Server | `nginx/1.30.9` раскрывается | FAIL |",
        "",
    ]
    (QA / "04_http" / "http_headers_summary.md").write_text(
        "\n".join(lines), encoding="utf-8")
    n += 1
    return n


def _m2v(text):
    return {"PASSED": "PASS", "FAILED": "FAIL", "FAIL": "FAIL",
            "NOT APPLICABLE": "BLOCKED", "NOT CHECKED": "BLOCKED"}.get(
        (text or "").strip().upper(), "?")


def _n2v(text):
    t = (text or "").lower()
    if "не воспроизводится" in t:
        return "PASS"
    if "воспроизводится" in t:
        return "FAIL"
    if "не проверено" in t:
        return "BLOCKED"
    return "?"


def reconcile_registry(sweep):
    raw = json.loads((RES / "registry_15_12_dump.json").read_text(encoding="utf-8"))
    reg = {}
    for row in raw.values():
        a = str(row.get("A", "")).strip()
        if a.isdigit():
            reg[int(a)] = {"M": str(row.get("M", "")).strip(),
                           "N": str(row.get("N", "")).strip(),
                           "B": str(row.get("B", "")).strip()}
    out = {"date": NOW, "registry": "Дефекты_Кроха_15_12_26.xlsx",
           "in_registry": len(reg), "M": {}, "N": {}}
    for col in ("M", "N"):
        conv = _m2v if col == "M" else _n2v
        stats = {"agree": 0, "conflict": 0, "empty": 0, "missing_sweep": 0}
        conflicts, empties, only_reg = [], [], []
        for i, r in sorted(reg.items()):
            sv = sweep.get(str(i), {}).get("verdict")
            if sv is None:
                stats["missing_sweep"] += 1
                only_reg.append(i)
                continue
            rv = conv(r[col])
            if rv == "?":
                stats["empty"] += 1
                empties.append(i)
            elif rv == sv:
                stats["agree"] += 1
            else:
                stats["conflict"] += 1
                conflicts.append({"id": i, "registry": r[col], "registry_verdict": rv,
                                  "sweep": sv})
        stats["only_registry"] = only_reg
        stats["conflict_ids"] = [c["id"] for c in conflicts]
        stats["empty_ids"] = empties
        stats["conflicts"] = conflicts
        out[col] = stats
    (QA / "02_facts" / "registry_reconcile_21_12.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    (QA / "02_facts" / "registry_reconcile_21_12.json").exists()
    return out


def main():
    QA.mkdir(exist_ok=True)
    print("Копирование доказательств...")
    nfiles = build_evidence()
    mapd = json.loads((RES / "report1712_map.json").read_text(encoding="utf-8"))
    sweep = json.loads((RES / "sweep_results.json").read_text(encoding="utf-8"))
    rec = reconcile_registry(sweep)
    copy_file(QA / "02_facts" / "registry_reconcile_21_12.json",
              QA / "02_facts" / "registry_reconcile_21_12.json")

    # ----- собрать строки разделов -----
    def ev_for(i):
        ev = []
        if i in LAYOUT18:
            ev += ["02_facts/recheck_layout_1218.json",
                   f"03_screenshots/recheck1218L_{i}_375.png",
                   f"03_screenshots/recheck1218L_{i}_768.png"]
        elif i in LAYOUT21:
            ev.append("02_facts/recheck_layout_final_1221.json")
            for vp in ("375x812", "768x1024"):
                ev.append(f"03_screenshots/vera1221_{i}_{vp}.png")
            if i in (104, 115, 196):
                ev += ["02_facts/layout_probe_1221_g.json",
                       "02_facts/layout_probe_1221_h.json",
                       "03_screenshots/probe1221_chat_375x812.png",
                       "03_screenshots/probe1221_chat_1280x720.png",
                       "03_screenshots/probe1221_chat_1920x1080.png"]
            if i == 196:
                ev.append("03_screenshots/vera1221_196_667x375.png")
                ev.append("03_screenshots/vera1221_196_812x375.png")
            if i == 73:
                ev += ["02_facts/layout_probe_1221_g.json"]
        elif i == 197:
            ev += ["02_facts/recheck_layout_final_1221.json",
                   "03_screenshots/recheck1221_197_1024x768.png"]
        elif i in LIMITS:
            ev += ["02_facts/recheck_1218.json", "02_facts/recheck_1218_b.json",
                   "02_facts/recheck_1218_c.json", "02_facts/recheck_1218_d.json",
                   f"05_videos/{VIDEO_BY_ID[i]}.webm",
                   f"05_videos/preview_{VIDEO_BY_ID[i]}.png"]
        else:
            ev += ARCHIVE_BY_ID.get(i, [])
        ev.append("02_facts/sweep_results_21_12_26.json")
        # только существующие файлы, без дублей
        seen, out = set(), []
        for p in ev:
            if p in seen:
                continue
            seen.add(p)
            if (QA / p).exists():
                out.append(p)
        return out

    sections = []
    for sec in mapd["sections"]:
        rows = []
        for i in sec["ids"]:
            r = sweep.get(str(i), {})
            v = r.get("verdict", "?")
            fact = str(r.get("fact", ""))
            rows.append({
                "id": i,
                "claim": mapd["claims"].get(str(i), ""),
                "verdict": v,
                "fact": fact,
                "date": r.get("date", ""),
                "evidence": ev_for(i),
            })
        sections.append({"key": sec["key"], "title": sec["title"], "rows": rows})

    report_ids = [r["id"] for s in sections for r in s["rows"]]
    not_in_report = sorted(int(k) for k in sweep if int(k) not in set(report_ids))
    not_counts = {}
    for i in not_in_report:
        v = sweep[str(i)].get("verdict", "?")
        not_counts[v] = not_counts.get(v, 0) + 1
    not_blocked = [i for i in not_in_report if sweep[str(i)].get("verdict") == "BLOCKED"]
    counts = {}
    for v in sweep.values():
        counts[v.get("verdict", "?")] = counts.get(v.get("verdict", "?"), 0) + 1
    rep_counts = {}
    for s in sections:
        for r in s["rows"]:
            rep_counts[r["verdict"]] = rep_counts.get(r["verdict"], 0) + 1

    # ----- summary.md -----
    lines = [
        "# QA_21_12_26 — сверка с ответом разработчика от 17.12.2026",
        "",
        f"**Дата:** {NOW}  ",
        f"**Стенд:** {STAND}  ",
        "**Источник истины:** `02_facts/sweep_results_21_12_26.json` (245 ID)",
        "",
        "## Итог",
        "",
        f"- Всего ID: 245 — **PASS {counts.get('PASS', 0)} / FAIL {counts.get('FAIL', 0)} / "
        f"BLOCKED {counts.get('BLOCKED', 0)}**",
        f"- В отчёте 17.12.2026 упомянуто 80 ID: PASS {rep_counts.get('PASS', 0)} / "
        f"FAIL {rep_counts.get('FAIL', 0)} / BLOCKED {rep_counts.get('BLOCKED', 0)}",
        f"- Не упомянуто в отчёте {len(not_in_report)} ID: PASS {not_counts.get('PASS', 0)}, "
        f"BLOCKED {not_counts.get('BLOCKED', 0)} (полный регресс 21.12: "
        f"{', '.join('#' + str(i) for i in not_blocked) or '—'} — на стенде нет "
        f"данных/условий сценария: активные аукционы завершены, форма возврата/"
        f"диалог недоступны)",
        "",
        "## Что подтвердилось и что нет",
        "",
        "- **Совпало («исправлено» / «не воспроизвелось»)**: 8/8 — #237, #242, #238, #244, "
        "#13, #113, #147, #143 → PASS.",
        "- **«Не является багом»** (9): #4, #8, #14, #85, #169, #219, #221, #234, #243 — "
        "у нас FAIL: поведение воспроизводится, вопрос в трактовке ТЗ/ожиданий.",
        "- **«Расхождения в результатах»** (7): #5, #198 — FAIL (факт воспроизводится); "
        "#205, #206, #210, #211, #216 — BLOCKED (на десктопе Chromium выделение/замена "
        "не воспроизводятся; env дефекта — Android).",
        "- **Замечания по вёрстке** (19): критика разработчика в адрес старых артефактов "
        "частично справедлива — прежний чекер инъектил длинную строку в служебные "
        "h1/h2/h3 и обёртки. При перепроверке 18–21.12 с инъекцией только в контентные "
        "элементы: **17 PASS** (#12, #36, #40, #48, #59, #61, #67, #68, #70, #72, #73, #75, "
        "#86, #104, #115, #196, #202), **1 FAIL** (#11 — переполняется описание "
        "`.item-desc`, гориз. скролл 365→1299), **1 BLOCKED** (#197 — нет активных "
        "аукционов и блока «Ваша ставка»).",
        "- **«Не подтверждено»** (4): #56 → PASS (форма открывается сразу); "
        "#24, #233, #241 → FAIL (письмо не доставляется — SMTP не настроен; "
        "`page=9999` отдаёт HTTP 200).",
        "- **«Пропущено»**: #229 → PASS.",
        "- **«Отложено»**: #236, #239, #240, #245 → FAIL (заголовки/редирект/Server).",
        "- **«Проверки не завершены»** (28 ID): все 28 остаются BLOCKED — совпадает с "
        "нашим списком; итог не получен.",
        "",
        "## Сверка с реестром заказчика `Дефекты_Кроха_15_12_26.xlsx`",
        "",
        f"- Колонка M («Ретест» заказчика): совпадений {rec['M']['agree']}, "
        f"расхождений {rec['M']['conflict']}, пусто {rec['M']['empty']}.",
        f"- Колонка N («Ретест QA 11.12.2026»): совпадений {rec['N']['agree']}, "
        f"расхождений {rec['N']['conflict']}, пусто {rec['N']['empty']}.",
        "- Полный список расхождений: `02_facts/registry_reconcile_21_12.json`.",
        "",
        "## Структура папки",
        "",
        "- `01_report_17_12/` — исходный отчёт 17.12, извлечённый текст, карта разделов.",
        "- `02_facts/` — JSON вердиктов и проверок 18–21.12, заголовки, сверка реестра.",
        "- `03_screenshots/` — кадры 18–21.12 (с инъекцией контентных элементов) и архив 15–16.12.",
        "- `04_http/` — HTTP-заголовки и сводка.",
        "- `05_videos/` — видео проверок лимитов и валидации (архив 15–16.12).",
        "- `06_evidence_1212/` — архивные скриншоты и JSON по отдельным ID (14–16.12).",
        "",
        "Пароли и CSRF-токены в артефакты не включались (вычищены при копировании).",
        "",
    ]
    (QA / "summary.md").write_text("\n".join(lines), encoding="utf-8")

    # ----- index.json -----
    all_files = sorted(str(p.relative_to(QA)).replace("\\", "/")
                       for p in QA.rglob("*") if p.is_file())
    index = {
        "date": NOW, "stand": STAND,
        "counts": counts, "report_counts": rep_counts,
        "report_ids": len(report_ids), "not_in_report": not_in_report,
        "not_in_report_counts": not_counts, "not_in_report_blocked": not_blocked,
        "sections": sections,
        "registry_reconcile": {"M": {k: v for k, v in rec["M"].items() if k != "conflicts"},
                               "N": {k: v for k, v in rec["N"].items() if k != "conflicts"}},
        "files": all_files,
    }
    (QA / "index.json").write_text(json.dumps(index, ensure_ascii=False, indent=2),
                                   encoding="utf-8")
    write_docx(sections, counts, rep_counts, rec, not_in_report, not_counts, not_blocked)
    write_html(index)
    print(f"Готово: {QA} — файлов {len(all_files)+3}, evidence {nfiles}")
    print("COUNTS:", counts, "REPORT:", rep_counts)


# ---------- index.docx ----------
def write_docx(sections, counts, rep_counts, rec, not_in_report,
               not_counts=None, not_blocked=None):
    doc = Document()
    sec = doc.sections[0]
    sec.orientation = WD_ORIENT.LANDSCAPE
    sec.page_width, sec.page_height = Cm(29.7), Cm(21.0)
    for m in ("left_margin", "right_margin"):
        setattr(sec, m, Cm(1.0))
    sec.top_margin, sec.bottom_margin = Cm(1.0), Cm(1.0)
    st = doc.styles["Normal"]
    st.font.name = "Calibri"
    st.font.size = Pt(9)

    h = doc.add_heading("QA_21_12_26 — сверка с ответом разработчика от 17.12.2026", 1)
    p = doc.add_paragraph()
    r = p.add_run(f"Дата: {NOW}   |   Стенд: {STAND}\n"
                  "Источник истины: retest_automation/results/sweep_results.json "
                  f"(копия: 02_facts/sweep_results_21_12_26.json)")
    r.font.size = Pt(9)

    doc.add_heading("1. Итог", 2)
    t = doc.add_table(rows=1, cols=3)
    t.style = "Table Grid"
    hdr = t.rows[0].cells
    for i, x in enumerate(("Показатель", "Значение", "Комментарий")):
        _cell(hdr[i], x, 9, True)
        _shade(hdr[i])
    rows = [
        ("Всего дефектов / проверено", "245 / 245",
         f"PASS {counts.get('PASS', 0)} / FAIL {counts.get('FAIL', 0)} / "
         f"BLOCKED {counts.get('BLOCKED', 0)}"),
        ("Упомянуто в отчёте 17.12.2026", "80",
         f"PASS {rep_counts.get('PASS', 0)} / FAIL {rep_counts.get('FAIL', 0)} / "
         f"BLOCKED {rep_counts.get('BLOCKED', 0)}"),
        ("Не упомянуто в отчёте", str(len(not_in_report)),
         f"PASS {(not_counts or {}).get('PASS', 0)}, BLOCKED {(not_counts or {}).get('BLOCKED', 0)}"),
        ("«Исправлено» / «Не воспроизвелось»", "8 из 8 совпали",
         "#237, #242, #238, #244, #13, #113, #147, #143 → PASS"),
        ("«Не является багом»", "9 расхождений",
         "#4, #8, #14, #85, #169, #219, #221, #234, #243 → FAIL"),
        ("«Расхождения в результатах»", "2 FAIL + 5 BLOCKED",
         "#5, #198 → FAIL; #205, #206, #210, #211, #216 → BLOCKED (Android)"),
        ("«Замечания по вёрстке»", "17 PASS / 1 FAIL / 1 BLOCKED",
         "PASS: #12,#36,#40,#48,#59,#61,#67,#68,#70,#72,#73,#75,#86,#104,#115,"
         "#196,#202; FAIL: #11; BLOCKED: #197"),
        ("«Не подтверждено»", "1 PASS / 3 FAIL",
         "#56 → PASS; #24, #233, #241 → FAIL"),
        ("«Пропущено»", "1 PASS", "#229 → PASS"),
        ("«Отложено»", "4 FAIL", "#236, #239, #240, #245 → FAIL"),
        ("«Проверки не завершены»", "28 BLOCKED", "совпадает с нашим списком BLOCKED"),
        ("Реестр 15.12.26, M заказчика", f"{rec['M']['agree']} совп. / {rec['M']['conflict']} расх.",
         "подробно — 02_facts/registry_reconcile_21_12.json"),
        ("Реестр 15.12.26, N (QA 11.12)", f"{rec['N']['agree']} совп. / {rec['N']['conflict']} расх.",
         "подробно — 02_facts/registry_reconcile_21_12.json"),
    ]
    for a, b, c in rows:
        cs = t.add_row().cells
        _cell(cs[0], a, 8, True)
        _cell(cs[1], b, 8)
        _cell(cs[2], c, 8)
    _widths(t, [6.5, 4.0, 17.0])

    doc.add_heading("2. Методика перепроверки 18–21.12.2026", 2)
    for txt in [
        "Вёрстка: длинная строка без пробелов (110×«А»; город — «ЖелезногорскКрасноярскогокрая»×3) "
        "вставляется только в контентный элемент пользователя (название лота/ставки/отзыва, имя "
        "продавца/покупателя, город, описание, мета отзыва), без подмены служебных h1/h2/h3 и "
        "обёрток. Критерий FAIL: self-overflow без переноса/эллипсиса, выход за окно или контейнер, "
        "сдвиг/перекрытие кнопок, горизонтальный скролл документа. PASS: overflow-wrap:anywhere "
        "или text-overflow:ellipsis, кнопки/колонки на месте, скролла документа нет. BLOCKED: "
        "нужных данных/блока на стенде нет. Viewport: 375×812, 768×1024; для #196 — 812×375, "
        "667×375; чат дополнительно 1280×720, 1920×1080.",
        "Заголовки/HTTP: прямые HTTP-запросы к index.php, register.php, item.php?id=1, "
        "index.php?page=9999 и http://cu890693.tw1.ru/index.php (18.12.2026).",
        "Лимиты #205/#206/#210/#211/#216: набор с клавиатуры, проверка выделения/замены "
        "строки при достижении лимита (18.12.2026, Chromium).",
        "Секреты (пароли, CSRF-токены) в артефакты не включались и вычищены при копировании.",
    ]:
        pq = doc.add_paragraph(txt)
        pq.runs[0].font.size = Pt(8.5)

    doc.add_heading("3. Разделы отчёта 17.12.2026 → наш вердикт", 2)
    for sec in sections:
        hd = doc.add_heading(f"{sec['title']} ({len(sec['rows'])})", 3)
        tb = doc.add_table(rows=1, cols=6)
        tb.style = "Table Grid"
        hc = tb.rows[0].cells
        for i, x in enumerate(("ID", "Утверждение разработчика", "Наш вердикт",
                               "Наш факт", "Дата", "Доказательства (клик)")):
            _cell(hc[i], x, 8, True)
            _shade(hc[i])
        for row in sec["rows"]:
            cs = tb.add_row().cells
            _cell(cs[0], row["id"], 8, True)
            _cell(cs[1], row["claim"], 7.5)
            _cell(cs[2], row["verdict"], 8, True)
            _cell(cs[3], row["fact"][:900] + ("…" if len(row["fact"]) > 900 else ""), 7)
            _cell(cs[4], row["date"], 7)
            links = [(Path(p).name, p) for p in row["evidence"][:4]]
            if len(row["evidence"]) > 4:
                links.append((f"+{len(row['evidence']) - 4} файл(ов) в index.json",
                              "index.json"))
            _cell_links(cs[5], links, 7)
        _widths(tb, [1.0, 5.0, 1.6, 10.5, 1.4, 8.0])

    doc.add_heading(f"4. Остальные {len(not_in_report)} ID (не упомянуты в отчёте 17.12.2026)", 2)
    doc.add_paragraph(
        f"По текущему sweep: PASS {(not_counts or {}).get('PASS', 0)}, "
        f"BLOCKED {(not_counts or {}).get('BLOCKED', 0)} "
        f"({', '.join('#' + str(i) for i in (not_blocked or [])) or '—'} — полный "
        "регресс 21.12.2026: на стенде нет данных/условий сценария — активные "
        "аукционы завершены, форма возврата/диалог недоступны). Полные факты — в "
        "02_facts/sweep_results_21_12_26.json и index.json. Список: " +
        ", ".join(f"#{i}" for i in not_in_report) + ".")
    doc.add_heading("5. Сверка с реестром заказчика 15.12.26", 2)
    doc.add_paragraph(
        f"Колонка M: совпадений {rec['M']['agree']}, расхождений {rec['M']['conflict']} "
        f"(ID: {', '.join('#' + str(i) for i in rec['M']['conflict_ids']) or '—'}). "
        f"Пустых: {rec['M']['empty']}.")
    doc.add_paragraph(
        f"Колонка N (QA 11.12): совпадений {rec['N']['agree']}, расхождений "
        f"{rec['N']['conflict']} (ID: {', '.join('#' + str(i) for i in rec['N']['conflict_ids']) or '—'}). "
        f"Полные данные — 02_facts/registry_reconcile_21_12.json.")
    doc.add_heading("6. Состав папки", 2)
    for x in [
        "01_report_17_12/ — отчёт 17.12 (docx), извлечённый текст, карта разделов.",
        "02_facts/ — вердикты (sweep_results_21_12_26.json), JSON перепроверок 18–21.12, "
        "заголовки, сверка реестра, regression_coverage.csv.",
        "03_screenshots/ — текущие кадры (vera1221_*, recheck1218L_*, probe1221_chat_*) "
        "и архив 15–16.12 (archive_16_12/).",
        "04_http/ — headers_check_18.12.json и http_headers_summary.md.",
        "05_videos/ — видео и preview-кадры проверок #13, #147 и лимитов.",
        "06_evidence_1212/ — архивные скриншоты/JSON 14–16.12 по отдельным ID.",
        "index.json / index.html — те же данные с полными ссылками на все файлы.",
    ]:
        doc.add_paragraph(x, style="List Bullet")

    doc.save(QA / "index.docx")


# ---------- index.html ----------
def write_html(index):
    E = _esc
    parts = [
        "<!DOCTYPE html><html lang='ru'><head><meta charset='utf-8'>",
        "<meta name='viewport' content='width=device-width,initial-scale=1'>",
        "<title>QA_21_12_26 — сверка с отчётом 17.12.2026</title>",
        "<style>body{font-family:Segoe UI,Arial,sans-serif;margin:24px;color:#1a202c}"
        "h1{font-size:24px}h2{border-bottom:2px solid #2b6cb0;padding-bottom:4px;margin-top:32px}"
        "h3{margin:20px 0 8px}table{border-collapse:collapse;width:100%;font-size:12.5px;margin:8px 0 18px}"
        "th,td{border:1px solid #cbd5e0;padding:5px 7px;vertical-align:top;text-align:left}"
        "th{background:#edf2f7}tr:nth-child(even) td{background:#f8fafc}"
        ".PASS{color:#227a3f;font-weight:600}.FAIL{color:#b42318;font-weight:600}"
        ".BLOCKED{color:#8a5a00;font-weight:600}.muted{color:#64748b}"
        "a{color:#0563c1;text-decoration:none}a:hover{text-decoration:underline}"
        ".facts{font-size:11.5px;color:#334155;max-width:640px}"
        "</style></head><body>",
        "<h1>QA_21_12_26 — сверка с ответом разработчика от 17.12.2026</h1>",
        f"<p class='muted'>Дата: {E(index['date'])} · Стенд: {E(index['stand'])} · "
        "Источник истины: <a href='02_facts/sweep_results_21_12_26.json'>sweep_results_21_12_26.json</a></p>",
        "<h2>Итог</h2><table><tr><th>Показатель</th><th>Значение</th></tr>",
    ]
    c = index["counts"]
    rc = index["report_counts"]
    parts += [
        f"<tr><td>Всего / проверено</td><td>245 / 245 — PASS {c.get('PASS', 0)}, "
        f"FAIL {c.get('FAIL', 0)}, BLOCKED {c.get('BLOCKED', 0)}</td></tr>",
        f"<tr><td>В отчёте 17.12.2026</td><td>80 ID — PASS {rc.get('PASS', 0)}, "
        f"FAIL {rc.get('FAIL', 0)}, BLOCKED {rc.get('BLOCKED', 0)}</td></tr>",
        f"<tr><td>Не упомянуто в отчёте</td><td>{len(index['not_in_report'])} ID — PASS "
        f"{index.get('not_in_report_counts', {}).get('PASS', 0)}, BLOCKED "
        f"{index.get('not_in_report_counts', {}).get('BLOCKED', 0)}</td></tr>",
        "<tr><td>«Исправлено» / «Не воспроизвелось»</td><td>8 из 8 совпали → PASS</td></tr>",
        "<tr><td>«Не является багом»</td><td>9 расхождений → FAIL</td></tr>",
        "<tr><td>«Расхождения в результатах»</td><td>#5, #198 → FAIL; #205/#206/#210/#211/#216 → BLOCKED</td></tr>",
        "<tr><td>«Замечания по вёрстке»</td><td>17 PASS, #11 FAIL, #197 BLOCKED</td></tr>",
        "<tr><td>«Не подтверждено»</td><td>#56 PASS; #24, #233, #241 FAIL</td></tr>",
        "<tr><td>«Пропущено»</td><td>#229 PASS</td></tr>",
        "<tr><td>«Отложено»</td><td>#236, #239, #240, #245 FAIL</td></tr>",
        "<tr><td>«Проверки не завершены»</td><td>28 BLOCKED (совпадает с нашим списком)</td></tr>",
        "</table>",
    ]
    for sec in index["sections"]:
        parts.append(f"<h2>{E(sec['title'])} ({len(sec['rows'])})</h2>")
        parts.append("<table><tr><th>ID</th><th>Утверждение разработчика</th><th>Наш вердикт</th>"
                     "<th>Наш факт</th><th>Дата</th><th>Доказательства</th></tr>")
        for row in sec["rows"]:
            links = "<br>".join(
                f"<a href='{E(p)}'>{E(Path(p).name)}</a>" for p in row["evidence"])
            parts.append(
                f"<tr><td><b>{row['id']}</b></td><td>{E(row['claim'])}</td>"
                f"<td class='{E(row['verdict'])}'>{E(row['verdict'])}</td>"
                f"<td class='facts'>{E(row['fact'])}</td><td>{E(row['date'])}</td>"
                f"<td>{links}</td></tr>")
        parts.append("</table>")
    parts.append(f"<h2>Остальные {len(index['not_in_report'])} ID (не упомянуты в отчёте 17.12.2026)</h2>")
    parts.append(
        f"<p>По текущему sweep: PASS {index.get('not_in_report_counts', {}).get('PASS', 0)}, "
        f"BLOCKED {index.get('not_in_report_counts', {}).get('BLOCKED', 0)} ("
        + ", ".join("#" + str(i) for i in index.get("not_in_report_blocked", []))
        + ") — полный регресс 21.12.2026: нет данных/условий сценария. Список: "
        + ", ".join(f"#{i}" for i in index["not_in_report"]) + ".</p>")
    parts.append("<h2>Сверка с реестром заказчика 15.12.26</h2>")
    for col, label in (("M", "M — «Ретест» заказчика"), ("N", "N — «Ретест QA 11.12.2026»")):
        r = index["registry_reconcile"][col]
        parts.append(f"<p><b>{label}:</b> совпадений {r['agree']}, расхождений {r['conflict']}, "
                     f"пусто {r['empty']}; расхождения: " +
                     ", ".join(f"#{i}" for i in r["conflict_ids"]) + ".</p>")
    parts.append("<p><a href='02_facts/registry_reconcile_21_12.json'>Полная сверка (JSON)</a></p>")
    parts.append("<h2>Все файлы</h2><ul>")
    for f in index["files"]:
        parts.append(f"<li><a href='{E(f)}'>{E(f)}</a></li>")
    parts.append("</ul></body></html>")
    (QA / "index.html").write_text("\n".join(parts), encoding="utf-8")


if __name__ == "__main__":
    main()
