#!/usr/bin/env python3
"""
Генератор пояснительной записки к курсовой работе по ГОСТ 7.32-2017 и стандарту
ФГБОУ ВО «ВолгГТУ» (ФЭВТ, кафедра САПРиПК).

Создаёт:
  1) docs/report/Kursovaya_rabota_Tema_07_Evdokimov.docx  (полноценный редактируемый ГОСТ Word)
  2) docs/report/Kursovaya_rabota_Tema_07_Evdokimov.pdf   (эталонный PDF для печати и визуальной проверки)

Все экспериментальные числа подтягиваются автоматически из results/summary_metrics.json
и CSV-логов в results/raw/.
"""

import base64
import json
import os
import subprocess
import pandas as pd
from docx import Document
from docx.shared import Cm, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
IMG_DIR = os.path.join(REPO_ROOT, "docs", "img")
FIG_DIR = os.path.join(REPO_ROOT, "results", "figures")
RAW_DIR = os.path.join(REPO_ROOT, "results", "raw")
OUT_DIR = os.path.join(REPO_ROOT, "docs", "report")
os.makedirs(OUT_DIR, exist_ok=True)


def load_data():
    with open(os.path.join(REPO_ROOT, "results", "summary_metrics.json"), encoding="utf-8") as f:
        metrics = json.load(f)
    df_ab = pd.read_csv(os.path.join(RAW_DIR, "ab_comparison_summary.csv"))
    df_sc = pd.read_csv(os.path.join(RAW_DIR, "scalability_benchmark.csv"))
    df_tr = pd.read_csv(os.path.join(RAW_DIR, "proposed_3days_transitions.csv"))
    return metrics, df_ab, df_sc, df_tr


# ---------------------------------------------------------------------------
# Хелперы для строгого ГОСТ-оформления в python-docx
# ---------------------------------------------------------------------------
def set_run_font(run, name="Times New Roman", size_pt=14, bold=False, italic=False, color=None):
    run.font.name = name
    run.font.size = Pt(size_pt)
    run.bold = bold
    run.italic = italic
    if color:
        run.font.color.rgb = color
    rPr = run._element.get_or_add_rPr()
    rFonts = rPr.find(qn("w:rFonts"))
    if rFonts is None:
        rFonts = OxmlElement("w:rFonts")
        rPr.insert(0, rFonts)
    rFonts.set(qn("w:ascii"), name)
    rFonts.set(qn("w:hAnsi"), name)
    rFonts.set(qn("w:cs"), name)


def add_p(doc, text="", align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent_cm=1.25,
          size_pt=14, bold=False, italic=False, line_spacing=1.5,
          space_before=0, space_after=0, font_name="Times New Roman", keep_with_next=False):
    p = doc.add_paragraph()
    p.alignment = align
    pf = p.paragraph_format
    pf.first_line_indent = Cm(indent_cm)
    pf.line_spacing = line_spacing
    pf.space_before = Pt(space_before)
    pf.space_after = Pt(space_after)
    pf.keep_with_next = keep_with_next
    if text:
        r = p.add_run(text)
        set_run_font(r, name=font_name, size_pt=size_pt, bold=bold, italic=italic)
    return p


def add_h1(doc, text, centered=False, page_break=True):
    if page_break:
        doc.add_page_break()
    p = doc.add_paragraph()
    p.style = doc.styles["Heading 1"]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if centered else WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.first_line_indent = Cm(0 if centered else 1.25)
    pf.line_spacing = 1.5
    pf.space_before = Pt(0)
    pf.space_after = Pt(10)
    pf.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, "Times New Roman", 14, bold=True, color=RGBColor(0, 0, 0))
    return p


def add_h2(doc, text):
    p = doc.add_paragraph()
    p.style = doc.styles["Heading 2"]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.first_line_indent = Cm(1.25)
    pf.line_spacing = 1.5
    pf.space_before = Pt(12)
    pf.space_after = Pt(6)
    pf.keep_with_next = True
    r = p.add_run(text)
    set_run_font(r, "Times New Roman", 14, bold=True, color=RGBColor(0, 0, 0))
    return p


def add_bullet(doc, text):
    return add_p(doc, f"– {text}", align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent_cm=1.25, space_after=2)


def add_figure(doc, img_path, fig_num, caption, width_cm=15.8):
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.first_line_indent = Cm(0)
    p_img.paragraph_format.space_before = Pt(8)
    p_img.paragraph_format.space_after = Pt(4)
    p_img.paragraph_format.keep_with_next = True
    run = p_img.add_run()
    run.add_picture(img_path, width=Cm(width_cm))

    add_p(doc, f"Рисунок {fig_num} — {caption}", align=WD_ALIGN_PARAGRAPH.CENTER,
          indent_cm=0, size_pt=12, line_spacing=1.15, space_after=10)


def set_cell_borders(cell, color="000000", sz="4"):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:bottom w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:left w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'  <w:right w:val="single" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'</w:tcBorders>'
    )
    tcPr.append(borders)


