#!/usr/bin/env python3
"""Сборка папки доказательств QA_16_12_26.

Структура:
  QA_16_12_26/
    index.docx / index.html / index.json — утверждение отчёта -> вердикт -> файлы
    02_screenshots/         — скриншоты 15-16.12 с баннерами + facts/ + layout/
    03_videos/              — видео с баннерами + preview-кадры
    04_http/                — HTTP-доказательства
    05_evidence_1212/       — артефакты 14.12
    06_evidence_1212_deep/  — артефакты deep 14.12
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
QA = ROOT / "QA_16_12_26"
CLAIMS = RES / "evidence_claims_1512"
SWEEP = RES / "sweep_results.json"
NOW = "16.12.2026"
# Публикация: GitHub Pages (репозиторий SlavianYNX/QA_kroha_docs_public)
SITE_URL = "https://slavianynx.github.io/QA_kroha_docs_public/qa_16_12_26/"

CATEGORIES = [
    ("Исправлено в обновлении — нужен ретест",
     [242, 238, 244],
     ["(—) Разные лимиты email в форме и схеме базы (единый предел 254)"]),
    ("Не является багом (по отчёту)",
     [4, 8, 14, 85, 169, 219, 221, 234, 243], []),
    ("Не подтверждено по имеющимся материалам",
     [5, 13, 24, 233, 56, 113, 147, 198, 229, 241], []),
    ("Не подтверждено — 19 замечаний по вёрстке",
     [11, 12, 36, 40, 48, 59, 61, 67, 68, 70, 72, 73, 75, 86, 104, 115,
      196, 197, 202], []),
    ("Не подтверждено — выделение/замена текста при лимите (просили видео)",
     [205, 206, 210, 211, 216], []),
    ("Отложено и требует уточнения",
     [236, 237, 239, 240, 245], []),
    ("Проверки не завершены — 29 BLOCKED (по отчёту)",
     [7, 18, 27, 39, 43, 52, 54, 65, 95, 106, 125, 126, 133, 137, 138,
      143, 144, 148, 151, 170, 171, 172, 174, 181, 185, 190, 200, 201,
      225], []),
]

# доказательства по номерам (пути относительно QA_16_12_26)
EV = {
    242: ["02_screenshots/f242_headings.png", "02_screenshots/facts/f242_headings.json"],
    238: ["04_http/238_xcto_page.json", "04_http/238_xcto_404.json",
          "04_http/238_xcto_json.json", "02_screenshots/f238_244_headers.png"],
    244: ["04_http/244_policies.json", "04_http/244_policies.txt",
          "02_screenshots/f238_244_headers.png"],
    5: ["02_screenshots/n5_email_paste.png", "02_screenshots/n5_email_typed.png",
        "02_screenshots/facts/n5_email_typed.json",
        "05_evidence_1212/ev_05_field.png", "05_evidence_1212/ev_05_submit.png"],
    4: ["02_screenshots/b4_latin_name.png", "02_screenshots/facts/b4_latin_name.json"],
    8: ["02_screenshots/b8_city_manual.png", "02_screenshots/facts/b8_city_manual.json"],
    14: ["02_screenshots/b14_jfif.png", "02_screenshots/facts/b14_jfif.json",
         "06_evidence_1212_deep/ev14_catalog.png",
         "06_evidence_1212_deep/ev14_upload_form.png"],
    85: ["02_screenshots/b85_n229_catalog.png", "04_http/85_catalog_visible.json",
         "02_screenshots/facts/b85_n229_catalog.json"],
    169: ["02_screenshots/b169_moscow.png", "02_screenshots/facts/b169_moscow.json"],
    219: ["02_screenshots/b219_221_zeros.png", "02_screenshots/facts/b219_221_zeros.json"],
    221: ["02_screenshots/b219_221_zeros.png", "02_screenshots/facts/b219_221_zeros.json"],
    234: ["02_screenshots/b234_crop.png", "02_screenshots/facts/b234_crop.json",
          "06_evidence_1212_deep/ev234_crop.png"],
    243: ["02_screenshots/n243_page.png", "02_screenshots/b243_popup.png",
          "02_screenshots/facts/n243_page.json",
          "06_evidence_1212_deep/ev243c_register.png"],
    13: ["03_videos/v13_register.webm", "03_videos/preview_v13_register.png",
         "05_evidence_1212/p13_server_15.12.json",
         "05_evidence_1212/p13_server_15.12.html",
         "05_evidence_1212/ev_13_submit.png", "05_evidence_1212/ev_13_post.png",
         "06_evidence_1212_deep/ev13c_result.png"],
    24: ["02_screenshots/n24_reset.png", "02_screenshots/facts/n24_reset.json",
         "05_evidence_1212/ev_24_response.png", "05_evidence_1212/ev_24_error.png"],
    233: ["02_screenshots/n24_reset.png", "02_screenshots/facts/n24_reset.json"],
    56: ["06_evidence_1212_deep/ev56_loading.png",
         "06_evidence_1212_deep/ev56_form.png",
         "06_evidence_1212_deep/ev56_after.png",
         "06_evidence_1212_deep/log.json"],
    113: ["05_evidence_1212/ev_113_sold.png", "05_evidence_1212/ev_113_unavailable.png",
          "05_evidence_1212/ev_113.json",
          "06_evidence_1212_deep/ev113_catalog.png",
          "06_evidence_1212_deep/ev113_listing.png"],
    147: ["03_videos/v147_filter.webm", "03_videos/preview_v147_filter.png",
          "02_screenshots/n147_percent.png", "04_http/147_city_percent.json",
          "05_evidence_1212/ev_147_pct.png", "05_evidence_1212/ev_147_und.png"],
    198: ["02_screenshots/n198_avatar.png", "02_screenshots/facts/n198_avatar.json",
          "05_evidence_1212/ev_198_settings.png", "05_evidence_1212/ev_198_header.png",
          "06_evidence_1212_deep/ev198_settings.png"],
    229: ["02_screenshots/b85_n229_catalog.png", "05_evidence_1212/ev_229_search.png"],
    241: ["04_http/241_page9999.json", "04_http/241_page9999_head.html",
          "05_evidence_1212/ev_241_page9999.png",
          "06_evidence_1212_deep/ev241_page9999.png"],
    205: ["03_videos/v205_title.webm", "03_videos/preview_v205_title.png",
          "02_screenshots/facts/v205_title.json",
          "06_evidence_1212_deep/ev205c_name_limit.png"],
    206: ["03_videos/v206_size.webm", "03_videos/preview_v206_size.png",
          "02_screenshots/facts/v206_size.json"],
    210: ["03_videos/v210_desc.webm", "03_videos/preview_v210_desc.png",
          "02_screenshots/facts/v210_desc.json"],
    211: ["03_videos/v211_city.webm", "03_videos/preview_v211_city.png",
          "02_screenshots/facts/v211_city.json",
          "06_evidence_1212_deep/ev211_city_limit.png"],
    216: ["03_videos/v216_child.webm", "03_videos/preview_v216_child.png",
          "02_screenshots/facts/v216_child.json"],
    236: ["04_http/236_237_239_245_headers.json",
          "02_screenshots/f238_244_headers.png"],
    237: ["02_screenshots/d237_iframe.png", "04_http/iframe_demo.html",
          "04_http/236_237_239_245_headers.json",
          "05_evidence_1212/ev_237_iframe.png", "05_evidence_1212/host_237.html",
          "06_evidence_1212_deep/ev237_main.png"],
    239: ["04_http/236_237_239_245_headers.json", "04_http/240_http_no_redirect.json"],
    240: ["04_http/240_http_no_redirect.json"],
    245: ["04_http/236_237_239_245_headers.json"],
}
# email-лимиты («—» из отчёта) — ссылки на #5
EXTRA_EMAIL = ["02_screenshots/n5_email_paste.png", "02_screenshots/n5_email_typed.png"]

LAYOUT = [11, 12, 36, 40, 48, 59, 61, 67, 68, 70, 72, 73, 75, 86, 104,
          115, 196, 197, 202]

# Реестр заказчика 15.12.26: M — «Ретест» (заказчик), N — «Ретест QA 11.12.2026»
REGISTRY = ROOT / "Дефекты_Кроха_15_12_26.xlsx"
NSX = "{http://schemas.openxmlformats.org/spreadsheetml/2006/main}"


def load_registry():
    """XML-safe чтение реестра 15.12.26 -> {id: {'M':…, 'N':…, 'B':…}}."""
    import zipfile
    import xml.etree.ElementTree as ET
    if not REGISTRY.exists():
        return {}
    z = zipfile.ZipFile(REGISTRY)
    ss = []
    try:
        root = ET.fromstring(z.read("xl/sharedStrings.xml"))
        for si in root.findall(NSX + "si"):
            ss.append("".join(t.text or "" for t in si.iter(NSX + "t")))
    except KeyError:
        pass
    root = ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    items = {}
    for r in root.findall(".//" + NSX + "row"):
        cells = {}
        for c in r.findall(NSX + "c"):
            ref = re.match(r"([A-Z]+)", c.get("r")).group(1)
            t = c.get("t")
            v = c.find(NSX + "v")
            is_el = c.find(NSX + "is")
            if t == "s" and v is not None:
                val = ss[int(v.text)]
            elif t == "inlineStr" and is_el is not None:
                val = "".join(x.text or "" for x in is_el.iter(NSX + "t"))
            else:
                val = v.text if v is not None else ""
            cells[ref] = val
        a = str(cells.get("A", "")).strip()
        if a.isdigit():
            items[int(a)] = {
                "M": str(cells.get("M", "")).strip(),
                "N": str(cells.get("N", "")).strip(),
                "B": str(cells.get("B", "")).strip(),
            }
    return items


def n2verdict(text):
    t = (text or "").lower()
    if "не воспроизводится" in t:
        return "PASS"
    if "воспроизводится" in t:
        return "FAIL"
    if "не проверено" in t:
        return "BLOCKED"
    return "?"


def m2verdict(text):
    return {"PASSED": "PASS", "FAILED": "FAIL", "FAIL": "FAIL",
            "NOT APPLICABLE": "BLOCKED"}.get((text or "").upper(), "?")


# ---------- docx: кликабельные ссылки и таблицы ----------

BASE = ""   # непустой = абсолютные ссылки (публикация на Pages/хостинге)


def _u(path):
    """href для docx/html: локально — относительный ./..., при BASE — абсолютный."""
    if BASE:
        return BASE + path
    return "./" + path


def _hyperlink(paragraph, url, text, size=8):
    """Кликабельная ссылка в docx (открывается из файла)."""
    r_id = paragraph.part.relate_to(url, RT.HYPERLINK, is_external=True)
    h = OxmlElement("w:hyperlink")
    h.set(qn("r:id"), r_id)
    r = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "0563C1")
    rPr.append(color)
    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rPr.append(u)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(size * 2)))
    rPr.append(sz)
    r.append(rPr)
    t = OxmlElement("w:t")
    t.text = text
    t.set(qn("xml:space"), "preserve")
    r.append(t)
    h.append(r)
    paragraph._p.append(h)


def _cell(cell, text, size=8, bold=False):
    p = cell.paragraphs[0]
    p.clear()
    run = p.add_run(text)
    run.bold = bold
    run.font.size = Pt(size)


def _cell_links(cell, links, size=8):
    p = cell.paragraphs[0]
    p.clear()
    if not links:
        run = p.add_run("—")
        run.font.size = Pt(size)
        return
    for i, link in enumerate(links):
        para = p if i == 0 else cell.add_paragraph()
        _hyperlink(para, _u(link), link, size=size)


def _widths(table, widths_cm):
    table.autofit = False
    for row in table.rows:
        for cell, w in zip(row.cells, widths_cm):
            cell.width = Cm(w)


def write_docx(path, rows, summary, reg_n, reg_m, n_diff, m_diff,
               n_reg, n_sweep, missing_reg, extra_reg):
    doc = Document()
    sec = doc.sections[0]
    sec.orientation = WD_ORIENT.LANDSCAPE
    sec.page_width, sec.page_height = Cm(29.7), Cm(21.0)
    sec.left_margin = sec.right_margin = Cm(1.2)
    sec.top_margin = sec.bottom_margin = Cm(1.2)
    style = doc.styles["Normal"]
    style.font.name = "Calibri"
    style.font.size = Pt(10)

    doc.add_heading(
        "QA_16_12_26 — доказательства по отчёту "
        "market-tester-report-2026-12-12", level=0)
    doc.add_paragraph(
        "Собрано: %s. Стенд: https://cu890693.tw1.ru/index.php. "
        "Источник вердиктов: retest_automation/results/sweep_results.json. "
        "Статусы заказчика и QA — из реестра %s (колонки M и N)."
        % (NOW, REGISTRY.name))
    p = doc.add_paragraph()
    run = p.add_run(
        "Итог ретеста: %d PASS / %d FAIL / %d BLOCKED (всего %d)."
        % (summary.get("PASS", 0), summary.get("FAIL", 0),
           summary.get("BLOCKED", 0), n_sweep))
    run.bold = True

    p = doc.add_paragraph()
    p.add_run("Состав папки: ")
    for folder, note in [
            ("02_screenshots/", "кадры с подробными баннерами (№, факт, дата)"),
            ("02_screenshots/facts/", "JSON-факты замеров"),
            ("03_videos/", "записи с баннерами + preview-кадры"),
            ("04_http/", "HTTP-доказательства"),
            ("05_evidence_1212/", "артефакты 14.12"),
            ("06_evidence_1212_deep/", "артефакты deep 14.12")]:
        _hyperlink(p, _u(folder), folder, size=10)
        p.add_run(" — %s; " % note)

    p = doc.add_paragraph()
    p.add_run("Онлайн-версия: ")
    _hyperlink(p, SITE_URL, SITE_URL, size=10)

    doc.add_heading("Сверка с реестром 15.12.26", level=1)
    tbl = doc.add_table(rows=4, cols=5)
    tbl.style = "Table Grid"
    head = ["Источник", "PASS", "FAIL", "BLOCKED", "Пусто/прочее"]
    data = [
        ["Наш ретест (sweep, 16.12)",
         str(summary.get("PASS", 0)), str(summary.get("FAIL", 0)),
         str(summary.get("BLOCKED", 0)), "0"],
        ["Реестр, колонка N «Ретест QA»",
         str(reg_n.get("PASS", 0)), str(reg_n.get("FAIL", 0)),
         str(reg_n.get("BLOCKED", 0)), str(reg_n.get("?", 0))],
        ["Реестр, колонка M «Ретест» (заказчик)",
         str(reg_m.get("PASS", 0)), str(reg_m.get("FAIL", 0)),
         str(reg_m.get("BLOCKED", 0)), str(reg_m.get("?", 0))],
    ]
    for j, htxt in enumerate(head):
        _cell(tbl.rows[0].cells[j], htxt, bold=True)
    for i, row in enumerate(data, start=1):
        for j, val in enumerate(row):
            _cell(tbl.rows[i].cells[j], val)
    _widths(tbl, [9.0, 3.5, 3.5, 4.0, 4.5])

    n_diff_txt = "; ".join(
        "#%d: N «%s» vs sweep %s" % (d["id"], d["n"], d["sweep"])
        for d in n_diff) or "нет"
    doc.add_paragraph(
        "• N ↔ sweep: расхождений %d — %s. Колонка N заполнена нашими "
        "формулировками (правки 15.12 внесены владельцем: #13, #113, #147, "
        "#238, #242 — с заглавной «Воспроизводится»; #244 в реестр не "
        "попал). Единственное расхождение — #143: мы закрыли его "
        "перепроверкой 15.12 позже сохранения реестра."
        % (len(n_diff), n_diff_txt))
    p = doc.add_paragraph()
    p.add_run(
        "• M ↔ sweep: расхождений %d (полный список — " % len(m_diff))
    _hyperlink(p, _u("index.json"), "index.json", size=10)
    p.add_run(
        ", registry_vs_sweep.m_diff); основные группы: заказчик ставит "
        "PASSED по нашим BLOCKED-сценариям (нет данных/механики) и FAILED "
        "по нашим PASS (закрытые при ретесте).")
    doc.add_paragraph(
        "• В реестре %d ID, в sweep — %d; отсутствуют в реестре: %s; "
        "лишние в реестре: %s."
        % (n_reg, n_sweep,
           ", ".join("#%d" % i for i in missing_reg) or "нет",
           ", ".join("#%d" % i for i in extra_reg) or "нет"))
    doc.add_paragraph(
        "• Колонки M/N в таблицах ниже: M — статус заказчика, "
        "N — статус QA из реестра; ⚠ — расхождение со sweep.")

    col_w = [1.0, 1.7, 2.3, 3.8, 4.0, 7.3, 7.2]
    for cat in rows:
        doc.add_heading(cat["category"], level=1)
        tbl = doc.add_table(rows=1 + len(cat["items"]), cols=7)
        tbl.style = "Table Grid"
        for j, htxt in enumerate(
                ["№", "Вердикт", "Реестр M", "Реестр N",
                 "Утверждение отчёта", "Факт ретеста", "Доказательства"]):
            _cell(tbl.rows[0].cells[j], htxt, bold=True)
        for i, it in enumerate(cat["items"], start=1):
            cells = tbl.rows[i].cells
            num = str(it["id"]) if it["id"] else "—"
            sv = it["verdict"] or "—"
            rm = (it.get("reg_m") or "—")
            rn = (it.get("reg_n") or "—")
            flag_m = "⚠ " if it["id"] and m2verdict(rm) != sv else ""
            flag_n = "⚠ " if it["id"] and n2verdict(rn) != sv else ""
            fact = (it["fact"].replace("\n", " ") or "—")[:300]
            _cell(cells[0], num)
            _cell(cells[1], sv, bold=True)
            _cell(cells[2], flag_m + rm)
            _cell(cells[3], flag_n + rn)
            _cell(cells[4], it["report_claim"])
            _cell(cells[5], fact)
            _cell_links(cells[6], it["evidence"])
        _widths(tbl, col_w)

    doc.save(str(path))


def _esc(s):
    return (str(s).replace("&", "&amp;").replace("<", "&lt;")
            .replace(">", "&gt;").replace('"', "&quot;"))


def write_html(path, rows, summary, reg_n, reg_m, n_diff, m_diff,
               n_reg, n_sweep, missing_reg, extra_reg):
    """index.html — те же данные, что и в index.docx; относительные ссылки
    работают в любом браузере при открытии файла из папки QA_16_12_26."""
    def links(ev):
        if not ev:
            return "—"
        return "<br>".join(
            '<a href="%s">%s</a>' % (_esc(_u(e)), _esc(e)) for e in ev)

    p = ["<!DOCTYPE html>", '<html lang="ru"><head><meta charset="utf-8">',
         "<title>QA_16_12_26 — доказательства по отчёту "
         "market-tester-report-2026-12-12</title>",
         "<style>",
         "body{font-family:Calibri,Arial,sans-serif;margin:24px;"
         "font-size:14px}",
         "table{border-collapse:collapse;width:100%;margin:8px 0 24px}",
         "th,td{border:1px solid #999;padding:5px 7px;vertical-align:top;"
         "font-size:13px}",
         "th{background:#eee}h1{font-size:22px}h2{font-size:17px;"
         "margin-top:28px}",
         "a{color:#0563c1}.warn{color:#b00;font-weight:bold}",
         ".f{font-weight:bold}</style></head><body>"]
    p.append("<h1>QA_16_12_26 — доказательства по отчёту "
             "market-tester-report-2026-12-12</h1>")
    p.append("<p>Собрано: %s. Стенд: https://cu890693.tw1.ru/index.php. "
             "Источник вердиктов: <code>retest_automation/results/"
             "sweep_results.json</code>. Статусы заказчика и QA — из "
             "реестра <code>%s</code> (колонки M и N).</p>"
             % (NOW, _esc(REGISTRY.name)))
    p.append('<p class="f">Итог ретеста: %d PASS / %d FAIL / %d BLOCKED '
             "(всего %d).</p>"
             % (summary.get("PASS", 0), summary.get("FAIL", 0),
                summary.get("BLOCKED", 0), n_sweep))
    p.append("<p><b>Состав папки:</b> " + " | ".join(
        '<a href="%s">%s/</a> — %s' % (_esc(_u(f + "/")), f, note)
        for f, note in [
            ("02_screenshots", "кадры с подробными баннерами (№, факт, "
                               "дата)"),
            ("02_screenshots/facts", "JSON-факты замеров"),
            ("03_videos", "записи с баннерами + preview-кадры"),
            ("04_http", "HTTP-доказательства"),
            ("05_evidence_1212", "артефакты 14.12"),
            ("06_evidence_1212_deep", "артефакты deep 14.12")]) + "</p>")
    p.append("<p><b>Онлайн-версия:</b> <a href=\"%s\">%s</a></p>"
             % (_esc(SITE_URL), _esc(SITE_URL)))

    p.append("<h2>Сверка с реестром 15.12.26</h2>")
    p.append("<table><tr><th>Источник</th><th>PASS</th><th>FAIL</th>"
             "<th>BLOCKED</th><th>Пусто/прочее</th></tr>")
    for label, d in [("Наш ретест (sweep, 16.12)", summary),
                     ("Реестр, колонка N «Ретест QA»", reg_n),
                     ("Реестр, колонка M «Ретест» (заказчик)", reg_m)]:
        p.append("<tr><td>%s</td><td>%d</td><td>%d</td><td>%d</td>"
                 "<td>%d</td></tr>"
                 % (_esc(label), d.get("PASS", 0), d.get("FAIL", 0),
                    d.get("BLOCKED", 0), d.get("?", 0)))
    p.append("</table>")
    n_diff_txt = "; ".join("#%d: N «%s» vs sweep %s"
                           % (d["id"], _esc(d["n"]), _esc(d["sweep"]))
                           for d in n_diff) or "нет"
    p.append("<ul>"
             "<li><b>N ↔ sweep:</b> расхождений %d — %s. Колонка N заполнена "
             "нашими формулировками (правки 15.12 внесены владельцем: #13, "
             "#113, #147, #238, #242 — с заглавной «Воспроизводится»; #244 в "
             "реестр не попал). Единственное расхождение — #143: мы закрыли "
             "его перепроверкой 15.12 позже сохранения реестра.</li>"
             "<li><b>M ↔ sweep:</b> расхождений %d (полный список — "
             '<a href="%s">index.json</a>, registry_vs_sweep.m_diff);'
             " основные группы: заказчик ставит PASSED по нашим "
             "BLOCKED-сценариям (нет данных/механики) и FAILED по нашим PASS "
             "(закрытые при ретесте).</li>"
             "<li>В реестре %d ID, в sweep — %d; отсутствуют в реестре: %s; "
             "лишние в реестре: %s.</li>"
             "<li>Колонки M/N в таблицах ниже: M — статус заказчика, "
             "N — статус QA из реестра; <span class=\"warn\">⚠</span> — "
             "расхождение со sweep.</li></ul>"
             % (len(n_diff), n_diff_txt, len(m_diff),
                _esc(_u("index.json")), n_reg, n_sweep,
                ", ".join("#%d" % i for i in missing_reg) or "нет",
                ", ".join("#%d" % i for i in extra_reg) or "нет"))

    for cat in rows:
        p.append("<h2>%s</h2>" % _esc(cat["category"]))
        p.append("<table><tr><th>№</th><th>Вердикт</th><th>Реестр M</th>"
                 "<th>Реестр N</th><th>Утверждение отчёта</th>"
                 "<th>Факт ретеста</th><th>Доказательства</th></tr>")
        for it in cat["items"]:
            num = str(it["id"]) if it["id"] else "—"
            sv_raw = it["verdict"] or "—"
            sv = _esc(sv_raw)
            rm = _esc(it.get("reg_m") or "—")
            rn = _esc(it.get("reg_n") or "—")
            flag_m = ('<span class="warn">⚠</span> '
                      if it["id"] and m2verdict(it.get("reg_m")) != sv_raw
                      else "")
            flag_n = ('<span class="warn">⚠</span> '
                      if it["id"] and n2verdict(it.get("reg_n")) != sv_raw
                      else "")
            fact = _esc((it["fact"].replace("\n", " ") or "—")[:400])
            p.append("<tr><td>%s</td><td class=\"f\">%s</td><td>%s%s</td>"
                     "<td>%s%s</td><td>%s</td><td>%s</td><td>%s</td></tr>"
                     % (_esc(num), sv, flag_m, rm, flag_n, rn,
                        _esc(it["report_claim"]), fact, links(it["evidence"])))
        p.append("</table>")
    p.append("</body></html>")
    path.write_text("\n".join(p), encoding="utf-8")


def copy(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def main():
    import argparse
    global BASE
    ap = argparse.ArgumentParser(description="Сборка папки доказательств")
    ap.add_argument("--site-dir", default="",
                    help="копия папки для публикации (индекс с абсолютными "
                         "ссылками)")
    ap.add_argument("--base-url", default="",
                    help="базовый https-адрес публикации, "
                         "напр. https://user.github.io/repo/qa_16_12_26/")
    args = ap.parse_args()

    if QA.exists():
        for i in range(5):
            try:
                shutil.rmtree(QA)
                break
            except PermissionError:
                import time
                time.sleep(2)
        else:
            raise SystemExit("не удалось удалить %s (файл занят)" % QA)
    for d in ("02_screenshots/facts", "03_videos",
              "04_http", "05_evidence_1212", "06_evidence_1212_deep"):
        (QA / d).mkdir(parents=True, exist_ok=True)

    # 02_screenshots — кадры и JSON-факты 15-16.12
    for f in sorted((CLAIMS / "shots").glob("*.png")):
        copy(f, QA / "02_screenshots" / f.name)
    for f in sorted(CLAIMS.glob("*.json")):
        if f.name != "videos.json":
            copy(f, QA / "02_screenshots" / "facts" / f.name)

    # 03_videos — только записи с баннерами + превью
    for f in sorted((CLAIMS / "videos").glob("v*.webm")):
        copy(f, QA / "03_videos" / f.name)
    for f in sorted((CLAIMS / "videos").glob("preview_*.png")):
        copy(f, QA / "03_videos" / f.name)
    # демо-страница #237 рядом с http
    # 04_http
    for f in sorted((CLAIMS / "http").iterdir()):
        copy(f, QA / "04_http" / f.name)
    iframe = CLAIMS / "iframe_demo.html"
    if iframe.exists():
        copy(iframe, QA / "04_http" / "iframe_demo.html")

    # 05/06 — ранние папки целиком
    for f in sorted((RES / "evidence_1212").rglob("*")):
        if f.is_file():
            copy(f, QA / "05_evidence_1212" / f.relative_to(RES / "evidence_1212"))
    for f in sorted((RES / "evidence_1212_deep").rglob("*")):
        if f.is_file():
            copy(f, QA / "06_evidence_1212_deep" /
                 f.relative_to(RES / "evidence_1212_deep"))

    # скриншоты из поля shot всех дефектов (для index — fallback доказательств)
    sweep = {int(k): v for k, v in json.loads(SWEEP.read_text("utf-8")).items()}
    layout_shots = {}
    for i, r in sweep.items():
        for n in re.findall(r"[\w\-]+\.png", str(r.get("shot", ""))):
            src = RES / "sweep" / n
            if src.exists():
                copy(src, QA / "02_screenshots" / "layout" / n)
                if i in LAYOUT:
                    layout_shots.setdefault(i, []).append(
                        "02_screenshots/layout/" + n)

    # ---------- index.json / index.docx ----------
    reg = load_registry()
    rows = []
    for title, ids, notes in CATEGORIES:
        cat = {"category": title, "items": []}
        for i in ids:
            r = sweep.get(i, {})
            ev = list(EV.get(i, []))
            if i in LAYOUT:
                ev += layout_shots.get(i, [])
            if not ev:
                # fallback: скриншоты из поля shot источника истины
                ev = ["02_screenshots/layout/" + n for n in
                      re.findall(r"[\w\-]+\.png", str(r.get("shot", "")))]
            ev = [e for e in ev if (QA / e).exists()]
            rg = reg.get(i, {})
            cat["items"].append({
                "id": i,
                "verdict": r.get("verdict", "?"),
                "fact": str(r.get("fact", ""))[:400],
                "report_claim": title,
                "evidence": ev,
                "reg_m": rg.get("M", "<нет в реестре>"),
                "reg_n": rg.get("N", "<нет в реестре>"),
            })
        for n in notes:
            cat["items"].append({
                "id": None, "verdict": None, "fact": "",
                "report_claim": n, "evidence": list(EXTRA_EMAIL),
            })
        rows.append(cat)

    summary = {}
    for k, v in sweep.items():
        summary[v["verdict"]] = summary.get(v["verdict"], 0) + 1

    # сверка с реестром заказчика 15.12.26
    reg_m = {}
    reg_n = {}
    for i, v in reg.items():
        reg_m[m2verdict(v["M"])] = reg_m.get(m2verdict(v["M"]), 0) + 1
        reg_n[n2verdict(v["N"])] = reg_n.get(n2verdict(v["N"]), 0) + 1
    n_diff, m_diff = [], []
    for i in sorted(reg):
        sv = sweep.get(i, {}).get("verdict", "<нет в sweep>")
        if n2verdict(reg[i]["N"]) != sv:
            n_diff.append({"id": i, "n": reg[i]["N"], "sweep": sv})
        if m2verdict(reg[i]["M"]) != sv:
            m_diff.append({"id": i, "m": reg[i]["M"] or "(пусто)",
                           "sweep": sv})
    missing_reg = sorted(set(int(k) for k in sweep) - set(reg))
    extra_reg = sorted(set(reg) - set(int(k) for k in sweep))

    out = {"built_at": NOW, "source": str(SWEEP),
           "registry": str(REGISTRY),
           "totals": summary,
           "registry_totals": {"M": reg_m, "N": reg_n},
           "registry_vs_sweep": {
               "n_diff": n_diff, "m_diff_count": len(m_diff),
               "m_diff": m_diff,
               "ids_missing_in_registry": missing_reg,
               "ids_extra_in_registry": extra_reg},
           "categories": rows}
    (QA / "index.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    write_docx(QA / "index.docx", rows, summary, reg_n, reg_m,
               n_diff, m_diff, len(reg), len(sweep),
               missing_reg, extra_reg)
    write_html(QA / "index.html", rows, summary, reg_n, reg_m,
               n_diff, m_diff, len(reg), len(sweep),
               missing_reg, extra_reg)

    # режим публикации: копия папки + индекс с абсолютными https-ссылками
    if args.site_dir:
        if not args.base_url:
            raise SystemExit("--site-dir требует --base-url https://...")
        target = Path(args.site_dir)
        target.mkdir(parents=True, exist_ok=True)
        shutil.copytree(QA, target, dirs_exist_ok=True)
        BASE = args.base_url
        try:
            write_docx(target / "index.docx", rows, summary, reg_n, reg_m,
                       n_diff, m_diff, len(reg), len(sweep),
                       missing_reg, extra_reg)
            write_html(target / "index.html", rows, summary, reg_n, reg_m,
                       n_diff, m_diff, len(reg), len(sweep),
                       missing_reg, extra_reg)
        finally:
            BASE = ""
        print("сайт: %s (base %s)" % (target, args.base_url))

    n_files = sum(1 for f in QA.rglob("*") if f.is_file())
    size = sum(f.stat().st_size for f in QA.rglob("*") if f.is_file())
    print("папка: %s" % QA)
    print("файлов: %d, объём: %.1f МБ" % (n_files, size / 1024 / 1024))
    print("итог sweep: %s" % summary)
    missing = [e for cat in rows for it in cat["items"]
               for e in it["evidence"] if not (QA / e).exists()]
    if missing:
        print("НЕ НАЙДЕНО:", missing)


if __name__ == "__main__":
    main()