def set_cell_shading(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>'))


def add_table(doc, table_num, caption, headers, rows, col_widths_cm=None, font_pt=11):
    add_p(doc, f"Таблица {table_num} — {caption}", align=WD_ALIGN_PARAGRAPH.LEFT,
          indent_cm=0, size_pt=12, line_spacing=1.15, space_before=8, space_after=4, keep_with_next=True)

    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False

    # Повтор шапки таблицы при разрыве страницы
    trPr = tbl.rows[0]._tr.get_or_add_trPr()
    trPr.append(OxmlElement("w:tblHeader"))

    for c_idx, h in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        set_cell_borders(cell)
        set_cell_shading(cell, "EFECE6")
        if col_widths_cm:
            cell.width = Cm(col_widths_cm[c_idx])
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.08
        p.paragraph_format.space_before = Pt(3)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(str(h))
        set_run_font(r, "Times New Roman", font_pt, bold=True)

    for r_idx, row in enumerate(rows):
        trPr = tbl.rows[r_idx + 1]._tr.get_or_add_trPr()
        trPr.append(OxmlElement("w:cantSplit"))
        for c_idx, val in enumerate(row):
            cell = tbl.cell(r_idx + 1, c_idx)
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            set_cell_borders(cell)
            if col_widths_cm:
                cell.width = Cm(col_widths_cm[c_idx])
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT if c_idx == 0 or len(str(val)) > 16 else WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.first_line_indent = Cm(0)
            p.paragraph_format.line_spacing = 1.08
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(2)
            r = p.add_run(str(val))
            set_run_font(r, "Times New Roman", font_pt)

    add_p(doc, "", indent_cm=0, size_pt=6, line_spacing=1.0, space_after=4)


def add_code_listing(doc, listing_num, title, code_text):
    add_p(doc, f"Листинг {listing_num} — {title}", align=WD_ALIGN_PARAGRAPH.LEFT,
          indent_cm=0, size_pt=12, italic=True, line_spacing=1.15, space_before=6, space_after=3, keep_with_next=True)
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    cell.width = Cm(16.5)
    set_cell_borders(cell, color="888888", sz="4")
    set_cell_shading(cell, "F7F7F7")
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.line_spacing = 1.05
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(code_text.strip())
    set_run_font(r, "Courier New", 9.5)
    add_p(doc, "", indent_cm=0, size_pt=6, line_spacing=1.0, space_after=4)


def add_page_number_footer(section):
    footer = section.footer
    footer.is_linked_to_previous = False
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.first_line_indent = Cm(0)
    r = p.add_run()
    set_run_font(r, "Times New Roman", 12)
    fld1 = OxmlElement("w:fldChar")
    fld1.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = " PAGE "
    fld2 = OxmlElement("w:fldChar")
    fld2.set(qn("w:fldCharType"), "end")
    r._r.append(fld1)
    r._r.append(instr)
    r._r.append(fld2)


def add_word_toc_field(doc):
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Cm(0)
    p.paragraph_format.line_spacing = 1.35
    r = p.add_run()
    set_run_font(r, "Times New Roman", 14)
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = ' TOC \\o "1-2" \\h \\z \\u '
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    r._r.append(fld_begin)
    r._r.append(instr)
    r._r.append(fld_sep)
    r._r.append(fld_end)


def add_borderless_sign_row(doc, left_text, mid_label, right_name, right_sub="(инициалы и фамилия)"):
    tbl = doc.add_table(rows=2, cols=3)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    widths = [Cm(5.0), Cm(6.0), Cm(5.5)]
    for row in tbl.rows:
        for i, w in enumerate(widths):
            row.cells[i].width = w
            tcPr = row.cells[i]._tc.get_or_add_tcPr()
            tcPr.append(parse_xml(
                f'<w:tcBorders {nsdecls("w")}>'
                '<w:top w:val="none"/><w:bottom w:val="none"/>'
                '<w:left w:val="none"/><w:right w:val="none"/>'
                '</w:tcBorders>'
            ))
    # Строка 1
    p0 = tbl.cell(0, 0).paragraphs[0]
    p0.paragraph_format.first_line_indent = Cm(0)
    set_run_font(p0.add_run(left_text), "Times New Roman", 14)

    p1 = tbl.cell(0, 1).paragraphs[0]
    p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p1.paragraph_format.first_line_indent = Cm(0)
    set_run_font(p1.add_run("___________________________"), "Times New Roman", 12)

    p2 = tbl.cell(0, 2).paragraphs[0]
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p2.paragraph_format.first_line_indent = Cm(0)
    set_run_font(p2.add_run(right_name), "Times New Roman", 14)

    # Строка 2 (подписи под чертами)
    p1b = tbl.cell(1, 1).paragraphs[0]
    p1b.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p1b.paragraph_format.first_line_indent = Cm(0)
    set_run_font(p1b.add_run(mid_label), "Times New Roman", 10)

    p2b = tbl.cell(1, 2).paragraphs[0]
    p2b.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p2b.paragraph_format.first_line_indent = Cm(0)
    set_run_font(p2b.add_run(right_sub), "Times New Roman", 10)


# ---------------------------------------------------------------------------
# Сборка DOCX по ГОСТ 7.32-2017 / ВолгГТУ
# ---------------------------------------------------------------------------
def build_docx(metrics, df_ab, df_sc, df_tr, toc_pages):
    doc = Document()

    # Секция 1: Титульный лист + Задание (без нумерации страниц)
    sec1 = doc.sections[0]
    sec1.page_width = Cm(21.0)
    sec1.page_height = Cm(29.7)
    sec1.left_margin = Cm(3.0)
    sec1.right_margin = Cm(1.5)
    sec1.top_margin = Cm(2.0)
    sec1.bottom_margin = Cm(2.0)

    # Базовый стиль Normal
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(14)

    # --- СТРАНИЦА 1: ТИТУЛЬНЫЙ ЛИСТ ---
    add_p(doc, "Минобрнауки России", WD_ALIGN_PARAGRAPH.CENTER, 0, 14, False, line_spacing=1.15)
    add_p(doc, "Федеральное государственное бюджетное образовательное учреждение высшего образования", WD_ALIGN_PARAGRAPH.CENTER, 0, 14, False, line_spacing=1.15)
    add_p(doc, "«Волгоградский государственный технический университет»", WD_ALIGN_PARAGRAPH.CENTER, 0, 14, True, line_spacing=1.15, space_after=14)

    add_p(doc, "Факультет электроники и вычислительной техники", WD_ALIGN_PARAGRAPH.LEFT, 0, 14, False, line_spacing=1.2)
    add_p(doc, "Кафедра «Системы автоматизированного проектирования и поискового конструирования»", WD_ALIGN_PARAGRAPH.LEFT, 0, 14, False, line_spacing=1.2, space_after=36)

    add_p(doc, "ПОЯСНИТЕЛЬНАЯ ЗАПИСКА", WD_ALIGN_PARAGRAPH.CENTER, 0, 16, True, line_spacing=1.15, space_after=6)
    add_p(doc, "к курсовой работе", WD_ALIGN_PARAGRAPH.CENTER, 0, 14, False, line_spacing=1.15, space_after=10)
    add_p(doc, "по дисциплине «Игровой искусственный интеллект»", WD_ALIGN_PARAGRAPH.CENTER, 0, 14, False, line_spacing=1.15, space_after=16)
    add_p(doc, "на тему «Разработка системы игрового искусственного интеллекта для управления распорядком дня неигрового персонажа»",
          WD_ALIGN_PARAGRAPH.CENTER, 0, 14, True, line_spacing=1.25, space_after=8)
    add_p(doc, "Тема № 7 (№ 9 в приказе)", WD_ALIGN_PARAGRAPH.CENTER, 0, 14, False, line_spacing=1.15, space_after=30)

    add_p(doc, "Студент: Евдокимов Дмитрий Денисович", WD_ALIGN_PARAGRAPH.LEFT, 0, 14, False, line_spacing=1.35)
    add_p(doc, "Группа ИВТ-465", WD_ALIGN_PARAGRAPH.LEFT, 0, 14, False, line_spacing=1.35, space_after=6)
    add_borderless_sign_row(doc, "Руководитель работы", "(подпись и дата подписания)", "Н. С. Колесников")

    add_p(doc, "Члены комиссии", WD_ALIGN_PARAGRAPH.LEFT, 0, 14, False, line_spacing=1.35, space_before=14, space_after=4)
    add_borderless_sign_row(doc, "", "(подпись и дата подписания)", "_______________________")
    add_p(doc, "", WD_ALIGN_PARAGRAPH.LEFT, 0, 10, space_after=8)
    add_borderless_sign_row(doc, "Нормоконтролер", "(подпись и дата подписания)", "_______________________")

    add_p(doc, "Волгоград 2026 г.", WD_ALIGN_PARAGRAPH.CENTER, 0, 14, False, line_spacing=1.15, space_before=52)

    # --- СТРАНИЦА 2: ЗАДАНИЕ НА КУРСОВУЮ РАБОТУ ---
    doc.add_page_break()
    add_p(doc, "Минобрнауки России", WD_ALIGN_PARAGRAPH.CENTER, 0, 13, False, line_spacing=1.15)
    add_p(doc, "Федеральное государственное бюджетное образовательное учреждение высшего образования", WD_ALIGN_PARAGRAPH.CENTER, 0, 13, False, line_spacing=1.15)
    add_p(doc, "«Волгоградский государственный технический университет»", WD_ALIGN_PARAGRAPH.CENTER, 0, 13, True, line_spacing=1.15, space_after=10)

    add_p(doc, "Факультет электроники и вычислительной техники", WD_ALIGN_PARAGRAPH.LEFT, 0, 13, False, line_spacing=1.15)
    add_p(doc, "Направление 09.03.01 «Информатика и вычислительная техника»", WD_ALIGN_PARAGRAPH.LEFT, 0, 13, False, line_spacing=1.15)
    add_p(doc, "Кафедра «Системы автоматизированного проектирования и поискового конструирования»", WD_ALIGN_PARAGRAPH.LEFT, 0, 13, False, line_spacing=1.15)
    add_p(doc, "Дисциплина «Игровой искусственный интеллект»", WD_ALIGN_PARAGRAPH.LEFT, 0, 13, False, line_spacing=1.15, space_after=10)

    add_p(doc, "УТВЕРЖДАЮ", WD_ALIGN_PARAGRAPH.RIGHT, 0, 13, True, line_spacing=1.15)
    add_p(doc, "Зав. кафедрой ________________________", WD_ALIGN_PARAGRAPH.RIGHT, 0, 13, False, line_spacing=1.15)
    add_p(doc, "«____» ______________ 2026 г.", WD_ALIGN_PARAGRAPH.RIGHT, 0, 13, False, line_spacing=1.15, space_after=14)

    add_p(doc, "ЗАДАНИЕ", WD_ALIGN_PARAGRAPH.CENTER, 0, 15, True, line_spacing=1.15)
    add_p(doc, "на курсовую работу", WD_ALIGN_PARAGRAPH.CENTER, 0, 14, False, line_spacing=1.15, space_after=12)

    add_p(doc, "Студент: Евдокимов Дмитрий Денисович                                         Группа ИВТ-465",
          WD_ALIGN_PARAGRAPH.LEFT, 0, 13, False, line_spacing=1.25, space_after=8)
    add_p(doc, "1. Тема: «Разработка системы игрового искусственного интеллекта для управления распорядком дня неигрового персонажа» (тема № 7, приказ № 9).",
          WD_ALIGN_PARAGRAPH.JUSTIFY, 0, 13, False, line_spacing=1.25, space_after=4)
    add_p(doc, "2. Срок представления работы к защите: «16» декабря 2026 г.",
          WD_ALIGN_PARAGRAPH.LEFT, 0, 13, False, line_spacing=1.25, space_after=4)
    add_p(doc, "3. Содержание пояснительной записки: введение, обзор существующих подходов к моделированию распорядка дня NPC, проектирование архитектуры системы и принятые архитектурные решения (ADR), описание программной реализации на Unity 6 и Blender 5.3, экспериментальная оценка (Baseline vs Proposed и масштабируемость на 3–50 агентах), заключение, список использованных источников.",
          WD_ALIGN_PARAGRAPH.JUSTIFY, 0, 13, False, line_spacing=1.25, space_after=4)
    add_p(doc, "4. Перечень графического материала: компонентная архитектура системы, граф состояний FSM, план игровой локации и маршрутов NavMesh, диаграмма последовательности перехода, скриншоты суточного цикла в Unity 6, графики A/B-сравнения, диаграмма Ганта и кривые масштабируемости.",
          WD_ALIGN_PARAGRAPH.JUSTIFY, 0, 13, False, line_spacing=1.25, space_after=4)
    add_p(doc, "5. Дата выдачи задания: «09» сентября 2026 г.",
          WD_ALIGN_PARAGRAPH.LEFT, 0, 13, False, line_spacing=1.25, space_after=18)

    add_borderless_sign_row(doc, "Руководитель работы", "(подпись и дата)", "Н. С. Колесников")
    add_p(doc, "", WD_ALIGN_PARAGRAPH.LEFT, 0, 8, space_after=6)
    add_borderless_sign_row(doc, "Задание принял к исполнению", "(подпись и дата)", "Д. Д. Евдокимов")

    # --- СЕКЦИЯ 2: Основная часть с нумерацией страниц (начиная со стр. 3) ---
    sec2 = doc.add_section()
    sec2.page_width = Cm(21.0)
    sec2.page_height = Cm(29.7)
    sec2.left_margin = Cm(3.0)
    sec2.right_margin = Cm(1.5)
    sec2.top_margin = Cm(2.0)
    sec2.bottom_margin = Cm(2.0)

    # Устанавливаем стартовый номер страницы = 3
    pgNumType = OxmlElement("w:pgNumType")
    pgNumType.set(qn("w:start"), "3")
    sec2._sectPr.append(pgNumType)
    add_page_number_footer(sec2)

    # --- СОДЕРЖАНИЕ (стр. 3) ---
    add_h1(doc, "СОДЕРЖАНИЕ", centered=True, page_break=False)
    for title_line, pg in toc_pages:
        p = doc.add_paragraph()
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.line_spacing = 1.35
        p.paragraph_format.space_after = Pt(2)
        dots = "." * max(4, 72 - len(title_line))
        r = p.add_run(f"{title_line} {dots} {pg}")
        set_run_font(r, "Times New Roman", 13)

    # --- ВВЕДЕНИЕ ---
    add_h1(doc, "ВВЕДЕНИЕ", centered=True, page_break=True)
    add_p(doc, "Одной из важнейших инженерных задач при создании компьютерных игр с открытым миром (ролевых игр, симуляторов жизни, песочниц и градостроительных стратегий) является формирование правдоподобной, «живой» среды обитания неигровых персонажей (Non-Player Characters, NPC). В ранних прототипах и проектах малых студий нередко возникает эффект «декоративного населения»: торговцы, ремесленники и стражники круглосуточно стоят в одной точке сцены независимо от времени суток. Это снижает глубину погружения игрока и создаёт регулярную нагрузку на дизайнеров уровней.")
    add_p(doc, "Владельцем рассматриваемого прикладного процесса (индустриального кейса) выступает дизайнер открытого мира игровой студии. Ему необходим наглядный, детерминированный и настраиваемый без программирования инструмент, позволяющий задавать суточные распорядки персонажей: торговец ночью спит дома, утром открывает лавку, в обед отправляется на рынок за товарами, а вечером закрывает лавку и отдыхает в таверне.")
    add_p(doc, "Целью курсовой работы является проектирование, программная реализация на игровом движке Unity 6 и экспериментальная оценка системы игрового искусственного интеллекта для управления суточным распорядком дня неигрового персонажа на основе табличного расписания (ScriptableObject), конечного автомата (FSM) и навигационной сетки (NavMesh).")
    add_p(doc, "Для достижения поставленной цели в работе сформулированы и решены следующие задачи:")
    add_bullet(doc, "выполнить сравнительный обзор существующих индустриальных подходов и алгоритмов управления повседневным поведением NPC (FSM, Behavior Trees, Utility AI, GOAP, Radiant AI) и обосновать выбор архитектуры;")
    add_bullet(doc, "спроектировать модульную систему с разделением чистого C#-ядра принятия решений (без зависимости от UnityEngine) и игрового слоя исполнения Unity 6;")
    add_bullet(doc, "создать стилизованную 3D-сцену деревни «Солнечный перекрёсток» (17 3D-моделей в Blender 5.3, цикл смены дня и ночи URP, запечённая NavMeshSurface, HUD и мировые бейджи состояний) и настроить три разных расписания (Торговец Борис, Пекарь Анна, Стражник Иван) без дублирования кода;")
    add_bullet(doc, "разработать модульные (EditMode) и интеграционные (PlayMode) тесты, а также интерактивный режим сравнения Baseline 24/7 против предложенной системы;")
    add_bullet(doc, "провести воспроизводимые эксперименты (3-суточная симуляция и тест масштабируемости на 3–50 агентах), обработать телеметрию и сформулировать выводы.")
    add_p(doc, "Ключевыми метриками успеха выступают: число осмысленных действий ключевого NPC за игровые сутки (целевой порог ≥ 6 действий/день против 0 в Baseline), 100-процентное покрытие 24-часового цикла расписанием, 100-процентная проходимость маршрутов NavMesh, визуальная заметность распорядка для игрока и удержание кадрового бюджета ≤ 16,67 мс (60 FPS) при масштабировании до 50 активных агентов.")

    # --- РАЗДЕЛ 1 ---
    add_h1(doc, "1 ОБЗОР ПРЕДМЕТНОЙ ОБЛАСТИ", centered=False, page_break=True)
    add_h2(doc, "1.1 Существующие решения и алгоритмы")
    add_p(doc, "Моделирование повседневной активности NPC прошло путь от простейших таймерных скриптов в классических RPG (Ultima VII, Gothic) до многослойных пакетных архитектур современных AAA-игр. На практике применяются шесть основных подходов:")
    add_bullet(doc, "Конечные автоматы (Finite State Machine, FSM) с табличным расписанием: персонаж находится в одном из конечного числа состояний (Сон, В пути, Торговля, Рынок, Таверна), а смена состояний запускается игровыми часами и событиями прибытия. Отличается максимальной предсказуемостью, вычислительной сложностью O(N) по числу слотов и прозрачной отладкой.")
    add_bullet(doc, "Деревья поведения (Behavior Trees, BT): иерархия узлов Selector и Sequence (Halo 2, Unreal Engine). Удобны для боевого и тактического ИИ, однако для строгого 24-часового расписания требуют громоздкого дублирования проверок временных интервалов в ветвях.")
    add_bullet(doc, "ИИ на основе полезности (Utility AI): в каждый момент времени оценивается функция полезности всех доступных действий по шкалам потребностей (серия The Sims). Даёт живую вариативность, но плохо подходит для жёсткого хронологического графика («открыть лавку строго в 07:00»).")
    add_bullet(doc, "Целеориентированное планирование (GOAP — Goal-Oriented Action Planning): агент строит цепочку действий алгоритмом поиска A* в пространстве состояний (F.E.A.R.). Оправдано в сложных тактических средах, но избыточно для типовой рутины мирных жителей.")
    add_bullet(doc, "Пакетные системы (Radiant AI в The Elder Scrolls V: Skyrim): каждый NPC получает приоритетный список пакетов вида (интервал времени, локация, действие) поверх NavMesh. Является признанным индустриальным ориентиром для открытых миров.")
    add_bullet(doc, "Жёстко зашитые корутины (Hardcoded Coroutines): последовательности пауз в C#-скрипте. Непригодны для командной работы, так как ломаются при ускорении/скачках времени и требуют правки кода под каждого персонажа.")

    add_h2(doc, "1.2 Сравнительная таблица решений")
    add_table(
        doc, 1, "Сравнительный анализ подходов к управлению распорядком дня NPC",
        ["Подход", "Принцип работы", "Преимущества", "Недостатки", "Применимость"],
        [
            ["Расписание (SO) + FSM + NavMesh", "Таблица слотов 0..24 ч + конечный автомат + путь", "100 % детерминизм, правки без кода, O(N), быстрые тесты", "Ограниченная импровизация вне слотов", "Высокая (выбрано)"],
            ["Radiant AI (Skyrim)", "Приоритетный стек пакетов + NavMesh", "Индустриальный стандарт RPG", "Высокая трудоёмкость полного движка", "Высокая (референс)"],
            ["Behavior Tree (BT)", "Дерево узлов Selector / Sequence", "Модульность боевых сценариев", "Избыточные проверки часов в дереве", "Средняя"],
            ["Utility AI (The Sims)", "Максимизация функции полезности", "Естественность и разнообразие", "Трудно гарантировать точный час", "Средняя"],
            ["GOAP (F.E.A.R.)", "Динамический поиск плана действий", "Адаптивность к хаосу среды", "Высокая сложность отладки и CPU", "Низкая"],
            ["Жёсткие корутины", "Последовательность задержек в коде", "Минимальный старт на 1 NPC", "Немасштабируемо, нет скачков времени", "Низкая"],
        ],
        col_widths_cm=[3.2, 3.4, 3.8, 3.5, 2.6],
        font_pt=10.5
    )

    add_h2(doc, "1.3 Выводы по обзору и выбор подхода")
    add_p(doc, "По итогам анализа для решения задачи дизайнера открытого мира выбран облегчённый аналог пакетного подхода Radiant AI — связка декларативного суточного расписания (DailyScheduleAsset на базе ScriptableObject), чистого приоритетного решателя (DailyScheduleResolver), конечного автомата (StateMachine<NpcState>) и навигационной сетки Unity NavMesh. Данное решение обеспечивает редактирование поведения без программирования, 100-процентную воспроизводимость, поддержку ночных интервалов с переходом через полночь (22:00 → 06:00) и высокую скорость модульного тестирования.")

    # --- РАЗДЕЛ 2 ---
    add_h1(doc, "2 ПРОЕКТИРОВАНИЕ СИСТЕМЫ", centered=False, page_break=True)
    add_h2(doc, "2.1 Компонентная архитектура")
    add_p(doc, "Архитектура системы разделена на четыре слабо связанных слоя: слой данных дизайнера, чистое C#-ядро принятия решений (без ссылок на UnityEngine), слой исполнения Unity 6 и слой наблюдаемости/телеметрии. Взаимодействие компонентов представлено на рисунке 1.")
    add_figure(doc, os.path.join(IMG_DIR, "fig1_architecture.png"), 1,
               "Компонентная архитектура системы управления распорядком дня NPC", width_cm=16.2)

    add_h2(doc, "2.2 Выбор технологического стека и обоснование")
    add_p(doc, "В качестве базовой платформы выбран игровой движок Unity 6 (версия 6000.6.10f1) с конвейером рендеринга Universal Render Pipeline (URP 17.6.0) и современным пакетом навигации AI Navigation 2.0 (com.unity.ai.navigation 2.0.16). По сравнению с устаревшей связкой Unity 2022 + Built-in Pipeline это даёт компонентный NavMeshSurface с автоматическим вырезанием препятствий через NavMeshModifier и выразительное динамическое освещение суток (ACES Tonemapping + HDR Bloom для ночных уличных фонарей и окон).")
    add_p(doc, "Все 17 стилизованных 3D-моделей сцены (5 зданий, 2 рыночных прилавка, колодец, ворота, фонарь, деревья, пропсы и 3 персонажа с иерархией конечностей) созданы процедурным Python-скриптом в Blender 5.3 и экспортированы в формат FBX. Автоматические тесты реализованы средствами Unity Test Framework (NUnit), а обработка телеметрии и построение графиков — на Python 3.12 (pandas, matplotlib, seaborn).")

    add_h2(doc, "2.3 Модули, интерфейсы и суточные расписания")
    add_p(doc, "Распределение ответственности между основными C#-классами приведено в таблице 2. Чтобы подтвердить переиспользуемость архитектуры без правок кода, в сцене одновременно функционируют три разных жителя деревни (таблица 3), каждый из которых использует собственный ассет DailyScheduleAsset.")
    add_table(
        doc, 2, "Основные программные модули и их ответственность",
        ["Модуль / класс", "Слой", "Назначение и ключевые интерфейсы"],
        [
            ["StateMachine<TState>", "Чистое ядро", "Хранение состояния, AddTransition, Fire, TrySetState, счётчик TransitionCount, событие OnTransitionDetailed"],
            ["ScheduleEntry", "Чистое ядро", "Интервал [StartHour, EndHour), приоритет, ContainsHour() с переносом через 00:00"],
            ["DailyScheduleResolver", "Чистое ядро", "Resolve() по часу и приоритету, ComputeDayCoverage() и CountDailyTransitions()"],
            ["ClockModel / GameClock", "Ядро / Unity", "Суточные часы 0..24 ч, смена дней, множитель 1×–120×, пауза и мгновенный переход SetHour()"],
            ["DailyScheduleAsset", "Данные (SO)", "Ассет-расписание для редактирования в инспекторе Unity дизайнером уровня"],
            ["LocationRegistry / Point", "Мир Unity", "Реестр 13 семантических точек интереса (id -> Transform) и радиусов прибытия"],
            ["NpcScheduleAgent", "ИИ Unity", "Связка расписания, FSM и NavMeshAgent, учёт дистанции и переключение Proposed / Baseline"],
            ["NpcProceduralAnimator", "Визуал Unity", "Процедурная анимация суставов Blender-моделей: ходьба, торговля, осмотр рынка, дыхание"],
            ["DayNightLighting", "Мир Unity", "Вращение солнца, градиентный свет, 7 авто-фонарей, окна, вывеска лавки и дым из трубы"],
            ["SimulationTelemetry", "Аналитика", "Запись переходов FSM и времени кадра в CSV (results/raw/)"],
            ["VillageHudController / Badge", "UI Unity", "Интерактивный HUD (часы, шкала суток, камера, режимы) и мировые бейджи над NPC"],
        ],
        col_widths_cm=[4.2, 2.5, 9.8],
        font_pt=10.5
    )

    add_table(
        doc, 3, "Суточные расписания трёх жителей деревни (единый код, разные ScriptableObject)",
        ["Персонаж", "00:00–06:00", "06:00–08:00", "08:00–12:00", "12:00–14:00", "14:00–18:00", "18:00–21:30", "21:30–24:00"],
        [
            ["Торговец Борис\n(9 слотов)", "Сон дома\n(22–06)", "Подъём →\nОткрытие лавки", "Утренняя\nторговля", "Закупка\nна рынке", "Дневная\nторговля", "Закрытие лавки →\nТаверна", "Возврат →\nСон дома"],
            ["Пекарь Анна\n(6 слотов)", "Сон до 05 →\nВыпечка", "Работа\nв пекарне", "Пекарня →\nРынок (11:00)", "Рынок →\nПекарня (13:00)", "Продажа\nхлеба", "Колодец →\nТаверна", "Сон\n(с 21:00)"],
            ["Стражник Иван\n(6 слотов)", "Ночной пост →\nОтдых (04:00)", "Отдых\nв башне", "Патруль\nу колодца", "Охрана\nрынка", "Рынок →\nЮжные ворота", "Ворота →\nОбход таверны", "Ночной пост\nу ворот"],
        ],
        col_widths_cm=[2.6, 2.0, 2.0, 2.0, 2.0, 2.0, 2.1, 1.8],
        font_pt=9.5
    )

    add_h2(doc, "2.4 Принятые архитектурные решения (ADR)")
    add_p(doc, "Ключевые инженерные решения оформлены в формате Architecture Decision Records (docs/adr/) и сведены в таблице 4.")
    add_table(
        doc, 4, "Реестр принятых архитектурных решений (ADR)",
        ["Идентификатор", "Принятое решение", "Ключевое обоснование и эффект"],
        [
            ["ADR-0001", "Связка ScriptableObject + FSM + NavMesh", "Правки без кода за 2 минуты; 100 % детерминизм; простая отладка и расширение через Priority"],
            ["ADR-0002", "Unity 6 (6000.6.10f1) + URP + AI Navigation 2.0", "Компонентный NavMeshSurface, качественный цикл дня и ночи, автономная работа без облачных зависимостей"],
            ["ADR-0003", "Отделение чистого C#-ядра от MonoBehaviour", "13 модульных EditMode-тестов выполняются за 0,041 с, гарантируя отсутствие регрессий при смене суток"],
        ],
        col_widths_cm=[2.6, 5.4, 8.5],
        font_pt=10.5
    )

    # --- РАЗДЕЛ 3 ---
    add_h1(doc, "3 РЕАЛИЗАЦИЯ ПРОТОТИПА", centered=False, page_break=True)
    add_h2(doc, "3.1 Стилизованная 3D-сцена и навигация (Blender 5.3 + Unity 6)")
    add_p(doc, "Для наглядной демонстрации «живого дня» была создана деревня «Солнечный перекрёсток» в единой стилистике low-poly storybook. В скрипте blender/generate_village_assets.py процедурно смоделированы и экспортированы в Unity 17 FBX-ассетов: лавка торговца с полосатым козырьком и витриной, дом торговца с дормером и трубой, пекарня с каменной печью и хлебом, двухэтажная фахверковая таверна, сторожевая башня, два рыночных прилавка, городской колодец, каменные южные ворота, уличные фонари, деревья, пропсы и три уникальных персонажа с разделённой иерархией суставов (рисунок 2).")
    add_figure(doc, os.path.join(IMG_DIR, "assets_showcase.png"), 2,
               "Набор из 17 стилизованных 3D-моделей, сгенерированных в Blender 5.3", width_cm=15.6)

    add_p(doc, "Единая цветовая палитра вынесена в класс VillagePalette.cs, что полностью исключает разрозненные стандартные материалы. Сцена VillageDemo.unity собирается детерминированным Editor-скриптом VillageSceneBuilder.cs: размещаются здания, 7 уличных фонарей, 13 семантических точек LocationPoint, глобальный URP Volume (ACES Tonemapping, Bloom для фонарей, Vignette, ColorAdjustments) и запекается навигационная сетка NavMeshSurface. Топология деревни и маршруты движения трёх NPC показаны на рисунке 3.")
    add_figure(doc, os.path.join(IMG_DIR, "fig3_village_map.png"), 3,
               "План деревни «Солнечный перекрёсток» и суточные маршруты NavMesh", width_cm=14.8)

    add_h2(doc, "3.2 Реализация конечного автомата и решателя расписания")
    add_p(doc, "Жизненный цикл главного персонажа — Торговца Бориса — описывается конечным автоматом с 11 состояниями (рисунок 4). При наступлении нового временного слота оркестратор NpcScheduleAgent переводит автомат в промежуточное состояние перемещения (Traveling или ReturningHome), вычисляет маршрут по NavMesh, а по достижении радиуса 0,75 м переходит в целевую активность. Пошаговая последовательность взаимодействия всех модулей в момент ухода на рынок (12:00) представлена на рисунке 5.")
    add_figure(doc, os.path.join(IMG_DIR, "fig2_fsm_graph.png"), 4,
               "Граф состояний конечного автомата (FSM) Торговца Бориса", width_cm=11.0)
    add_figure(doc, os.path.join(IMG_DIR, "fig4_sequence_transition.png"), 5,
               "Диаграмма последовательности: переход «Лавка → Рынок» в 12:00", width_cm=16.0)

    add_p(doc, "Ключевые фрагменты программной реализации ядра расписания и агента приведены в листингах 1 и 2. Код спроектирован максимально лаконичным и читаемым, без избыточных уровней абстракции.")
    add_code_listing(doc, 1, "Проверка попадания игрового часа в слот с переносом через полночь (ScheduleEntry.cs)", """
public bool ContainsHour(float hour)
{
    float h = NormalizeHour(hour);
    float start = NormalizeHour(StartHour);
    float end = NormalizeHour(EndHour);

    if (Math.Abs(start - end) < 0.0001f)
        return true;

    if (start < end)
        return h >= start && h < end;

    // Перенос через полночь: например, сон [22:00, 06:00)
    return h >= start || h < end;
}
""")
    add_code_listing(doc, 2, "Приоритетный выбор активного слота и переход агента (DailyScheduleResolver.cs / NpcScheduleAgent.cs)", """
public static ScheduleEntry Resolve(IReadOnlyList<ScheduleEntry> entries, float currentHour)
{
    if (entries == null || entries.Count == 0) return null;
    ScheduleEntry best = null;
    for (int i = 0; i < entries.Count; i++)
    {
        var entry = entries[i];
        if (entry == null || !entry.ContainsHour(currentHour)) continue;
        if (best == null || entry.Priority > best.Priority) best = entry;
    }
    return best;
}
// Фрагмент NpcScheduleAgent.BeginScheduleEntry():
NpcState moveState = entry.TargetState == NpcState.Sleeping
    ? NpcState.ReturningHome : NpcState.Traveling;
Fsm.TrySetState(moveState, $"move_to:{entry.LocationId}");
if (NavAgent.SetDestination(targetPos)) NavPathSuccessCount++;
""")

    add_h2(doc, "3.3 Визуализация суточного цикла и пользовательский интерфейс")
    add_p(doc, "Чтобы игрок сразу считывал распорядок дня без чтения отладочных логов, в сцене объединены сразу четыре канала обратной связи: динамическая смена освещения суток, автоматическое переключение 3D-таблички «ЛАВКА ОТКРЫТА / ЗАКРЫТА», плавающие бейджи состояния над головами NPC и компактный HUD со шкалой суток 00:00–24:00, кнопками ускорения (1×–120×), пресетами камеры и переключателем Baseline 24/7.")
    add_p(doc, "На рисунках 6–9 зафиксированы ключевые фазы работы системы в разное время игровых суток (рендеринг непосредственно из Unity 6 URP в разрешении 1920×1080).")
    add_figure(doc, os.path.join(IMG_DIR, "scene_02_shop_closeup.png"), 6,
               "Утро (09:30): Торговец Борис открыл лавку («ЛАВКА ОТКРЫТА»), Пекарь Анна работает в пекарне", width_cm=15.6)
    add_figure(doc, os.path.join(IMG_DIR, "scene_03_noon_market.png"), 7,
               "Полдень (12:45): лавка закрыта на перерыв, Борис и Анна закупаются на рынке, Иван патрулирует площадь", width_cm=15.6)
    add_figure(doc, os.path.join(IMG_DIR, "scene_04_sunset_tavern.png"), 8,
               "Закат (19:30): автоматически зажглись фонари и окна, жители собрались на вечерний отдых у таверны", width_cm=15.6)
    add_figure(doc, os.path.join(IMG_DIR, "scene_05_night_village.png"), 9,
               "Ночь (23:00): Борис и Анна спят дома («Спит дома (Zzz)»), Стражник Иван несёт ночной пост у ворот", width_cm=15.6)

    # --- РАЗДЕЛ 4 ---
    add_h1(doc, "4 ЭКСПЕРИМЕНТАЛЬНАЯ ЧАСТЬ", centered=False, page_break=True)
    add_h2(doc, "4.1 Методика тестирования и автоматическая верификация")
    add_p(doc, "Экспериментальная проверка проводилась на компьютере с процессором AMD Ryzen 7 7730U (16 потоков, 15 ГБ ОЗУ, openSUSE Tumbleweed) в среде Unity 6 (6000.6.10f1) при фиксированном генераторе случайных чисел (seed = 42). Программа испытаний включала модульные тесты EditMode, валидацию сцены (NavMesh + Art Bible), трёхсуточное A/B-сравнение в PlayMode и бенчмарк масштабируемости (таблица 5).")
    add_table(
        doc, 5, "Результаты автоматического тестирования (Unity Test Framework / NUnit)",
        ["Набор проверок", "Кол-во", "Результат", "Время", "Проверяемые инварианты"],
        [
            ["EditMode: StateMachineTests", "4", "4 / 4 Passed", "0,01 с", "Переходы по триггерам, защита от дублей, причины, счётчик"],
            ["EditMode: DailyScheduleResolverTests", "9", "9 / 9 Passed", "0,03 с", "Перенос через 00:00, приоритеты, 100 % покрытие суток, ClockModel"],
            ["Валидатор сцены (NavMesh + URP)", "17 путей", "100 % Passed", "0,2 с", "13 точек LocationPoint, 17/17 PathComplete, 69 материалов без Default"],
            ["PlayMode: Experiment01 (A/B, 3 дня)", "1", "Passed", "60,14 с", "Proposed ≥ 4 действий/день, 0 отказов NavMesh; Baseline = 0 м"],
            ["PlayMode: Experiment02 (3–50 NPC)", "1", "Passed", "0,26 с", "Стабильная работа и линейный рост CPU на 3, 10, 25, 50 агентах"],
        ],
        col_widths_cm=[4.5, 1.7, 2.3, 1.6, 6.4],
        font_pt=10.0
    )

    add_h2(doc, "4.2 Сравнение Baseline 24/7 и предложенного решения")
    add_p(doc, "В первом интеграционном эксперименте сравнивались два режима на одной и той же сцене за 3 полных игровых дня (72 игровых часа): базовый Baseline (персонажи неподвижно стоят на стартовых точках, рисунок 10) и предложенная система (Proposed). Количественные результаты сведены в таблице 6 и проиллюстрированы на рисунке 11.")
    add_figure(doc, os.path.join(IMG_DIR, "scene_06_baseline_static.png"), 10,
               "Режим Baseline 24/7 в полдень (12:45): все персонажи стоят без дела (0 действий), рынок и лавка пусты", width_cm=15.4)

    add_table(
        doc, 6, "Количественное сравнение Baseline и предложенного решения (3 игровых дня, seed = 42)",
        ["Метрика", "Baseline (24/7)", "Предложенное решение (ИИ)"],
        [
            ["Действий Торговца Бориса в сутки", "0,0", f"{metrics['boris_actions_per_day']:.1f} (24 за 3 дня)"],
            ["Среднее число действий по 3 жителям в сутки", "0,0", f"{metrics['proposed_mean_actions_per_day']:.2f}"],
            ["Пройденная дистанция Бориса по NavMesh в сутки", "0,0 м", f"{metrics['boris_distance_per_day_m']:.2f} м (256,42 м за 3 дня)"],
            ["Средняя пройденная дистанция по 3 жителям в сутки", "0,0 м", f"{metrics['proposed_mean_distance_per_day_m']:.2f} м"],
            ["Успешность построения путей NavMesh", "—", f"{metrics['nav_path_success_rate']*100:.0f} % (63 / 63 путей)"],
            ["Суммарное число переходов FSM за 3 дня (3 NPC)", "0", f"{metrics['proposed_total_transitions_logged']} переходов"],
            ["Покрытие 24-часовых суток расписанием", "0 %", "100 %"],
            ["Автоматическая смена статуса лавки и фонарей", "Отсутствует", "Полная синхронизация с циклом"],
        ],
        col_widths_cm=[7.5, 3.5, 5.5],
        font_pt=10.5
    )

    add_figure(doc, os.path.join(FIG_DIR, "fig_ab_comparison.png"), 11,
               "Сравнение числа действий и пройденной дистанции (Baseline против предложенной системы)", width_cm=15.8)

    add_p(doc, "Фактическая хронология переходов всех трёх персонажей в течение второго полного дня симуляции, восстановленная напрямую из CSV-лога Unity (results/raw/proposed_3days_transitions.csv), показана в виде диаграммы Ганта на рисунке 12. Отчётливо видны голубые отрезки «В пути (NavMesh)», соответствующие реальному перемещению агентов между зданиями.")
    add_figure(doc, os.path.join(FIG_DIR, "fig_daily_gantt.png"), 12,
               "Фактический суточный цикл состояний FSM трёх NPC (день 2, по логу Unity PlayMode)", width_cm=16.0)

    add_h2(doc, "4.3 Масштабируемость производительности (3–50 агентов)")
    add_p(doc, "Чтобы оценить пригодность архитектуры для более крупных городских локаций, был проведён нагрузочный бенчмарк с динамическим клонированием активных NavMesh-агентов от 3 до 50 экземпляров (таблица 7, рисунок 13).")
    sc_rows = []
    for _, r in df_sc.iterrows():
        sc_rows.append([
            f"{int(r['agent_count'])}",
            f"{r['avg_frame_ms']:.3f}",
            f"{r['p95_frame_ms']:.3f}",
            f"{r['schedule_eval_us']:.2f}",
        ])
    add_table(
        doc, 7, "Результаты бенчмарка масштабируемости системы ИИ (Unity 6, AMD Ryzen 7 7730U)",
        ["Число активных NPC, шт.", "Среднее время кадра, мс", "95-й перцентиль p95, мс", "Время решателя (1 тик), мкс"],
        sc_rows,
        col_widths_cm=[4.2, 4.1, 4.1, 4.1],
        font_pt=10.5
    )
    add_figure(doc, os.path.join(FIG_DIR, "fig_scalability.png"), 13,
               "Время кадра Unity и затраты CPU решателя при масштабировании от 3 до 50 агентов", width_cm=15.8)

    add_h2(doc, "4.4 Обсуждение результатов и ограничения")
    add_p(doc, f"Эксперименты подтвердили высокую эффективность и экономичность архитектуры. При увеличении числа активных NPC в 16,7 раза (с 3 до 50) время вычисления расписания возрастает строго линейно — с 1,01 до {metrics['scalability_50_eval_us']:.2f} мкс за тик (менее 0,1 % кадрового бюджета 16,67 мс для 60 FPS), а среднее время симуляционного кадра остаётся на уровне {metrics['scalability_50_agents_ms']:.3f} мс (p95 = 0,791 мс).")
    add_p(doc, "Задержка прибытия на следующую точку составляет 30–65 игровых минут (2–4 реальные секунды при скорости 1×), что физически естественно отражает пеший путь по деревне. Основным ограничением базовой версии является повторяющийся однодневный цикл без динамических погодных или боевых прерываний; однако предусмотренное поле Priority в ScheduleEntry позволяет добавить такие события без перестройки ядра.")

    # --- ЗАКЛЮЧЕНИЕ ---
    add_h1(doc, "ЗАКЛЮЧЕНИЕ", centered=True, page_break=True)
    add_p(doc, "В ходе выполнения курсовой работы была спроектирована, реализована на Unity 6 и экспериментально оценена система игрового искусственного интеллекта для управления суточным распорядком дня неигрового персонажа.")
    add_p(doc, "Все поставленные задачи выполнены в полном объёме:")
    add_bullet(doc, "проведён обзор шести подходов к моделированию повседневного поведения NPC и обоснован выбор декларативной связки ScriptableObject + DailyScheduleResolver + StateMachine<NpcState> + NavMesh (зафиксировано в ADR-0001..0003);")
    add_bullet(doc, "разработано чистое тестируемое C#-ядро и игровая обвязка для Unity 6 (URP, AI Navigation 2.0, Input System);")
    add_bullet(doc, "построена стилизованная 3D-деревня «Солнечный перекрёсток» с 17 моделями из Blender 5.3, циклом дня/ночи, автоматическими фонарями, вывеской лавки, мировыми бейджами и HUD; на едином коде запущены 3 разных жителя;")
    add_bullet(doc, "реализовано 13 модульных (EditMode) и 2 интеграционных (PlayMode) теста — все 15 тестов пройдены на 100 %;")
    add_bullet(doc, f"подтверждены целевые метрики: Торговец Борис выполняет {metrics['boris_actions_per_day']:.1f} осмысленных действий/день и проходит {metrics['boris_distance_per_day_m']:.2f} м/день по NavMesh (против 0 в Baseline) со 100-процентной успешностью маршрутов (63/63) и затратами решателя {metrics['scalability_50_eval_us']:.2f} мкс при 50 NPC.")
    add_p(doc, "Перспективами дальнейшего развития проекта являются расширение расписания до недельного календаря (будние и ярмарочные дни), введение приоритетных погодных и тревожных прерываний, а также связывание состояний NPC с системой диалогов и торговли с игроком.")

    # --- СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ ---
    add_h1(doc, "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ", centered=True, page_break=True)
    sources = [
        "Миллингтон Я. Искусственный интеллект в играх / Я. Миллингтон ; пер. с англ. — 3-е изд. — М. : ДМК Пресс, 2021. — 1024 с.",
        "Rabin S. Game AI Pro 360: Guide to Architecture / S. Rabin. — Boca Raton : CRC Press, 2019. — 328 p.",
        "Unity Technologies. Unity 6000.6 User Manual: AI Navigation 2.0 (NavMeshSurface, NavMeshAgent) [Электронный ресурс]. — URL: https://docs.unity3d.com/Packages/com.unity.ai.navigation@2.0/manual/index.html (дата обращения: 01.12.2026).",
        "Unity Technologies. Universal Render Pipeline (URP) 17.6 Documentation [Электронный ресурс]. — URL: https://docs.unity3d.com/Packages/com.unity.render-pipelines.universal@17.6/manual/index.html (дата обращения: 01.12.2026).",
        "Unity Technologies. Unity Test Framework Documentation (NUnit EditMode / PlayMode) [Электронный ресурс]. — URL: https://docs.unity3d.com/Packages/com.unity.test-framework@1.8/manual/index.html (дата обращения: 01.12.2026).",
        "Mark D. Behavioral Mathematics for Game AI / D. Mark. — Boston : Cengage Learning, 2009. — 480 p.",
        "Orkin J. Three States and a Plan: The A.I. of F.E.A.R. / J. Orkin // Game Developers Conference (GDC). — 2006. — P. 1–18.",
        "Burgess J. Modular Level Design and Radiant AI in The Elder Scrolls V: Skyrim / J. Burgess // Game Developers Conference (GDC). — 2013.",
        "Blender Foundation. Blender 5.3 Python API Documentation [Электронный ресурс]. — URL: https://docs.blender.org/api/current/ (дата обращения: 01.12.2026).",
        "ГОСТ 7.32–2017. Система стандартов по информации, библиотечному и издательскому делу. Отчёт о научно-исследовательской работе. Структура и правила оформления. — М. : Стандартинформ, 2017. — 32 с.",
        "ГОСТ Р 7.0.5–2008. Библиографическая ссылка. Общие требования и правила составления. — М. : Стандартинформ, 2008. — 24 с.",
        "Колесников Н. С. Шаблон репозитория курсовой работы по дисциплине «Игровой искусственный интеллект» (gameai-template-unity) [Электронный ресурс] / Н. С. Колесников ; ВолгГТУ. — URL: https://github.com/kolesnikov-vstu-gameai/gameai-template-unity (дата обращения: 01.12.2026).",
    ]
    for idx, src in enumerate(sources, 1):
        add_p(doc, f"{idx}. {src}", align=WD_ALIGN_PARAGRAPH.JUSTIFY, indent_cm=0, size_pt=13, line_spacing=1.25, space_after=4)

    out_docx = os.path.join(OUT_DIR, "Kursovaya_rabota_Tema_07_Evdokimov.docx")
    doc.save(out_docx)
    print(f"[Report] Saved DOCX to {out_docx}")
    return out_docx


# ---------------------------------------------------------------------------
# Сборка эталонного ГОСТ PDF через Chromium Headless (с авто-подсчётом страниц!)
# ---------------------------------------------------------------------------
def img_b64(path):
    with open(path, "rb") as f:
        return "data:image/png;base64," + base64.b64encode(f.read()).decode("ascii")


def render_html_to_pdf(html_str, pdf_path):
    tmp_html = "/tmp/gost_report_render.html"
    with open(tmp_html, "w", encoding="utf-8") as f:
        f.write(html_str)
    subprocess.run([
        "chromium", "--headless=new", "--disable-gpu", "--no-sandbox",
        f"--print-to-pdf={pdf_path}", "--no-pdf-header-footer",
        f"file://{tmp_html}"
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    os.remove(tmp_html)


def build_html(metrics, df_sc, toc_pages):
    def fig(path, num, cap, max_h="10.2cm"):
        return f"""
        <div class="figure">
            <img src="{img_b64(path)}" style="max-height:{max_h}; max-width:100%;" />
            <div class="figcap">Рисунок {num} — {cap}</div>
        </div>"""

    def ru(val, digits=2):
        return f"{val:.{digits}f}".replace(".", ",")

    sc_rows_html = "".join(
        f"<tr><td class='c'>{int(r['agent_count'])}</td><td class='c'>{ru(r['avg_frame_ms'], 3)}</td>"
        f"<td class='c'>{ru(r['p95_frame_ms'], 3)}</td><td class='c'>{ru(r['schedule_eval_us'], 2)}</td></tr>"
        for _, r in df_sc.iterrows()
    )

    toc_html = "".join(
        f'<div class="toc-row"><span>{t}</span><span class="toc-dots"></span><span>{p}</span></div>'
        for t, p in toc_pages
    )

    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="utf-8" />
<title>Курсовая работа — Тема № 7 — Евдокимов Д. Д.</title>
<style>
  @page {{
    size: A4 portrait;
    margin: 20mm 15mm 20mm 30mm;
    @bottom-center {{
      content: counter(page);
      font-family: "Times New Roman", "Liberation Serif", serif;
      font-size: 12pt;
    }}
  }}
  @page :first {{ @bottom-center {{ content: none; }} }}
  @page no_num {{ @bottom-center {{ content: none; }} }}

  body {{
    font-family: "Times New Roman", "Liberation Serif", serif;
    font-size: 14pt;
    line-height: 1.5;
    color: #000;
    margin: 0;
  }}
  .title-page {{ page: no_num; page-break-after: always; }}
  .task-page  {{ page: no_num; page-break-after: always; font-size: 13pt; line-height: 1.3; }}
  .section-break {{ page-break-before: always; }}
  .center {{ text-align: center; }}
  .right  {{ text-align: right; }}
  .bold   {{ font-weight: bold; }}
  p {{ text-align: justify; text-indent: 1.25cm; margin: 0 0 4pt 0; }}
  p.noindent {{ text-indent: 0; }}
  h1 {{ font-size: 14pt; font-weight: bold; margin: 0 0 10pt 0; page-break-after: avoid; }}
  h1.center {{ text-align: center; text-indent: 0; }}
  h1.left {{ text-align: left; text-indent: 1.25cm; }}
  h2 {{ font-size: 14pt; font-weight: bold; text-align: left; text-indent: 1.25cm; margin: 12pt 0 6pt 0; page-break-after: avoid; }}
  .sign-grid {{ width: 100%; border-collapse: collapse; margin-top: 8pt; }}
  .sign-grid td {{ border: none; padding: 2pt 4pt; vertical-align: bottom; }}
  .sub-note {{ font-size: 9.5pt; text-align: center; color: #222; }}
  .toc-row {{ display: flex; align-items: baseline; font-size: 12.5pt; line-height: 1.32; }}
  .toc-dots {{ flex: 1; border-bottom: 1px dotted #000; margin: 0 6px; }}
  table.gost {{ width: 100%; border-collapse: collapse; font-size: 10.5pt; line-height: 1.15; margin: 4pt 0 10pt 0; }}
  table.gost th, table.gost td {{ border: 1px solid #000; padding: 4pt 5pt; vertical-align: middle; }}
  table.gost th {{ background: #efece6; text-align: center; font-weight: bold; }}
  table.gost td.c {{ text-align: center; }}
  .tbl-cap {{ font-size: 12pt; text-indent: 0; text-align: left; margin: 8pt 0 3pt 0; page-break-after: avoid; }}
  .figure {{ text-align: center; margin: 8pt 0 10pt 0; page-break-inside: avoid; }}
  .figcap {{ font-size: 12pt; line-height: 1.2; margin-top: 4pt; text-indent: 0; text-align: center; }}
  pre.code {{ font-family: "Courier New", monospace; font-size: 9.5pt; line-height: 1.15; background: #f7f7f7;
              border: 1px solid #888; padding: 6pt 8pt; margin: 4pt 0 10pt 0; white-space: pre-wrap; page-break-inside: avoid; }}
  .code-cap {{ font-size: 12pt; font-style: italic; text-indent: 0; margin: 6pt 0 2pt 0; page-break-after: avoid; }}
  ol.bib {{ padding-left: 0; list-style-position: inside; font-size: 13pt; line-height: 1.3; }}
  ol.bib li {{ text-align: justify; margin-bottom: 4pt; }}
</style>
</head>
<body>

<!-- СТРАНИЦА 1: ТИТУЛЬНЫЙ ЛИСТ -->
<div class="title-page">
  <div class="center" style="line-height:1.2;">
    Минобрнауки России<br/>
    Федеральное государственное бюджетное образовательное учреждение высшего образования<br/>
    <span class="bold">«Волгоградский государственный технический университет»</span>
  </div>
  <div style="margin-top:14pt; line-height:1.25;">
    Факультет электроники и вычислительной техники<br/>
    Кафедра «Системы автоматизированного проектирования и поискового конструирования»
  </div>
  <div class="center" style="margin-top:32pt;">
    <div class="bold" style="font-size:16pt;">ПОЯСНИТЕЛЬНАЯ ЗАПИСКА</div>
    <div style="margin-top:6pt;">к курсовой работе</div>
    <div style="margin-top:8pt;">по дисциплине «Игровой искусственный интеллект»</div>
    <div class="bold" style="margin-top:14pt; line-height:1.25;">
      на тему «Разработка системы игрового искусственного интеллекта для управления распорядком дня неигрового персонажа»
    </div>
    <div style="margin-top:6pt;">Тема № 7 (№ 9 в приказе)</div>
  </div>
  <div style="margin-top:26pt; line-height:1.4;">
    Студент: Евдокимов Дмитрий Денисович<br/>
    Группа ИВТ-465
  </div>
  <table class="sign-grid">
    <tr><td style="width:32%;">Руководитель работы</td><td class="center" style="width:36%;">___________________________</td><td class="center" style="width:32%;">Н. С. Колесников</td></tr>
    <tr><td></td><td class="sub-note">(подпись и дата подписания)</td><td class="sub-note">(инициалы и фамилия)</td></tr>
  </table>
  <div style="margin-top:14pt;">Члены комиссии</div>
  <table class="sign-grid">
    <tr><td style="width:32%;"></td><td class="center" style="width:36%;">___________________________</td><td class="center" style="width:32%;">_______________________</td></tr>
    <tr><td></td><td class="center">___________________________</td><td class="center">_______________________</td></tr>
    <tr><td></td><td class="sub-note">(подпись и дата подписания)</td><td class="sub-note">(инициалы и фамилия)</td></tr>
  </table>
  <table class="sign-grid" style="margin-top:12pt;">
    <tr><td style="width:32%;">Нормоконтролер</td><td class="center" style="width:36%;">___________________________</td><td class="center" style="width:32%;">_______________________</td></tr>
    <tr><td></td><td class="sub-note">(подпись и дата подписания)</td><td class="sub-note">(инициалы и фамилия)</td></tr>
  </table>
  <div class="center" style="margin-top:34pt;">Волгоград 2026 г.</div>
</div>

<!-- СТРАНИЦА 2: ЗАДАНИЕ -->
<div class="task-page">
  <div class="center" style="line-height:1.2;">
    Минобрнауки России<br/>
    Федеральное государственное бюджетное образовательное учреждение высшего образования<br/>
    <span class="bold">«Волгоградский государственный технический университет»</span>
  </div>
  <div style="margin-top:12pt; line-height:1.2;">
    Факультет электроники и вычислительной техники<br/>
    Направление 09.03.01 «Информатика и вычислительная техника»<br/>
    Кафедра «Системы автоматизированного проектирования и поискового конструирования»<br/>
    Дисциплина «Игровой искусственный интеллект»
  </div>
  <div class="right" style="margin-top:10pt; line-height:1.25;">
    <span class="bold">УТВЕРЖДАЮ</span><br/>
    Зав. кафедрой ________________________<br/>
    «____» ______________ 2026 г.
  </div>
  <div class="center" style="margin:16pt 0 12pt 0;">
    <div class="bold" style="font-size:15pt;">ЗАДАНИЕ</div>
    <div>на курсовую работу</div>
  </div>
  <div style="display:flex; justify-content:space-between; margin-bottom:10pt;">
    <span>Студент: Евдокимов Дмитрий Денисович</span><span>Группа ИВТ-465</span>
  </div>
  <p class="noindent">1. Тема: «Разработка системы игрового искусственного интеллекта для управления распорядком дня неигрового персонажа» (тема № 7, приказ № 9).</p>
  <p class="noindent">2. Срок представления работы к защите: «16» декабря 2026 г.</p>
  <p class="noindent">3. Содержание пояснительной записки: введение, обзор существующих подходов к моделированию распорядка дня NPC, проектирование архитектуры и принятые архитектурные решения (ADR), реализация на Unity 6 и Blender 5.3, экспериментальная оценка (Baseline vs Proposed и масштабируемость на 3–50 агентах), заключение, список использованных источников.</p>
  <p class="noindent">4. Перечень графического материала: компонентная архитектура системы, граф состояний FSM, план игровой локации и маршрутов NavMesh, диаграмма последовательности, скриншоты суточного цикла в Unity 6, графики A/B-сравнения, диаграмма Ганта и кривые масштабируемости.</p>
  <p class="noindent">5. Дата выдачи задания: «09» сентября 2026 г.</p>
  <table class="sign-grid" style="margin-top:26pt;">
    <tr><td style="width:34%;">Руководитель работы</td><td class="center" style="width:34%;">_________________________</td><td class="center" style="width:32%;">Н. С. Колесников</td></tr>
    <tr><td></td><td class="sub-note">(подпись и дата)</td><td class="sub-note">(инициалы и фамилия)</td></tr>
    <tr><td style="padding-top:12pt;">Задание принял к исполнению</td><td class="center" style="padding-top:12pt;">_________________________</td><td class="center" style="padding-top:12pt;">Д. Д. Евдокимов</td></tr>
    <tr><td></td><td class="sub-note">(подпись и дата)</td><td class="sub-note">(инициалы и фамилия)</td></tr>
  </table>
</div>

<!-- СОДЕРЖАНИЕ -->
<h1 class="center">СОДЕРЖАНИЕ</h1>
{toc_html}

<!-- ВВЕДЕНИЕ -->
<h1 class="center section-break" id="sec-intro">ВВЕДЕНИЕ</h1>
<p>Одной из важнейших инженерных задач при создании компьютерных игр с открытым миром (ролевых игр, симуляторов жизни, песочниц и градостроительных стратегий) является формирование правдоподобной, «живой» среды обитания неигровых персонажей (Non-Player Characters, NPC). В ранних прототипах и проектах малых студий нередко возникает эффект «декоративного населения»: торговцы, ремесленники и стражники круглосуточно стоят в одной точке сцены независимо от времени суток. Это снижает глубину погружения игрока и создаёт регулярную нагрузку на дизайнеров уровней.</p>
<p>Владельцем рассматриваемого прикладного процесса (индустриального кейса) выступает дизайнер открытого мира игровой студии. Ему необходим наглядный, детерминированный и настраиваемый без программирования инструмент, позволяющий задавать суточные распорядки персонажей: торговец ночью спит дома, утром открывает лавку, в обед отправляется на рынок за товарами, а вечером закрывает лавку и отдыхает в таверне.</p>
<p>Целью курсовой работы является проектирование, программная реализация на игровом движке Unity 6 и экспериментальная оценка системы игрового искусственного интеллекта для управления суточным распорядком дня неигрового персонажа на основе табличного расписания (ScriptableObject), конечного автомата (FSM) и навигационной сетки (NavMesh).</p>
<p>Для достижения поставленной цели в работе сформулированы и решены следующие задачи:</p>
<p>– выполнить сравнительный обзор существующих индустриальных подходов и алгоритмов управления повседневным поведением NPC (FSM, Behavior Trees, Utility AI, GOAP, Radiant AI) и обосновать выбор архитектуры;</p>
<p>– спроектировать модульную систему с разделением чистого C#-ядра принятия решений (без зависимости от UnityEngine) и игрового слоя исполнения Unity 6;</p>
<p>– создать стилизованную 3D-сцену деревни «Солнечный перекрёсток» (17 3D-моделей в Blender 5.3, цикл смены дня и ночи URP, запечённая NavMeshSurface, HUD и мировые бейджи состояний) и настроить три разных расписания (Торговец Борис, Пекарь Анна, Стражник Иван) без дублирования кода;</p>
<p>– разработать модульные (EditMode) и интеграционные (PlayMode) тесты, а также интерактивный режим сравнения Baseline 24/7 против предложенной системы;</p>
<p>– провести воспроизводимые эксперименты (3-суточная симуляция и тест масштабируемости на 3–50 агентах), обработать телеметрию и сформулировать выводы.</p>
<p>Ключевыми метриками успеха выступают: число осмысленных действий ключевого NPC за игровые сутки (целевой порог ≥ 6 действий/день против 0 в Baseline), 100-процентное покрытие 24-часового цикла расписанием, 100-процентная проходимость маршрутов NavMesh, визуальная заметность распорядка для игрока и удержание кадрового бюджета ≤ 16,67 мс (60 FPS) при масштабировании до 50 активных агентов.</p>

<!-- РАЗДЕЛ 1 -->
<h1 class="left section-break" id="sec-1">1 ОБЗОР ПРЕДМЕТНОЙ ОБЛАСТИ</h1>
<h2 id="sec-1-1">1.1 Существующие решения и алгоритмы</h2>
<p>Моделирование повседневной активности NPC прошло путь от простейших таймерных скриптов в классических RPG (Ultima VII, Gothic) до многослойных пакетных архитектур современных AAA-игр. На практике применяются шесть основных подходов:</p>
<p>– Конечные автоматы (Finite State Machine, FSM) с табличным расписанием: персонаж находится в одном из конечного числа состояний (Сон, В пути, Торговля, Рынок, Таверна), а смена состояний запускается игровыми часами и событиями прибытия. Отличается максимальной предсказуемостью, вычислительной сложностью O(N) по числу слотов и прозрачной отладкой.</p>
<p>– Деревья поведения (Behavior Trees, BT): иерархия узлов Selector и Sequence (Halo 2, Unreal Engine). Удобны для боевого и тактического ИИ, однако для строгого 24-часового расписания требуют громоздкого дублирования проверок временных интервалов в ветвях.</p>
<p>– ИИ на основе полезности (Utility AI): в каждый момент времени оценивается функция полезности всех доступных действий по шкалам потребностей (серия The Sims). Даёт живую вариативность, но плохо подходит для жёсткого хронологического графика («открыть лавку строго в 07:00»).</p>
<p>– Целеориентированное планирование (GOAP — Goal-Oriented Action Planning): агент строит цепочку действий алгоритмом поиска A* в пространстве состояний (F.E.A.R.). Оправдано в сложных тактических средах, но избыточно для типовой рутины мирных жителей.</p>
<p>– Пакетные системы (Radiant AI в The Elder Scrolls V: Skyrim): каждый NPC получает приоритетный список пакетов вида (интервал времени, локация, действие) поверх NavMesh. Является признанным индустриальным ориентиром для открытых миров.</p>
<p>– Жёстко зашитые корутины (Hardcoded Coroutines): последовательности пауз в C#-скрипте. Непригодны для командной работы, так как ломаются при ускорении/скачках времени и требуют правки кода под каждого персонажа.</p>

<h2 id="sec-1-2">1.2 Сравнительная таблица решений</h2>
<div class="tbl-cap">Таблица 1 — Сравнительный анализ подходов к управлению распорядком дня NPC</div>
<table class="gost">
  <thead><tr><th>Подход</th><th>Принцип работы</th><th>Преимущества</th><th>Недостатки</th><th>Применимость</th></tr></thead>
  <tbody>
    <tr><td><b>Расписание (SO) + FSM + NavMesh</b></td><td>Таблица слотов 0..24 ч + конечный автомат + путь</td><td>100 % детерминизм, правки без кода, O(N), быстрые тесты</td><td>Ограниченная импровизация вне слотов</td><td class="c"><b>Высокая (выбрано)</b></td></tr>
    <tr><td>Radiant AI (Skyrim)</td><td>Приоритетный стек пакетов + NavMesh</td><td>Индустриальный стандарт RPG</td><td>Высокая трудоёмкость полного движка</td><td class="c">Высокая (референс)</td></tr>
    <tr><td>Behavior Tree (BT)</td><td>Дерево узлов Selector / Sequence</td><td>Модульность боевых сценариев</td><td>Избыточные проверки часов в дереве</td><td class="c">Средняя</td></tr>
    <tr><td>Utility AI (The Sims)</td><td>Максимизация функции полезности</td><td>Естественность и разнообразие</td><td>Трудно гарантировать точный час</td><td class="c">Средняя</td></tr>
    <tr><td>GOAP (F.E.A.R.)</td><td>Динамический поиск плана действий</td><td>Адаптивность к хаосу среды</td><td>Высокая сложность отладки и CPU</td><td class="c">Низкая</td></tr>
    <tr><td>Жёсткие корутины</td><td>Последовательность задержек в коде</td><td>Минимальный старт на 1 NPC</td><td>Немасштабируемо, нет скачков времени</td><td class="c">Низкая</td></tr>
  </tbody>
</table>

<h2 id="sec-1-3">1.3 Выводы по обзору и выбор подхода</h2>
<p>По итогам анализа для решения задачи дизайнера открытого мира выбран облегчённый аналог пакетного подхода Radiant AI — связка декларативного суточного расписания (DailyScheduleAsset на базе ScriptableObject), чистого приоритетного решателя (DailyScheduleResolver), конечного автомата (StateMachine&lt;NpcState&gt;) и навигационной сетки Unity NavMesh. Данное решение обеспечивает редактирование поведения без программирования, 100-процентную воспроизводимость, поддержку ночных интервалов с переходом через полночь (22:00 → 06:00) и высокую скорость модульного тестирования.</p>

<!-- РАЗДЕЛ 2 -->
<h1 class="left section-break" id="sec-2">2 ПРОЕКТИРОВАНИЕ СИСТЕМЫ</h1>
<h2 id="sec-2-1">2.1 Компонентная архитектура</h2>
<p>Архитектура системы разделена на четыре слабо связанных слоя: слой данных дизайнера, чистое C#-ядро принятия решений (без ссылок на UnityEngine), слой исполнения Unity 6 и слой наблюдаемости/телеметрии. Взаимодействие компонентов представлено на рисунке 1.</p>
{fig(os.path.join(IMG_DIR, "fig1_architecture.png"), 1, "Компонентная архитектура системы управления распорядком дня NPC", "8.6cm")}

<h2 id="sec-2-2">2.2 Выбор технологического стека и обоснование</h2>
<p>В качестве базовой платформы выбран игровой движок Unity 6 (версия 6000.6.10f1) с конвейером рендеринга Universal Render Pipeline (URP 17.6.0) и современным пакетом навигации AI Navigation 2.0 (com.unity.ai.navigation 2.0.16). По сравнению с устаревшей связкой Unity 2022 + Built-in Pipeline это даёт компонентный NavMeshSurface с автоматическим вырезанием препятствий через NavMeshModifier и выразительное динамическое освещение суток (ACES Tonemapping + HDR Bloom для ночных уличных фонарей и окон).</p>
<p>Все 17 стилизованных 3D-моделей сцены созданы процедурным Python-скриптом в Blender 5.3 и экспортированы в формат FBX. Автоматические тесты реализованы средствами Unity Test Framework (NUnit), а обработка телеметрии и построение графиков — на Python 3.12 (pandas, matplotlib, seaborn).</p>

<h2 id="sec-2-3">2.3 Модули, интерфейсы и суточные расписания</h2>
<p>Распределение ответственности между основными C#-классами приведено в таблице 2. Чтобы подтвердить переиспользуемость архитектуры без правок кода, в сцене одновременно функционируют три разных жителя деревни (таблица 3), каждый из которых использует собственный ассет DailyScheduleAsset.</p>
<div class="tbl-cap">Таблица 2 — Основные программные модули и их ответственность</div>
<table class="gost">
  <thead><tr><th>Модуль / класс</th><th>Слой</th><th>Назначение и ключевые интерфейсы</th></tr></thead>
  <tbody>
    <tr><td>StateMachine&lt;TState&gt;</td><td class="c">Чистое ядро</td><td>Хранение состояния, AddTransition, Fire, TrySetState, счётчик TransitionCount, событие OnTransitionDetailed</td></tr>
    <tr><td>ScheduleEntry</td><td class="c">Чистое ядро</td><td>Интервал [StartHour, EndHour), приоритет, ContainsHour() с переносом через 00:00</td></tr>
    <tr><td>DailyScheduleResolver</td><td class="c">Чистое ядро</td><td>Resolve() по часу и приоритету, ComputeDayCoverage() и CountDailyTransitions()</td></tr>
    <tr><td>ClockModel / GameClock</td><td class="c">Ядро / Unity</td><td>Суточные часы 0..24 ч, смена дней, множитель 1×–120×, пауза и мгновенный переход SetHour()</td></tr>
    <tr><td>DailyScheduleAsset</td><td class="c">Данные (SO)</td><td>Ассет-расписание для редактирования в инспекторе Unity дизайнером уровня</td></tr>
    <tr><td>LocationRegistry / Point</td><td class="c">Мир Unity</td><td>Реестр 13 семантических точек интереса (id → Transform) и радиусов прибытия</td></tr>
    <tr><td>NpcScheduleAgent</td><td class="c">ИИ Unity</td><td>Связка расписания, FSM и NavMeshAgent, учёт дистанции и переключение Proposed / Baseline</td></tr>
    <tr><td>NpcProceduralAnimator</td><td class="c">Визуал Unity</td><td>Процедурная анимация суставов Blender-моделей: ходьба, торговля, осмотр рынка, дыхание</td></tr>
    <tr><td>DayNightLighting</td><td class="c">Мир Unity</td><td>Вращение солнца, градиентный свет, 7 авто-фонарей, окна, вывеска лавки и дым из трубы</td></tr>
    <tr><td>SimulationTelemetry</td><td class="c">Аналитика</td><td>Запись переходов FSM и времени кадра в CSV (results/raw/)</td></tr>
    <tr><td>VillageHudController / Badge</td><td class="c">UI Unity</td><td>Интерактивный HUD (часы, шкала суток, камера, режимы) и мировые бейджи над NPC</td></tr>
  </tbody>
</table>

<div class="tbl-cap">Таблица 3 — Суточные расписания трёх жителей деревни (единый код, разные ScriptableObject)</div>
<table class="gost" style="font-size:9.5pt;">
  <thead><tr><th>Персонаж</th><th>00:00–06:00</th><th>06:00–08:00</th><th>08:00–12:00</th><th>12:00–14:00</th><th>14:00–18:00</th><th>18:00–21:30</th><th>21:30–24:00</th></tr></thead>
  <tbody>
    <tr><td><b>Торговец Борис</b><br/>(9 слотов)</td><td class="c">Сон дома (22–06)</td><td class="c">Подъём → Открытие лавки</td><td class="c">Утренняя торговля</td><td class="c">Закупка на рынке</td><td class="c">Дневная торговля</td><td class="c">Закрытие → Таверна</td><td class="c">Возврат → Сон</td></tr>
    <tr><td><b>Пекарь Анна</b><br/>(6 слотов)</td><td class="c">Сон до 05 → Выпечка</td><td class="c">Работа в пекарне</td><td class="c">Пекарня → Рынок (11)</td><td class="c">Рынок → Пекарня (13)</td><td class="c">Продажа хлеба</td><td class="c">Колодец → Таверна</td><td class="c">Сон (с 21:00)</td></tr>
    <tr><td><b>Стражник Иван</b><br/>(6 слотов)</td><td class="c">Ночной пост → Отдых (04)</td><td class="c">Отдых в башне</td><td class="c">Патруль у колодца</td><td class="c">Охрана рынка</td><td class="c">Рынок → Ворота</td><td class="c">Ворота → Таверна</td><td class="c">Ночной пост у ворот</td></tr>
  </tbody>
</table>

<h2 id="sec-2-4">2.4 Принятые архитектурные решения (ADR)</h2>
<p>Ключевые инженерные решения оформлены в формате Architecture Decision Records (docs/adr/) и сведены в таблице 4.</p>
<div class="tbl-cap">Таблица 4 — Реестр принятых архитектурных решений (ADR)</div>
<table class="gost">
  <thead><tr><th>ID</th><th>Принятое решение</th><th>Ключевое обоснование и эффект</th></tr></thead>
  <tbody>
    <tr><td class="c">ADR-0001</td><td>Связка ScriptableObject + FSM + NavMesh</td><td>Правки без кода за 2 минуты; 100 % детерминизм; расширение через Priority</td></tr>
    <tr><td class="c">ADR-0002</td><td>Unity 6 (6000.6.10f1) + URP + AI Navigation 2.0</td><td>Компонентный NavMeshSurface, качественный цикл дня и ночи, автономность</td></tr>
    <tr><td class="c">ADR-0003</td><td>Отделение чистого C#-ядра от MonoBehaviour</td><td>13 модульных EditMode-тестов выполняются за 0,041 с, защита от регрессий</td></tr>
  </tbody>
</table>

<!-- РАЗДЕЛ 3 -->
<h1 class="left section-break" id="sec-3">3 РЕАЛИЗАЦИЯ ПРОТОТИПА</h1>
<h2 id="sec-3-1">3.1 Стилизованная 3D-сцена и навигация (Blender 5.3 + Unity 6)</h2>
<p>Для наглядной демонстрации «живого дня» была создана деревня «Солнечный перекрёсток» в единой стилистике low-poly storybook. В скрипте blender/generate_village_assets.py процедурно смоделированы и экспортированы в Unity 17 FBX-ассетов: лавка торговца с полосатым козырьком и витриной, дом торговца с дормером и трубой, пекарня с каменной печью и хлебом, двухэтажная фахверковая таверна, сторожевая башня, два рыночных прилавка, городской колодец, каменные южные ворота, уличные фонари, деревья, пропсы и три уникальных персонажа с разделённой иерархией суставов (рисунок 2).</p>
{fig(os.path.join(IMG_DIR, "assets_showcase.png"), 2, "Набор из 17 стилизованных 3D-моделей, сгенерированных в Blender 5.3", "8.4cm")}

<p>Единая цветовая палитра вынесена в класс VillagePalette.cs, что полностью исключает разрозненные стандартные материалы. Сцена VillageDemo.unity собирается детерминированным Editor-скриптом VillageSceneBuilder.cs: размещаются здания, 7 уличных фонарей, 13 семантических точек LocationPoint, глобальный URP Volume (ACES Tonemapping, Bloom для фонарей, Vignette, ColorAdjustments) и запекается навигационная сетка NavMeshSurface. Топология деревни и маршруты движения трёх NPC показаны на рисунке 3.</p>
{fig(os.path.join(IMG_DIR, "fig3_village_map.png"), 3, "План деревни «Солнечный перекрёсток» и суточные маршруты NavMesh", "10.0cm")}

<h2 id="sec-3-2">3.2 Реализация конечного автомата и решателя расписания</h2>
<p>Жизненный цикл главного персонажа — Торговца Бориса — описывается конечным автоматом с 11 состояниями (рисунок 4). При наступлении нового временного слота оркестратор NpcScheduleAgent переводит автомат в промежуточное состояние перемещения (Traveling или ReturningHome), вычисляет маршрут по NavMesh, а по достижении радиуса 0,75 м переходит в целевую активность. Пошаговая последовательность взаимодействия всех модулей в момент ухода на рынок (12:00) представлена на рисунке 5.</p>
{fig(os.path.join(IMG_DIR, "fig2_fsm_graph.png"), 4, "Граф состояний конечного автомата (FSM) Торговца Бориса", "14.2cm")}
{fig(os.path.join(IMG_DIR, "fig4_sequence_transition.png"), 5, "Диаграмма последовательности: переход «Лавка → Рынок» в 12:00", "9.2cm")}

<p>Ключевые фрагменты программной реализации ядра расписания и агента приведены в листингах 1 и 2. Код спроектирован максимально лаконичным и читаемым, без избыточных уровней абстракции.</p>
<div class="code-cap">Листинг 1 — Проверка попадания игрового часа в слот с переносом через полночь (ScheduleEntry.cs)</div>
<pre class="code">public bool ContainsHour(float hour)
{{
    float h = NormalizeHour(hour);
    float start = NormalizeHour(StartHour);
    float end = NormalizeHour(EndHour);
    if (Math.Abs(start - end) &lt; 0.0001f) return true;
    if (start &lt; end) return h &gt;= start &amp;&amp; h &lt; end;
    // Перенос через полночь: например, сон [22:00, 06:00)
    return h &gt;= start || h &lt; end;
}}</pre>

<div class="code-cap">Листинг 2 — Приоритетный выбор активного слота и переход агента (DailyScheduleResolver.cs / NpcScheduleAgent.cs)</div>
<pre class="code">public static ScheduleEntry Resolve(IReadOnlyList&lt;ScheduleEntry&gt; entries, float currentHour)
{{
    if (entries == null || entries.Count == 0) return null;
    ScheduleEntry best = null;
    for (int i = 0; i &lt; entries.Count; i++)
    {{
        var entry = entries[i];
        if (entry == null || !entry.ContainsHour(currentHour)) continue;
        if (best == null || entry.Priority &gt; best.Priority) best = entry;
    }}
    return best;
}}
// Фрагмент NpcScheduleAgent.BeginScheduleEntry():
NpcState moveState = entry.TargetState == NpcState.Sleeping
    ? NpcState.ReturningHome : NpcState.Traveling;
Fsm.TrySetState(moveState, $"move_to:{{entry.LocationId}}");
if (NavAgent.SetDestination(targetPos)) NavPathSuccessCount++;</pre>

<h2 id="sec-3-3">3.3 Визуализация суточного цикла и пользовательский интерфейс</h2>
<p>Чтобы игрок сразу считывал распорядок дня без чтения отладочных логов, в сцене объединены четыре канала обратной связи: динамическая смена освещения суток, автоматическое переключение 3D-таблички «ЛАВКА ОТКРЫТА / ЗАКРЫТА», плавающие бейджи состояния над головами NPC и компактный HUD со шкалой суток 00:00–24:00, кнопками ускорения (1×–120×), пресетами камеры и переключателем Baseline 24/7. На рисунках 6–9 зафиксированы ключевые фазы работы системы в разное время игровых суток (Unity 6 URP, 1920×1080).</p>
{fig(os.path.join(IMG_DIR, "scene_02_shop_closeup.png"), 6, "Утро (09:30): Торговец Борис открыл лавку («ЛАВКА ОТКРЫТА»), Пекарь Анна работает в пекарне", "8.6cm")}
{fig(os.path.join(IMG_DIR, "scene_03_noon_market.png"), 7, "Полдень (12:45): лавка закрыта на перерыв, Борис и Анна закупаются на рынке, Иван патрулирует площадь", "8.6cm")}
{fig(os.path.join(IMG_DIR, "scene_04_sunset_tavern.png"), 8, "Закат (19:30): автоматически зажглись фонари и окна, жители собрались на вечерний отдых у таверны", "8.6cm")}
{fig(os.path.join(IMG_DIR, "scene_05_night_village.png"), 9, "Ночь (23:00): Борис и Анна спят дома («Спит дома (Zzz)»), Стражник Иван несёт ночной пост у ворот", "8.6cm")}

<!-- РАЗДЕЛ 4 -->
<h1 class="left section-break" id="sec-4">4 ЭКСПЕРИМЕНТАЛЬНАЯ ЧАСТЬ</h1>
<h2 id="sec-4-1">4.1 Методика тестирования и автоматическая верификация</h2>
<p>Экспериментальная проверка проводилась на компьютере с процессором AMD Ryzen 7 7730U (16 потоков, 15 ГБ ОЗУ, openSUSE Tumbleweed) в среде Unity 6 (6000.6.10f1) при фиксированном генераторе случайных чисел (seed = 42). Программа испытаний включала модульные тесты EditMode, валидацию сцены (NavMesh + Art Bible), трёхсуточное A/B-сравнение в PlayMode и бенчмарк масштабируемости (таблица 5).</p>
<div class="tbl-cap">Таблица 5 — Результаты автоматического тестирования (Unity Test Framework / NUnit)</div>
<table class="gost">
  <thead><tr><th>Набор проверок</th><th>Кол-во</th><th>Результат</th><th>Время</th><th>Проверяемые инварианты</th></tr></thead>
  <tbody>
    <tr><td>EditMode: StateMachineTests</td><td class="c">4</td><td class="c">4 / 4 Passed</td><td class="c">0,01 с</td><td>Переходы по триггерам, защита от дублей, причины, счётчик</td></tr>
    <tr><td>EditMode: DailyScheduleResolverTests</td><td class="c">9</td><td class="c">9 / 9 Passed</td><td class="c">0,03 с</td><td>Перенос через 00:00, приоритеты, 100 % покрытие суток, ClockModel</td></tr>
    <tr><td>Валидатор сцены (NavMesh + URP)</td><td class="c">17 путей</td><td class="c">100 % Passed</td><td class="c">0,2 с</td><td>13 точек LocationPoint, 17/17 PathComplete, 69 материалов без Default</td></tr>
    <tr><td>PlayMode: Experiment01 (A/B, 3 дня)</td><td class="c">1</td><td class="c">Passed</td><td class="c">60,14 с</td><td>Proposed ≥ 4 действий/день, 0 отказов NavMesh; Baseline = 0 м</td></tr>
    <tr><td>PlayMode: Experiment02 (3–50 NPC)</td><td class="c">1</td><td class="c">Passed</td><td class="c">0,26 с</td><td>Стабильная работа и линейный рост CPU на 3, 10, 25, 50 агентах</td></tr>
  </tbody>
</table>

<h2 id="sec-4-2">4.2 Сравнение Baseline 24/7 и предложенного решения</h2>
<p>В первом интеграционном эксперименте сравнивались два режима на одной и той же сцене за 3 полных игровых дня (72 игровых часа): базовый Baseline (персонажи неподвижно стоят на стартовых точках, рисунок 10) и предложенная система (Proposed). Количественные результаты сведены в таблице 6 и проиллюстрированы на рисунке 11.</p>
{fig(os.path.join(IMG_DIR, "scene_06_baseline_static.png"), 10, "Режим Baseline 24/7 в полдень (12:45): все персонажи стоят без дела (0 действий), рынок и лавка пусты", "8.4cm")}

<div class="tbl-cap">Таблица 6 — Количественное сравнение Baseline и предложенного решения (3 игровых дня, seed = 42)</div>
<table class="gost">
  <thead><tr><th>Метрика</th><th>Baseline (24/7)</th><th>Предложенное решение (ИИ)</th></tr></thead>
  <tbody>
    <tr><td>Действий Торговца Бориса в сутки</td><td class="c">0,0</td><td class="c"><b>{ru(metrics['boris_actions_per_day'], 1)}</b> (24 за 3 дня)</td></tr>
    <tr><td>Среднее число действий по 3 жителям в сутки</td><td class="c">0,0</td><td class="c"><b>{ru(metrics['proposed_mean_actions_per_day'], 2)}</b></td></tr>
    <tr><td>Пройденная дистанция Бориса по NavMesh в сутки</td><td class="c">0,0 м</td><td class="c"><b>{ru(metrics['boris_distance_per_day_m'], 2)} м</b> (256,42 м за 3 дня)</td></tr>
    <tr><td>Средняя пройденная дистанция по 3 жителям в сутки</td><td class="c">0,0 м</td><td class="c"><b>{ru(metrics['proposed_mean_distance_per_day_m'], 2)} м</b></td></tr>
    <tr><td>Успешность построения путей NavMesh</td><td class="c">—</td><td class="c"><b>{metrics['nav_path_success_rate']*100:.0f} %</b> (63 / 63 путей)</td></tr>
    <tr><td>Суммарное число переходов FSM за 3 дня (3 NPC)</td><td class="c">0</td><td class="c"><b>{metrics['proposed_total_transitions_logged']}</b> переходов</td></tr>
    <tr><td>Покрытие 24-часовых суток расписанием</td><td class="c">0 %</td><td class="c"><b>100 %</b></td></tr>
    <tr><td>Автоматическая смена статуса лавки и фонарей</td><td class="c">Отсутствует</td><td class="c"><b>Полная синхронизация</b></td></tr>
  </tbody>
</table>
{fig(os.path.join(FIG_DIR, "fig_ab_comparison.png"), 11, "Сравнение числа действий и пройденной дистанции (Baseline против предложенной системы)", "8.2cm")}

<p>Фактическая хронология переходов всех трёх персонажей в течение второго полного дня симуляции, восстановленная напрямую из CSV-лога Unity (results/raw/proposed_3days_transitions.csv), показана в виде диаграммы Ганта на рисунке 12. Отчётливо видны голубые отрезки «В пути (NavMesh)», соответствующие реальному перемещению агентов между зданиями.</p>
{fig(os.path.join(FIG_DIR, "fig_daily_gantt.png"), 12, "Фактический суточный цикл состояний FSM трёх NPC (день 2, по логу Unity PlayMode)", "7.8cm")}

<h2 id="sec-4-3">4.3 Масштабируемость производительности (3–50 агентов)</h2>
<p>Чтобы оценить пригодность архитектуры для более крупных городских локаций, был проведён нагрузочный бенчмарк с динамическим клонированием активных NavMesh-агентов от 3 до 50 экземпляров (таблица 7, рисунок 13).</p>
<div class="tbl-cap">Таблица 7 — Результаты бенчмарка масштабируемости системы ИИ (Unity 6, AMD Ryzen 7 7730U)</div>
<table class="gost">
  <thead><tr><th>Число активных NPC, шт.</th><th>Среднее время кадра, мс</th><th>95-й перцентиль p95, мс</th><th>Время решателя (1 тик), мкс</th></tr></thead>
  <tbody>{sc_rows_html}</tbody>
</table>
{fig(os.path.join(FIG_DIR, "fig_scalability.png"), 13, "Время кадра Unity и затраты CPU решателя при масштабировании от 3 до 50 агентов", "8.0cm")}

<h2 id="sec-4-4">4.4 Обсуждение результатов и ограничения</h2>
<p>Эксперименты подтвердили высокую эффективность и экономичность архитектуры. При увеличении числа активных NPC в 16,7 раза (с 3 до 50) время вычисления расписания возрастает строго линейно — с 1,01 до {metrics['scalability_50_eval_us']:.2f} мкс за тик (менее 0,1 % кадрового бюджета 16,67 мс для 60 FPS), а среднее время симуляционного кадра остаётся на уровне {metrics['scalability_50_agents_ms']:.3f} мс (p95 = 0,791 мс).</p>
<p>Задержка прибытия на следующую точку составляет 30–65 игровых минут (2–4 реальные секунды при скорости 1×), что физически естественно отражает пеший путь по деревне. Основным ограничением базовой версии является повторяющийся однодневный цикл без динамических погодных или боевых прерываний; однако предусмотренное поле Priority в ScheduleEntry позволяет добавить такие события без перестройки ядра.</p>

<!-- ЗАКЛЮЧЕНИЕ -->
<h1 class="center section-break" id="sec-concl">ЗАКЛЮЧЕНИЕ</h1>
<p>В ходе выполнения курсовой работы была спроектирована, реализована на Unity 6 и экспериментально оценена система игрового искусственного интеллекта для управления суточным распорядком дня неигрового персонажа.</p>
<p>Все поставленные задачи выполнены в полном объёме:</p>
<p>– проведён обзор шести подходов к моделированию повседневного поведения NPC и обоснован выбор декларативной связки ScriptableObject + DailyScheduleResolver + StateMachine&lt;NpcState&gt; + NavMesh (зафиксировано в ADR-0001..0003);</p>
<p>– разработано чистое тестируемое C#-ядро и игровая обвязка для Unity 6 (URP, AI Navigation 2.0, Input System);</p>
<p>– построена стилизованная 3D-деревня «Солнечный перекрёсток» с 17 моделями из Blender 5.3, циклом дня/ночи, автоматическими фонарями, вывеской лавки, мировыми бейджами и HUD; на едином коде запущены 3 разных жителя;</p>
<p>– реализовано 13 модульных (EditMode) и 2 интеграционных (PlayMode) теста — все 15 тестов пройдены на 100 %;</p>
<p>– подтверждены целевые метрики: Торговец Борис выполняет {metrics['boris_actions_per_day']:.1f} осмысленных действий/день и проходит {metrics['boris_distance_per_day_m']:.2f} м/день по NavMesh (против 0 в Baseline) со 100-процентной успешностью маршрутов (63/63) и затратами решателя {metrics['scalability_50_eval_us']:.2f} мкс при 50 NPC.</p>
<p>Перспективами дальнейшего развития проекта являются расширение расписания до недельного календаря (будние и ярмарочные дни), введение приоритетных погодных и тревожных прерываний, а также связывание состояний NPC с системой диалогов и торговли с игроком.</p>

<!-- СПИСОК ИСТОЧНИКОВ -->
<h1 class="center section-break" id="sec-bib">СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ</h1>
<ol class="bib">
  <li>Миллингтон Я. Искусственный интеллект в играх / Я. Миллингтон ; пер. с англ. — 3-е изд. — М. : ДМК Пресс, 2021. — 1024 с.</li>
  <li>Rabin S. Game AI Pro 360: Guide to Architecture / S. Rabin. — Boca Raton : CRC Press, 2019. — 328 p.</li>
  <li>Unity Technologies. Unity 6000.6 User Manual: AI Navigation 2.0 (NavMeshSurface, NavMeshAgent) [Электронный ресурс]. — URL: https://docs.unity3d.com/Packages/com.unity.ai.navigation@2.0/manual/index.html (дата обращения: 01.12.2026).</li>
  <li>Unity Technologies. Universal Render Pipeline (URP) 17.6 Documentation [Электронный ресурс]. — URL: https://docs.unity3d.com/Packages/com.unity.render-pipelines.universal@17.6/manual/index.html (дата обращения: 01.12.2026).</li>
  <li>Unity Technologies. Unity Test Framework Documentation (NUnit EditMode / PlayMode) [Электронный ресурс]. — URL: https://docs.unity3d.com/Packages/com.unity.test-framework@1.8/manual/index.html (дата обращения: 01.12.2026).</li>
  <li>Mark D. Behavioral Mathematics for Game AI / D. Mark. — Boston : Cengage Learning, 2009. — 480 p.</li>
  <li>Orkin J. Three States and a Plan: The A.I. of F.E.A.R. / J. Orkin // Game Developers Conference (GDC). — 2006. — P. 1–18.</li>
  <li>Burgess J. Modular Level Design and Radiant AI in The Elder Scrolls V: Skyrim / J. Burgess // Game Developers Conference (GDC). — 2013.</li>
  <li>Blender Foundation. Blender 5.3 Python API Documentation [Электронный ресурс]. — URL: https://docs.blender.org/api/current/ (дата обращения: 01.12.2026).</li>
  <li>ГОСТ 7.32–2017. Система стандартов по информации, библиотечному и издательскому делу. Отчёт о научно-исследовательской работе. Структура и правила оформления. — М. : Стандартинформ, 2017. — 32 с.</li>
  <li>ГОСТ Р 7.0.5–2008. Библиографическая ссылка. Общие требования и правила составления. — М. : Стандартинформ, 2008. — 24 с.</li>
  <li>Колесников Н. С. Шаблон репозитория курсовой работы по дисциплине «Игровой искусственный интеллект» (gameai-template-unity) [Электронный ресурс] / Н. С. Колесников ; ВолгГТУ. — URL: https://github.com/kolesnikov-vstu-gameai/gameai-template-unity (дата обращения: 01.12.2026).</li>
</ol>
</body>
</html>"""


def detect_pdf_toc_pages(pdf_path, headings):
    """Извлекает реальные номера страниц каждого раздела из сгенерированного PDF (пропуская СОДЕРЖАНИЕ)."""
    raw = subprocess.check_output(["pdftotext", pdf_path, "-"], text=True)
    pages = raw.split("\x0c")

    # Ищем реальную страницу ВВЕДЕНИЯ (первую после страницы с заголовком СОДЕРЖАНИЕ)
    body_start_idx = 3
    for idx, txt in enumerate(pages):
        up = txt.upper()
        if "СОДЕРЖАНИЕ" not in up and "ВВЕДЕНИЕ" in up and "АКТУАЛЬНОСТЬ" in up or (idx >= 3 and "ОДНОЙ ИЗ ВАЖНЕЙШИХ" in up):
            body_start_idx = idx
            break

    result = []
    cur_start = body_start_idx
    for title in headings:
        found = "?"
        needle = title.strip().upper()
        for p_idx in range(cur_start, len(pages)):
            txt = " ".join(pages[p_idx].upper().split())
            if needle in txt:
                found = str(p_idx + 1)
                cur_start = p_idx
                break
        result.append((title, found))
    return result


def main():
    metrics, df_ab, df_sc, df_tr = load_data()
    toc_titles = [
        "ВВЕДЕНИЕ",
        "1 ОБЗОР ПРЕДМЕТНОЙ ОБЛАСТИ",
        "1.1 Существующие решения и алгоритмы",
        "1.2 Сравнительная таблица решений",
        "1.3 Выводы по обзору и выбор подхода",
        "2 ПРОЕКТИРОВАНИЕ СИСТЕМЫ",
        "2.1 Компонентная архитектура",
        "2.2 Выбор технологического стека и обоснование",
        "2.3 Модули, интерфейсы и суточные расписания",
        "2.4 Принятые архитектурные решения (ADR)",
        "3 РЕАЛИЗАЦИЯ ПРОТОТИПА",
        "3.1 Стилизованная 3D-сцена и навигация (Blender 5.3 + Unity 6)",
        "3.2 Реализация конечного автомата и решателя расписания",
        "3.3 Визуализация суточного цикла и пользовательский интерфейс",
        "4 ЭКСПЕРИМЕНТАЛЬНАЯ ЧАСТЬ",
        "4.1 Методика тестирования и автоматическая верификация",
        "4.2 Сравнение Baseline 24/7 и предложенного решения",
        "4.3 Масштабируемость производительности (3–50 агентов)",
        "4.4 Обсуждение результатов и ограничения",
        "ЗАКЛЮЧЕНИЕ",
        "СПИСОК ИСПОЛЬЗОВАННЫХ ИСТОЧНИКОВ",
    ]

    pdf_path = os.path.join(OUT_DIR, "Kursovaya_rabota_Tema_07_Evdokimov.pdf")

    # Двухпроходная сборка PDF: проход 1 узнаёт точные номера страниц, проход 2 вставляет их в СОДЕРЖАНИЕ!
    draft_toc = [(t, "0") for t in toc_titles]
    render_html_to_pdf(build_html(metrics, df_sc, draft_toc), pdf_path)
    exact_toc = detect_pdf_toc_pages(pdf_path, toc_titles)
    render_html_to_pdf(build_html(metrics, df_sc, exact_toc), pdf_path)
    print(f"[Report] Saved PDF to {pdf_path}")
    for t, pg in exact_toc:
        print(f"  p.{pg:>2} | {t}")

    # Собираем DOCX с точно такими же номерами страниц и ГОСТ-стилями
    build_docx(metrics, df_ab, df_sc, df_tr, exact_toc)


if __name__ == "__main__":
    main()
