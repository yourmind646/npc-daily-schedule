#!/usr/bin/env python3
"""
Генератор премиальной презентации к защите курсовой работы (12 слайдов, 16:9)
в стиле GDC / AAA Game AI Keynote (тёмная палитра деревни «Солнечный перекрёсток»,
кастомные dark-mode графики, зацикленная GIF-демонстрация из Unity 6, QR-коды,
нативные OOXML-переходы, плавные каскадные анимации и заметки докладчика).

Выход: docs/defense/Presentation_Tema_09_Evdokimov.pptx
"""

import json
import os
from PIL import Image
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls, qn

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
IMG_DIR = os.path.join(REPO_ROOT, "docs", "img")
MEDIA_DIR = os.path.join(REPO_ROOT, "docs", "defense", "media")
OUT_DIR = os.path.join(REPO_ROOT, "docs", "defense")
os.makedirs(OUT_DIR, exist_ok=True)

# Палитра GDC Keynote (гармонирована с VillagePalette.cs)
C_BG        = RGBColor(0x0E, 0x13, 0x1D)
C_CARD      = RGBColor(0x15, 0x1D, 0x2B)
C_CARD_ALT  = RGBColor(0x1A, 0x24, 0x36)
C_CARD_DEEP = RGBColor(0x10, 0x16, 0x22)
C_BORDER    = RGBColor(0x28, 0x36, 0x4E)
C_TERRA     = RGBColor(0xE8, 0x6F, 0x4B)
C_GOLD      = RGBColor(0xF2, 0xB4, 0x41)
C_CYAN      = RGBColor(0x38, 0xBD, 0xF8)
C_EMERALD   = RGBColor(0x34, 0xD3, 0x99)
C_CRIMSON   = RGBColor(0xF4, 0x3F, 0x5E)
C_VIOLET    = RGBColor(0xA7, 0x8B, 0xFA)
C_TEXT      = RGBColor(0xF1, 0xF5, 0xF9)
C_TEXT_SUB  = RGBColor(0xCB, 0xD5, 0xE1)
C_TEXT_MUTE = RGBColor(0x94, 0xA3, 0xB8)
C_DARK_TXT  = RGBColor(0x0F, 0x17, 0x2A)

FONT_HEAD = "Noto Sans"
FONT_BODY = "Noto Sans"
TOTAL_SLIDES = 12


def load_metrics():
    path = os.path.join(REPO_ROOT, "results", "summary_metrics.json")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


# =============================================================================
# OOXML: Нативные переходы слайдов (<p:transition>) и каскадные анимации (<p:timing>)
# Строгий порядок ISO/IEC 29500-1 §19.3.1.38: cSld -> clrMapOvr -> transition -> timing -> extLst
# =============================================================================
def _insert_slide_child(slide, elem, after_tags):
    sld = slide.element
    # Удаляем существующий тег с таким же именем, если есть
    existing = sld.find(elem.tag)
    if existing is not None:
        sld.remove(existing)

    insert_idx = len(sld)
    for tag in ("p:extLst",):
        node = sld.find(qn(tag))
        if node is not None:
            insert_idx = min(insert_idx, list(sld).index(node))

    # Ищем последний подходящий предшественник
    last_pred_idx = -1
    for tag in after_tags:
        node = sld.find(qn(tag))
        if node is not None:
            last_pred_idx = max(last_pred_idx, list(sld).index(node))

    if last_pred_idx >= 0:
        sld.insert(last_pred_idx + 1, elem)
    else:
        sld.insert(insert_idx, elem)


def add_slide_transition(slide, kind="fade", spd="med"):
    """Добавляет валидный OOXML-переход слайда (PowerPoint / WPS / Impress / Slides)."""
    if kind == "push_right":
        inner = '<p:push dir="r"/>'
    elif kind == "wipe_right":
        inner = '<p:wipe dir="r"/>'
    elif kind == "cover_up":
        inner = '<p:cover dir="u"/>'
    else:
        inner = '<p:fade thruBlk="0"/>'

    xml = f'<p:transition {nsdecls("p")} spd="{spd}">{inner}</p:transition>'
    _insert_slide_child(slide, parse_xml(xml), after_tags=("p:cSld", "p:clrMapOvr"))


def add_staggered_animations(slide, anim_items):
    """
    Добавляет плавную автоматическую каскадную хореографию появления элементов при открытии слайда.
    anim_items: список кортежей (shape, effect, delay_ms, dur_ms)
      effect: "float_up" | "fade" | "wipe_right"
    Запускается автоматически сразу при переходе на слайд (afterEffect + withEffect),
    чтобы на защите не приходилось делать по 6 лишних кликов на каждом слайде.
    """
    if not anim_items:
        return

    # Убираем дубликаты spid, сохраняя порядок
    seen = set()
    items = []
    for sh, eff, delay, dur in anim_items:
        if sh is None:
            continue
        spid = sh.shape_id
        if spid in seen:
            continue
        seen.add(spid)
        items.append((spid, eff, int(delay), int(dur)))
    if not items:
        return

    cid = 1

    def next_id():
        nonlocal cid
        v = cid
        cid += 1
        return v

    root_id = next_id()       # 1
    main_seq_id = next_id()   # 2
    click_grp_id = next_id()  # 3

    effect_pars = []
    bld_entries = []

    for idx, (spid, eff, delay_ms, dur_ms) in enumerate(items):
        wrap_id = next_id()
        eff_id = next_id()
        set_id = next_id()
        node_type = "afterEffect" if idx == 0 else "withEffect"

        if eff == "wipe_right":
            preset_id, preset_sub = 22, 8
            bhvr_xml = f"""
                <p:animEffect transition="in" filter="wipe(left)">
                  <p:cBhvr>
                    <p:cTn id="{next_id()}" dur="{dur_ms}" fill="hold"/>
                    <p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>
                  </p:cBhvr>
                </p:animEffect>"""
        elif eff == "float_up":
            preset_id, preset_sub = 42, 0
            bhvr_xml = f"""
                <p:animEffect transition="in" filter="fade">
                  <p:cBhvr>
                    <p:cTn id="{next_id()}" dur="{dur_ms}" fill="hold"/>
                    <p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>
                  </p:cBhvr>
                </p:animEffect>
                <p:anim calcmode="lin" valueType="num">
                  <p:cBhvr additive="base">
                    <p:cTn id="{next_id()}" dur="{dur_ms}" decel="100000" fill="hold"/>
                    <p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>
                    <p:attrNameLst><p:attrName>ppt_y</p:attrName></p:attrNameLst>
                  </p:cBhvr>
                  <p:tavLst>
                    <p:tav tm="0"><p:val><p:strVal val="#ppt_y+0.032"/></p:val></p:tav>
                    <p:tav tm="100000"><p:val><p:strVal val="#ppt_y"/></p:val></p:tav>
                  </p:tavLst>
                </p:anim>"""
        else:
            preset_id, preset_sub = 10, 0
            bhvr_xml = f"""
                <p:animEffect transition="in" filter="fade">
                  <p:cBhvr>
                    <p:cTn id="{next_id()}" dur="{dur_ms}" fill="hold"/>
                    <p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>
                  </p:cBhvr>
                </p:animEffect>"""

        par_xml = f"""
            <p:par>
              <p:cTn id="{wrap_id}" fill="hold">
                <p:stCondLst><p:cond delay="{delay_ms}"/></p:stCondLst>
                <p:childTnLst>
                  <p:par>
                    <p:cTn id="{eff_id}" presetID="{preset_id}" presetClass="entr" presetSubtype="{preset_sub}"
                           fill="hold" grpId="0" nodeType="{node_type}">
                      <p:stCondLst><p:cond delay="0"/></p:stCondLst>
                      <p:childTnLst>
                        <p:set>
                          <p:cBhvr>
                            <p:cTn id="{set_id}" dur="1" fill="hold">
                              <p:stCondLst><p:cond delay="0"/></p:stCondLst>
                            </p:cTn>
                            <p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl>
                            <p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst>
                          </p:cBhvr>
                          <p:to><p:strVal val="visible"/></p:to>
                        </p:set>
                        {bhvr_xml}
                      </p:childTnLst>
                    </p:cTn>
                  </p:par>
                </p:childTnLst>
              </p:cTn>
            </p:par>"""
        effect_pars.append(par_xml)
        bld_entries.append(f'<p:bldP spid="{spid}" grpId="0"/>')

    timing_xml = f"""
    <p:timing {nsdecls("p")}>
      <p:tnLst>
        <p:par>
          <p:cTn id="{root_id}" dur="indefinite" restart="never" nodeType="tmRoot">
            <p:childTnLst>
              <p:seq concurrent="1" nextAc="seek">
                <p:cTn id="{main_seq_id}" dur="indefinite" nodeType="mainSeq">
                  <p:childTnLst>
                    <p:par>
                      <p:cTn id="{click_grp_id}" fill="hold">
                        <p:stCondLst><p:cond delay="0"/></p:stCondLst>
                        <p:childTnLst>
                          {''.join(effect_pars)}
                        </p:childTnLst>
                      </p:cTn>
                    </p:par>
                  </p:childTnLst>
                </p:cTn>
                <p:prevCondLst>
                  <p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond>
                </p:prevCondLst>
                <p:nextCondLst>
                  <p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond>
                </p:nextCondLst>
              </p:seq>
            </p:childTnLst>
          </p:cTn>
        </p:par>
      </p:tnLst>
      <p:bldLst>
        {''.join(bld_entries)}
      </p:bldLst>
    </p:timing>"""
    _insert_slide_child(slide, parse_xml(timing_xml), after_tags=("p:cSld", "p:clrMapOvr", "p:transition"))


def add_notes(slide, text):
    notes = slide.notes_slide
    notes.notes_text_frame.text = text


# =============================================================================
# Примитивы дизайн-системы
# =============================================================================
def set_full_bg_image(slide, img_path):
    slide.shapes.add_picture(img_path, Inches(0), Inches(0), Inches(13.333), Inches(7.5))


def add_rect(slide, left, top, width, height, fill_color, border_color=None, border_pt=1.0, rounded=False, radius=0.05):
    shape_type = MSO_SHAPE.ROUNDED_RECTANGLE if rounded else MSO_SHAPE.RECTANGLE
    sh = slide.shapes.add_shape(shape_type, Inches(left), Inches(top), Inches(width), Inches(height))
    if rounded:
        sh.adjustments[0] = radius
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill_color
    if border_color is not None:
        sh.line.color.rgb = border_color
        sh.line.width = Pt(border_pt)
    else:
        sh.line.fill.background()
    return sh


def add_pill(slide, left, top, width, height, text, bg_color, text_color=C_TEXT, border_color=None, font_size=10.5, bold=True):
    sh = add_rect(slide, left, top, width, height, bg_color, border_color=border_color, border_pt=1.0, rounded=True, radius=0.5)
    tf = sh.text_frame
    tf.word_wrap = False
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = Inches(0.08)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    p.text = text
    p.font.name = FONT_HEAD
    p.font.size = Pt(font_size)
    p.font.bold = bold
    p.font.color.rgb = text_color
    return sh


def add_text(slide, left, top, width, height, text, size=14, color=C_TEXT, bold=False, align=PP_ALIGN.LEFT, font_name=FONT_BODY, line_spacing=1.18):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for idx, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.alignment = align
        p.text = line
        p.font.name = font_name
        p.font.size = Pt(size)
        p.font.bold = bold
        p.font.color.rgb = color
        p.line_spacing = line_spacing
    return tb


def add_rich_bullets(slide, left, top, width, height, items, font_size=13.5, space_after=8, bullet_color=C_TERRA):
    """items: список (lead_bold, rest_text) — жирный тезис + пояснение без «стен текста»."""
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for idx, (lead, body) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = 1.22

        r0 = p.add_run()
        r0.text = "▸  "
        r0.font.name = FONT_HEAD
        r0.font.size = Pt(font_size)
        r0.font.bold = True
        r0.font.color.rgb = bullet_color

        if lead:
            r1 = p.add_run()
            r1.text = lead + " "
            r1.font.name = FONT_HEAD
            r1.font.size = Pt(font_size)
            r1.font.bold = True
            r1.font.color.rgb = C_TEXT

        r2 = p.add_run()
        r2.text = body
        r2.font.name = FONT_BODY
        r2.font.size = Pt(font_size)
        r2.font.color.rgb = C_TEXT_SUB
    return tb


def add_picture_fit(slide, img_path, left, top, max_w, max_h):
    with Image.open(img_path) as im:
        iw, ih = im.size
    ratio = iw / ih
    box_ratio = max_w / max_h
    if ratio > box_ratio:
        w = max_w
        h = max_w / ratio
    else:
        h = max_h
        w = max_h * ratio
    cx = left + (max_w - w) / 2.0
    cy = top + (max_h - h) / 2.0
    return slide.shapes.add_picture(img_path, Inches(cx), Inches(cy), Inches(w), Inches(h))


def add_chrome(slide, section_tag, title_text, subtitle_text, page_num, accent=C_TERRA):
    """Единый премиальный каркас контентных слайдов (фон + прогресс-бар + заголовок + футер)."""
    set_full_bg_image(slide, os.path.join(MEDIA_DIR, "bg_dark_ambient.png"))

    # Верхний тонкий прогресс-бар презентации
    add_rect(slide, 0, 0, 13.333, 0.06, RGBColor(0x1E, 0x29, 0x3B))
    prog_w = 13.333 * (page_num / TOTAL_SLIDES)
    add_rect(slide, 0, 0, prog_w, 0.06, accent)

    # Бейдж секции + заголовок
    pill = add_pill(slide, 0.55, 0.24, 2.35, 0.30, section_tag.upper(), RGBColor(0x1E, 0x29, 0x3B), accent, border_color=accent, font_size=9.0)
    t_sh = add_text(slide, 0.55, 0.59, 12.23, 0.46, title_text, size=23.5, color=C_TEXT, bold=True, font_name=FONT_HEAD)
    s_sh = add_text(slide, 0.55, 1.07, 12.23, 0.32, subtitle_text, size=12.5, color=C_TEXT_MUTE)

    # Тонкая линия-разделитель футера
    add_rect(slide, 0.55, 7.06, 12.23, 0.015, RGBColor(0x23, 0x30, 0x45))
    add_text(slide, 0.55, 7.13, 9.5, 0.26, "ВолгГТУ · ФЭВТ · ИИИ · Тема № 9 · Евдокимов Д. Д. (ИВТ-465)", size=9.5, color=C_TEXT_MUTE)
    add_text(slide, 11.4, 7.13, 1.38, 0.26, f"{page_num:02d}  /  {TOTAL_SLIDES:02d}", size=10.0, color=accent, bold=True, align=PP_ALIGN.RIGHT)
    return pill, t_sh, s_sh


def add_accent_card(slide, left, top, width, height, accent=C_TERRA, fill=C_CARD, top_bar=True, left_bar=False):
    card = add_rect(slide, left, top, width, height, fill, border_color=C_BORDER, border_pt=1.0, rounded=True, radius=0.04)
    if top_bar:
        add_rect(slide, left + 0.14, top, width - 0.28, 0.055, accent)
    if left_bar:
        add_rect(slide, left, top + 0.14, 0.065, height - 0.28, accent)
    return card


def set_cell_borders(cell, hex_color="28364E", width_emu=9525):
    """Задаёт тонкие тёмные границы ячеек таблицы вместо резких белых по умолчанию."""
    tcPr = cell._tc.get_or_add_tcPr()
    for tag in ("a:lnL", "a:lnR", "a:lnT", "a:lnB"):
        old = tcPr.find(qn(tag))
        if old is not None:
            tcPr.remove(old)
        ln = parse_xml(
            f'<{tag} {nsdecls("a")} w="{width_emu}" cap="flat" cmpd="sng" algn="ctr">'
            f'<a:solidFill><a:srgbClr val="{hex_color}"/></a:solidFill>'
            f'<a:prstDash val="solid"/></{tag}>'
        )
        tcPr.append(ln)


def add_kpi_card(slide, left, top, width, height, value, label, sublabel, accent):
    card = add_accent_card(slide, left, top, width, height, accent=accent, fill=C_CARD, top_bar=True)
    v_sh = add_text(slide, left + 0.16, top + 0.16, width - 0.32, 0.52, value, size=27, color=accent, bold=True, font_name=FONT_HEAD)
    l_sh = add_text(slide, left + 0.16, top + 0.68, width - 0.32, 0.28, label, size=11.5, color=C_TEXT, bold=True)
    s_sh = add_text(slide, left + 0.16, top + 0.94, width - 0.32, 0.26, sublabel, size=9.8, color=C_TEXT_MUTE)
    return [card, v_sh, l_sh, s_sh]


# =============================================================================
# Сборка всех 12 слайдов
# =============================================================================
def build_presentation():
    m = load_metrics()
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # =========================================================================
    # СЛАЙД 1: Кинематографичный титул (Full-bleed 3D-деревня + градиент)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    set_full_bg_image(s, os.path.join(MEDIA_DIR, "bg_hero_title.png"))
    add_rect(s, 0, 0, 0.14, 7.5, C_TERRA)

    p_eyebrow = add_pill(s, 0.68, 0.72, 5.15, 0.36, "ВОЛГГТУ · ФЭВТ · САПРиПК · КУРСОВАЯ РАБОТА · ТЕМА № 9",
                         RGBColor(0x1E, 0x28, 0x3B), C_GOLD, border_color=C_GOLD, font_size=9.5)
    t_hero = add_text(
        s, 0.68, 1.32, 7.35, 2.35,
        "Система игрового ИИ\nдля управления распорядком\nдня неигрового персонажа",
        size=34, color=C_TEXT, bold=True, font_name=FONT_HEAD, line_spacing=1.12
    )
    t_sub = add_text(
        s, 0.68, 3.74, 7.1, 0.72,
        "Расписания ScriptableObject + конечный автомат (FSM)\n+ навигация AI Navigation 2.0 в 3D-деревне на Unity 6",
        size=14, color=C_TEXT_SUB, line_spacing=1.32
    )

    # 4 бейджа технологического стека
    pills = [
        add_pill(s, 0.68, 4.78, 1.65, 0.36, "Unity 6 · URP", RGBColor(0x1A, 0x26, 0x39), C_CYAN, border_color=C_CYAN, font_size=10.5),
        add_pill(s, 2.46, 4.78, 1.95, 0.36, "NavMeshSurface", RGBColor(0x17, 0x2C, 0x29), C_EMERALD, border_color=C_EMERALD, font_size=10.5),
        add_pill(s, 4.54, 4.78, 1.75, 0.36, "FSM + SO Data", RGBColor(0x2E, 0x20, 0x1D), C_TERRA, border_color=C_TERRA, font_size=10.5),
        add_pill(s, 6.42, 4.78, 1.55, 0.36, "Blender 5.3", RGBColor(0x2B, 0x24, 0x18), C_GOLD, border_color=C_GOLD, font_size=10.5),
    ]

    # Карточка автора внизу слева
    auth_card = add_rect(s, 0.68, 5.56, 6.45, 1.32, RGBColor(0x11, 0x17, 0x24), border_color=C_BORDER, rounded=True, radius=0.08)
    add_rect(s, 0.68, 5.74, 0.06, 0.96, C_GOLD)
    auth_txt = add_text(
        s, 0.92, 5.72, 6.0, 1.05,
        "Выполнил: студент гр. ИВТ-465 Евдокимов Дмитрий Денисович\n"
        "Руководитель: Колесников Никита Сергеевич\n"
        "Дисциплина «Игровой искусственный интеллект» · Волгоград, 2026",
        size=12.5, color=C_TEXT_SUB, line_spacing=1.35
    )

    add_slide_transition(s, "fade", "med")
    add_staggered_animations(s, [
        (p_eyebrow, "fade", 0, 350),
        (t_hero, "float_up", 100, 500),
        (t_sub, "fade", 240, 420),
        (pills[0], "float_up", 340, 320),
        (pills[1], "float_up", 410, 320),
        (pills[2], "float_up", 480, 320),
        (pills[3], "float_up", 550, 320),
        (auth_card, "fade", 620, 400),
        (auth_txt, "fade", 660, 400),
    ])
    add_notes(s, "Здравствуйте! Меня зовут Евдокимов Дмитрий, группа ИВТ-465. Представляю курсовую работу по теме № 9 — разработка системы игрового ИИ для управления распорядком дня неигрового персонажа на базе Unity 6, ScriptableObject, FSM и NavMesh.")

    # =========================================================================
    # СЛАЙД 2: Проблема и постановка задачи («До и После»)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(s, "01 · Проблема и цель", "Индустриальный кейс: «живой» мир против статичных NPC",
               "Дизайнеру открытого мира нужна простая и детерминированная система суточного поведения без правки кода", 2, C_TERRA)

    # Левая колонка: 3 выразительные карточки
    c1 = add_accent_card(s, 0.55, 1.56, 5.45, 1.55, accent=C_CRIMSON, left_bar=True, top_bar=False)
    t1a = add_text(s, 0.80, 1.68, 5.0, 0.30, "БОЛЬ ИНДУСТРИИ (BASELINE 24/7)", size=10.5, color=C_CRIMSON, bold=True)
    t1b = add_text(s, 0.80, 1.98, 5.05, 1.02,
                   "Неигровые персонажи стоят на месте круглые сутки.\nИгрок видит статичную декорацию вместо живого мира:\nлавка не открывается, на рынке пусто, ночью нет сна.",
                   size=12.5, color=C_TEXT_SUB, line_spacing=1.28)

    c2 = add_accent_card(s, 0.55, 3.28, 5.45, 1.72, accent=C_GOLD, left_bar=True, top_bar=False)
    t2a = add_text(s, 0.80, 3.40, 5.0, 0.30, "ЦЕЛЬ И КЛЮЧЕВОЙ СЦЕНАРИЙ", size=10.5, color=C_GOLD, bold=True)
    t2b = add_text(s, 0.80, 3.70, 5.05, 1.22,
                   "Создать на Unity 6 переиспользуемую систему расписания:\n• Борис: сон → лавка → рынок → таверна (9 слотов)\n• Пекарь Анна и Стражник Иван на тех же скриптах\n• Настройка графиков в Inspector без правки кода",
                   size=12.2, color=C_TEXT_SUB, line_spacing=1.28)

    c3 = add_accent_card(s, 0.55, 5.18, 5.45, 1.66, accent=C_EMERALD, left_bar=True, top_bar=False)
    t3a = add_text(s, 0.80, 5.30, 5.0, 0.30, "ИЗМЕРИМЫЕ КРИТЕРИИ УСПЕХА", size=10.5, color=C_EMERALD, bold=True)
    t3b = add_text(s, 0.80, 5.60, 5.05, 1.15,
                   "• ≥ 6 осмысленных действий/день и 100 % покрытие 24 ч\n• 100 % проходимость маршрутов NavMesh без застреваний\n• Наблюдаемость (вывеска, свет, бейджи) и ≥ 60 FPS",
                   size=12.2, color=C_TEXT_SUB, line_spacing=1.30)

    # Правая колонка: визуальное «До vs После»
    r_top = add_accent_card(s, 6.28, 1.56, 6.50, 2.54, accent=C_CRIMSON, top_bar=True)
    pic_base = add_picture_fit(s, os.path.join(IMG_DIR, "scene_06_baseline_static.png"), 6.40, 1.68, 4.05, 2.30)
    b_pill = add_pill(s, 10.56, 1.78, 2.04, 0.32, "ДО · BASELINE 24/7", RGBColor(0x3B, 0x17, 0x22), C_CRIMSON, border_color=C_CRIMSON, font_size=9.5)
    b_txt = add_text(s, 10.56, 2.22, 2.08, 1.70,
                     "12:45 · Полдень\n\n0 действий/день\n0.0 м пройдено\nЛавка закрыта,\nрынок пуст",
                     size=11.5, color=C_TEXT_SUB, line_spacing=1.25)

    r_bot = add_accent_card(s, 6.28, 4.28, 6.50, 2.56, accent=C_EMERALD, top_bar=True)
    pic_prop = add_picture_fit(s, os.path.join(IMG_DIR, "scene_03_noon_market.png"), 6.40, 4.40, 4.05, 2.32)
    p_pill = add_pill(s, 10.56, 4.50, 2.04, 0.32, "ПОСЛЕ · ИИ-СИСТЕМА", RGBColor(0x13, 0x33, 0x28), C_EMERALD, border_color=C_EMERALD, font_size=9.5)
    p_txt = add_text(s, 10.56, 4.94, 2.08, 1.72,
                     "12:45 · Полдень\n\n8.0 действий/день\n85.5 м по NavMesh\nБорис и Анна на рынке,\nИван на патруле",
                     size=11.5, color=C_TEXT_SUB, line_spacing=1.25)

    add_slide_transition(s, "fade", "med")
    add_staggered_animations(s, [
        (c1, "float_up", 0, 380), (t1a, "fade", 40, 340), (t1b, "fade", 60, 340),
        (c2, "float_up", 140, 380), (t2a, "fade", 180, 340), (t2b, "fade", 200, 340),
        (c3, "float_up", 280, 380), (t3a, "fade", 320, 340), (t3b, "fade", 340, 340),
        (r_top, "fade", 380, 420), (pic_base, "fade", 400, 420), (b_pill, "fade", 430, 360), (b_txt, "fade", 450, 360),
        (r_bot, "float_up", 540, 450), (pic_prop, "fade", 560, 450), (p_pill, "fade", 590, 360), (p_txt, "fade", 610, 360),
    ])
    add_notes(s, "Проблема проста: в базовом варианте NPC стоят на месте 24/7 — вверху справа видно, что в полдень рынок пуст и лавка закрыта. Наша цель — живая детерминированная система распорядка на Unity 6, которую геймдизайнер правит в Inspector без кода.")

    # =========================================================================
    # СЛАЙД 3: Обзор подходов и архитектурный выбор
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(s, "02 · Анализ подходов", "Сравнение архитектур суточного поведения NPC",
               "Почему для расписания выбран облегчённый аналог Radiant AI (ScriptableObject + FSM + NavMesh)", 3, C_CYAN)

    rows_data = [
        ["Подход", "Механизм принятия решений", "Сильные стороны", "Ограничения", "Вердикт"],
        ["Расписание (SO) + FSM", "Таблица слотов 0..24 ч + приоритеты + конечный автомат", "100 % детерминизм, правки без кода, O(N), быстрые unit-тесты", "Задаётся вручную дизайнером", "ВЫБРАНО"],
        ["Radiant AI (Skyrim)", "Приоритетный стек AI-пакетов поверх NavMesh", "Индустриальный стандарт RPG-деревень", "Избыточная сложность ядра", "Референс"],
        ["Behavior Tree (BT)", "Иерархическое дерево Selector / Sequence", "Отлично для тактики, боя и стелса", "Линейный график → громоздкие ветки", "Средняя"],
        ["Utility AI (The Sims)", "Оценка кривых потребностей и весов", "Органичное поведение при свободном быте", "Трудно гарантировать точный час", "Средняя"],
        ["GOAP (F.E.A.R.)", "Динамический поиск плана действий (A*)", "Высокая адаптивность в хаотичном бою", "Перерасход CPU и сложная отладка", "Низкая"],
    ]

    tbl_shape = s.shapes.add_table(len(rows_data), 5, Inches(0.55), Inches(1.58), Inches(12.23), Inches(4.15))
    tbl = tbl_shape.table
    widths = [2.35, 2.85, 3.00, 2.58, 1.45]
    for idx, w in enumerate(widths):
        tbl.columns[idx].width = Inches(w)

    for r_i, row in enumerate(rows_data):
        for c_i, val in enumerate(row):
            cell = tbl.cell(r_i, c_i)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.12)
            cell.margin_right = Inches(0.10)
            cell.margin_top = Inches(0.06)
            cell.margin_bottom = Inches(0.06)
            cell.fill.solid()
            if r_i == 0:
                cell.fill.fore_color.rgb = RGBColor(0x1E, 0x2B, 0x42)
            elif r_i == 1:
                cell.fill.fore_color.rgb = RGBColor(0x13, 0x33, 0x29)
            else:
                cell.fill.fore_color.rgb = C_CARD if r_i % 2 == 0 else C_CARD_DEEP
            set_cell_borders(cell, hex_color="28364E", width_emu=9525)

            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER if c_i == 4 else PP_ALIGN.LEFT
            p.text = val
            p.font.name = FONT_HEAD if (r_i in (0, 1) or c_i in (0, 4)) else FONT_BODY
            p.font.size = Pt(11.8 if r_i > 0 else 12.2)
            p.font.bold = (r_i == 0 or (r_i == 1 and c_i in (0, 4)) or c_i == 0)
            if r_i == 0:
                p.font.color.rgb = C_CYAN
            elif r_i == 1 and c_i == 4:
                p.font.color.rgb = C_EMERALD
            elif r_i == 1:
                p.font.color.rgb = C_TEXT
            elif c_i == 4:
                p.font.color.rgb = C_GOLD if val == "Референс" else C_TEXT_MUTE
            else:
                p.font.color.rgb = C_TEXT_SUB

    # Нижняя карточка архитектурных решений ADR
    adr_card = add_accent_card(s, 0.55, 5.92, 12.23, 0.94, accent=C_GOLD, fill=RGBColor(0x1E, 0x1D, 0x22), left_bar=True, top_bar=False)
    adr_txt = add_rich_bullets(s, 0.82, 6.06, 11.75, 0.72, [
        ("Архитектурный выбор (ADR-0001..0003):",
         "Декларативные расписания ScriptableObject + приоритетный DailyScheduleResolver + FSM поверх NavMesh дают 100 % предсказуемость открытия лавки, микросекундный расчёт O(N) и полное покрытие EditMode-тестами.")
    ], font_size=12.8, space_after=0, bullet_color=C_GOLD)

    add_slide_transition(s, "push_right", "med")
    add_staggered_animations(s, [
        (tbl_shape, "fade", 0, 480),
        (adr_card, "float_up", 280, 420),
        (adr_txt, "fade", 320, 400),
    ])
    add_notes(s, "Мы сравнили пять индустриальных подходов. Utility AI не даёт гарантии точного часа открытия лавки, GOAP избыточен для бытового распорядка, а BT для расписания вырождается в громоздкую цепочку проверок. Связка ScriptableObject + FSM + NavMesh — лёгкий аналог Radiant AI из Skyrim.")

    # =========================================================================
    # СЛАЙД 4: 3-слойная компонентная архитектура (нативная анимированная схема!)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(s, "03 · Архитектура", "Трёхслойная модульная архитектура системы",
               "Полная изоляция чистой C#-логики от UnityEngine позволяет тестировать ядро за 0.04 с без запуска сцены", 4, C_GOLD)

    # 3 колонки-слоя с нативными векторными стрелками между ними
    col_specs = [
        (0.55, C_GOLD, "СЛОЙ 01 · ДАННЫЕ ДИЗАЙНЕРА", "ScriptableObject (без кода)", [
            ("DailyScheduleAsset", "Конфиг NPC: список слотов 0..24 ч"),
            ("ScheduleEntry", "StartHour, EndHour, Priority, LocationId"),
            ("3 готовых ассета", "Борис (9), Анна (6), Иван (6) слотов"),
            ("Редактирование", "Правка расписания прямо в Inspector"),
        ]),
        (4.78, C_CYAN, "СЛОЙ 02 · ЧИСТОЕ C#-ЯДРО", "0 зависимостей от UnityEngine", [
            ("ClockModel", "Детерминированное время суток 0..24 ч"),
            ("DailyScheduleResolver", "Выбор слота O(K) с приоритетами"),
            ("StateMachine<NpcState>", "Детерминированный FSM + OnTransition"),
            ("NUnit EditMode", "13 модульных тестов за 0.041 с"),
        ]),
        (9.01, C_TERRA, "СЛОЙ 03 · UNITY 6 RUNTIME", "URP 17.6 + AI Navigation 2.0", [
            ("NpcScheduleAgent", "Связка FSM, NavMeshAgent и слотов"),
            ("LocationRegistry", "13 точек LocationPoint на NavMeshSurface"),
            ("DayNightLighting + UI", "Цикл света, вывеска, бейджи, HUD"),
            ("SimulationTelemetry", "Логи переходов и метрик в CSV"),
        ]),
    ]

    anim_seq = []
    delay_cur = 0
    for idx, (cx, col, tag, sub, rows) in enumerate(col_specs):
        card = add_accent_card(s, cx, 1.56, 3.77, 4.35, accent=col, fill=C_CARD, top_bar=True)
        h1 = add_text(s, cx + 0.18, 1.74, 3.42, 0.28, tag, size=10.5, color=col, bold=True)
        h2 = add_text(s, cx + 0.18, 2.02, 3.42, 0.28, sub, size=11.5, color=C_TEXT_MUTE)
        sep = add_rect(s, cx + 0.18, 2.38, 3.41, 0.015, C_BORDER)
        anim_seq.extend([(card, "float_up", delay_cur, 380), (h1, "fade", delay_cur + 30, 320),
                         (h2, "fade", delay_cur + 50, 320), (sep, "wipe_right", delay_cur + 70, 300)])

        ry = 2.54
        for r_lead, r_desc in rows:
            sub_box = add_rect(s, cx + 0.18, ry, 3.41, 0.72, C_CARD_DEEP, border_color=RGBColor(0x22, 0x2F, 0x44), rounded=True, radius=0.09)
            rt1 = add_text(s, cx + 0.30, ry + 0.08, 3.18, 0.26, r_lead, size=11.8, color=C_TEXT, bold=True)
            rt2 = add_text(s, cx + 0.30, ry + 0.36, 3.18, 0.28, r_desc, size=10.2, color=C_TEXT_MUTE)
            anim_seq.extend([(sub_box, "fade", delay_cur + 90, 300), (rt1, "fade", delay_cur + 110, 280), (rt2, "fade", delay_cur + 110, 280)])
            ry += 0.82

        # Стрелка перехода к следующему слою
        if idx < 2:
            arr_x = cx + 3.84
            arr = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(arr_x), Inches(3.48), Inches(0.32), Inches(0.42))
            arr.fill.solid()
            arr.fill.fore_color.rgb = col
            arr.line.fill.background()
            anim_seq.append((arr, "wipe_right", delay_cur + 170, 280))
        delay_cur += 210

    # Нижняя сводная полоса
    bot = add_rect(s, 0.55, 6.10, 12.23, 0.72, RGBColor(0x13, 0x20, 0x33), border_color=C_CYAN, rounded=True, radius=0.14)
    bot_t = add_text(
        s, 0.72, 6.32, 11.90, 0.34,
        "Итог архитектуры: новый житель деревни = 1 ScriptableObject + 1 префаб · 0 строк нового C#-кода · 100 % детерминизм (seed = 42)",
        size=11.4, color=C_TEXT, bold=True, align=PP_ALIGN.CENTER
    )
    anim_seq.extend([(bot, "fade", 680, 380), (bot_t, "fade", 720, 380)])

    add_slide_transition(s, "fade", "med")
    add_staggered_animations(s, anim_seq)
    add_notes(s, "Система разделена на три слоя. Первый слой — ScriptableObject-данные дизайнера. Второй — полностью чистое C#-ядро без зависимости от UnityEngine, благодаря чему 13 unit-тестов проходят за 41 миллисекунду. Третий — исполнение в Unity 6: NavMesh, свет, интерфейс и CSV-телеметрия.")

    # =========================================================================
    # СЛАЙД 5: Граф FSM + Реальный код переноса через полночь
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(s, "04 · Логика и код", "Конечный автомат (FSM) и алгоритм переноса через полночь",
               "Корректная обработка ночных слотов (22:00 → 06:00), конфликтов приоритетов и переходов через Traveling", 5, C_VIOLET)

    # Слева: тёмный граф FSM
    fsm_card = add_accent_card(s, 0.55, 1.54, 6.45, 5.34, accent=C_VIOLET, top_bar=True)
    fsm_pic = add_picture_fit(s, os.path.join(MEDIA_DIR, "dark_fsm_graph.png"), 0.66, 1.66, 6.23, 5.10)

    # Справа сверху: идеальное VS Code окно с JetBrains Mono
    code_pic = add_picture_fit(s, os.path.join(MEDIA_DIR, "code_midnight_wrap.png"), 7.22, 1.54, 5.56, 2.86)

    # Справа снизу: 3 компактные карточки жителей
    residents = [
        (4.54, C_TERRA, "Торговец Борис · 9 слотов", "Дом (22–06) → Лавка (06:45–18) ↔ Рынок (12–14, P=3) → Таверна"),
        (5.36, C_GOLD,  "Пекарь Анна · 6 слотов",    "Подъём 05:00 → Пекарня → Рынок (11–13) → Колодец → Таверна → Сон"),
        (6.18, C_CYAN,  "Стражник Иван · 6 слотов",  "Пост у ворот (22–04) → Башня → Патруль площади, рынка и таверны"),
    ]
    res_anims = []
    d_r = 340
    for ry, rcol, rname, rdesc in residents:
        rc = add_accent_card(s, 7.22, ry, 5.56, 0.70, accent=rcol, fill=C_CARD, top_bar=False, left_bar=True)
        rt1 = add_text(s, 7.42, ry + 0.08, 5.26, 0.24, rname, size=11.5, color=rcol, bold=True)
        rt2 = add_text(s, 7.42, ry + 0.36, 5.26, 0.26, rdesc, size=9.6, color=C_TEXT_SUB)
        res_anims.extend([(rc, "float_up", d_r, 340), (rt1, "fade", d_r + 30, 300), (rt2, "fade", d_r + 40, 300)])
        d_r += 110

    add_slide_transition(s, "fade", "med")
    add_staggered_animations(s, [
        (fsm_card, "fade", 0, 420), (fsm_pic, "fade", 40, 440),
        (code_pic, "float_up", 180, 440),
        *res_anims,
    ])
    add_notes(s, "Слева — граф конечного автомата Бориса: любое перемещение идёт через промежуточное состояние Traveling по NavMesh. Справа — ключевой фрагмент ScheduleEntry.cs: если StartHour больше EndHour (сон с 22:00 до 06:00), проверка переключается с логического И на ИЛИ. При наложении слотов побеждает максимальный Priority.")

    # =========================================================================
    # СЛАЙД 6: 3D-сцена (Blender 5.3 + Unity 6 NavMesh)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(s, "05 · 3D-мир и NavMesh", "«Солнечный перекрёсток»: Blender 5.3 + AI Navigation 2.0",
               "Процедурная генерация 17 моделей из Python, запекание NavMeshSurface и валидация всех маршрутов", 6, C_EMERALD)

    # Слева: тёмная тактическая карта
    map_card = add_accent_card(s, 0.55, 1.54, 6.45, 5.34, accent=C_EMERALD, top_bar=True)
    map_pic = add_picture_fit(s, os.path.join(MEDIA_DIR, "dark_village_map.png"), 0.66, 1.66, 6.23, 5.10)

    # Справа сверху: витрина 17 моделей Blender 5.3
    ass_card = add_accent_card(s, 7.22, 1.54, 5.56, 3.65, accent=C_GOLD, top_bar=True)
    ass_pic = add_picture_fit(s, os.path.join(IMG_DIR, "assets_showcase.png"), 7.34, 1.68, 5.32, 3.02)
    ass_cap = add_text(s, 7.34, 4.76, 5.32, 0.34, "17 стилизованных low-poly FBX-моделей из скрипта Blender 5.3 (5 зданий, 2 прилавка, ворота, колодец, фонари и 3 NPC с суставами)",
                       size=9.8, color=C_TEXT_MUTE, line_spacing=1.15)

    # Справа снизу: 3 метрических бейджа
    st1 = add_kpi_card(s, 7.22, 5.38, 1.74, 1.50, "17", "FBX-моделей", "Blender Python API", C_GOLD)
    st2 = add_kpi_card(s, 9.13, 5.38, 1.74, 1.50, "13", "LocationPoint", "на NavMeshSurface", C_CYAN)
    st3 = add_kpi_card(s, 11.04, 5.38, 1.74, 1.50, "17 / 17", "PathComplete", "0 застреваний", C_EMERALD)

    add_slide_transition(s, "push_right", "med")
    add_staggered_animations(s, [
        (map_card, "fade", 0, 420), (map_pic, "fade", 40, 440),
        (ass_card, "float_up", 180, 420), (ass_pic, "fade", 220, 420), (ass_cap, "fade", 260, 360),
        *[(sh, "float_up", 380, 340) for sh in st1],
        *[(sh, "float_up", 480, 340) for sh in st2],
        *[(sh, "float_up", 580, 340) for sh in st3],
    ])
    add_notes(s, "Все 17 3D-моделей деревни и персонажи с подвижными конечностями сгенерированы одним воспроизводимым Python-скриптом в Blender 5.3. В Unity 6 запечён NavMeshSurface с обходом всех зданий, а редактор-валидатор автоматически подтверждает 17 из 17 маршрутов PathComplete.")

    # =========================================================================
    # СЛАЙД 7: 24 часа в деревне — 4-кадровая кинематографичная лента
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(s, "06 · Суточный цикл", "24 часа жизни деревни: Утро → Полдень → Закат → Ночь",
               "Динамическое освещение URP (ACES + HDR Bloom), авто-фонари, переключение вывески и плавающие бейджи", 7, C_GOLD)

    frames = [
        ("09:30 · УТРО",    C_GOLD,   "scene_02_shop_closeup.png",
         "Лавка открыта", "Вывеска «ЛАВКА ОТКРЫТА», Борис за прилавком с анимацией, Анна печёт хлеб."),
        ("12:45 · ПОЛДЕНЬ", C_CYAN,   "scene_03_noon_market.png",
         "Закупка на рынке", "Лавка закрыта на обед, Борис и Анна у рыночных прилавков, Иван на площади."),
        ("19:30 · ЗАКАТ",   C_TERRA,  "scene_04_sunset_tavern.png",
         "Вечер в таверне", "Тёплое солнце, зажглись 7 уличных фонарей и окна, все 3 NPC у таверны."),
        ("23:00 · НОЧЬ",    C_VIOLET, "scene_05_night_village.png",
         "Ночной сон и пост", "Борис и Анна спят дома (Zzz), Стражник Иван дежурит у южных ворот."),
    ]

    f_anims = []
    # Горизонтальная лента времени внизу
    tl_bg = add_rect(s, 0.55, 6.26, 12.23, 0.58, C_CARD, border_color=C_BORDER, rounded=True, radius=0.25)
    seg_w = 11.95 / 4.0
    seg_cols = [C_GOLD, C_CYAN, C_TERRA, C_VIOLET]
    seg_lbls = ["06:00–12:00 · Пробуждение и торговля", "12:00–18:00 · Рынок и дневная смена",
                "18:00–22:00 · Закрытие и таверна", "22:00–06:00 · Сон и ночной караул"]
    tl_parts = [tl_bg]
    for i in range(4):
        sx = 0.69 + i * seg_w
        bar = add_rect(s, sx, 6.38, seg_w - 0.10, 0.11, seg_cols[i], rounded=True, radius=0.5)
        lbl = add_text(s, sx, 6.53, seg_w - 0.10, 0.24, seg_lbls[i], size=9.2, color=C_TEXT_SUB, align=PP_ALIGN.CENTER)
        tl_parts.extend([bar, lbl])

    f_anims.extend([(sh, "wipe_right", 0, 480) for sh in tl_parts])

    card_w = 2.91
    gap = 0.20
    for i, (time_tag, col, img_f, head, desc) in enumerate(frames):
        fx = 0.55 + i * (card_w + gap)
        fc = add_accent_card(s, fx, 1.56, card_w, 4.48, accent=col, top_bar=True)
        fp = add_pill(s, fx + 0.14, 1.72, 1.48, 0.30, time_tag, RGBColor(0x1E, 0x29, 0x3B), col, border_color=col, font_size=9.2)
        fimg = add_picture_fit(s, os.path.join(IMG_DIR, img_f), fx + 0.12, 2.12, card_w - 0.24, 2.15)
        fh = add_text(s, fx + 0.14, 4.40, card_w - 0.28, 0.34, head, size=13.5, color=C_TEXT, bold=True)
        fd = add_text(s, fx + 0.14, 4.78, card_w - 0.28, 1.12, desc, size=11.0, color=C_TEXT_SUB, line_spacing=1.24)
        d_ms = 140 + i * 140
        f_anims.extend([
            (fc, "float_up", d_ms, 380),
            (fp, "fade", d_ms + 30, 320),
            (fimg, "fade", d_ms + 50, 380),
            (fh, "fade", d_ms + 80, 320),
            (fd, "fade", d_ms + 100, 320),
        ])

    add_slide_transition(s, "fade", "med")
    add_staggered_animations(s, f_anims)
    add_notes(s, "На этом слайде — четыре ключевых момента игровых суток, снятые прямо из Unity 6. Игрок моментально считывает состояние мира без чтения логов: днём вывеска лавки меняется на ОТКРЫТО и ЗАКРЫТО, на закате автоматически зажигаются 7 фонарей, а ночью жители спят дома под стражей Ивана.")

    # =========================================================================
    # СЛАЙД 8: Живая GIF-демонстрация Unity 6 + QR-код на HD-видео
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(s, "07 · Демонстрация", "Живой прогон полных суток в Unity 6 (таймлапс)",
               "Реальная запись PlayMode: движение 3 NPC по NavMesh, цикл освещения, HUD-таймлайн и бейджи", 8, C_TERRA)

    # Левая кинорамка с реальным зацикленным GIF!
    mon_card = add_accent_card(s, 0.55, 1.54, 8.15, 5.34, accent=C_TERRA, fill=C_CARD_DEEP, top_bar=True)
    live_badge = add_pill(s, 0.75, 1.72, 2.35, 0.30, "●  LIVE UNITY 6 · 24H LOOP", RGBColor(0x3B, 0x17, 0x22), C_CRIMSON, border_color=C_CRIMSON, font_size=9.2)
    gif_sh = add_picture_fit(s, os.path.join(MEDIA_DIR, "village_24h_loop.gif"), 0.72, 2.12, 7.81, 4.46)
    gif_cap = add_text(s, 0.75, 6.60, 7.75, 0.24, "Ускоренный 24-часовой цикл (00:00 → 24:00) · Автоматически воспроизводится в режиме показа слайдов",
                       size=9.5, color=C_TEXT_MUTE)

    # Правая панель: интерактивные возможности + QR на HD-видео
    info_card = add_accent_card(s, 8.92, 1.54, 3.86, 2.98, accent=C_CYAN, top_bar=True)
    it1 = add_text(s, 9.12, 1.72, 3.46, 0.30, "ИНТЕРАКТИВНЫЙ HUD В БИЛДЕ", size=10.5, color=C_CYAN, bold=True)
    it2 = add_rich_bullets(s, 9.12, 2.08, 3.46, 2.34, [
        ("Режим A/B:", "переключение Proposed / Baseline 24/7 в 1 клик."),
        ("Время:", "пауза, 1× / 15× / 60× / 120×, прыжки по часам."),
        ("Камеры:", "Обзор, Лавка, Рынок, слежение за Борисом + WASD."),
    ], font_size=11.4, space_after=8, bullet_color=C_CYAN)

    qr_card = add_accent_card(s, 8.92, 4.70, 3.86, 2.18, accent=C_GOLD, top_bar=True)
    qr_pic = add_picture_fit(s, os.path.join(MEDIA_DIR, "qr_video.png"), 9.10, 4.92, 1.74, 1.74)
    qt1 = add_text(s, 10.96, 4.96, 1.68, 0.30, "HD-ВИДЕО 720p", size=10.5, color=C_GOLD, bold=True)
    qt2 = add_text(s, 10.96, 5.30, 1.68, 1.38, "58 сек · полные сутки\n+ сравнение Baseline\n\nСканируйте QR\nдля просмотра\nна Google Диске",
                   size=10.2, color=C_TEXT_SUB, line_spacing=1.22)

    add_slide_transition(s, "fade", "med")
    add_staggered_animations(s, [
        (mon_card, "fade", 0, 400), (live_badge, "fade", 40, 320), (gif_sh, "fade", 80, 460), (gif_cap, "fade", 120, 340),
        (info_card, "float_up", 220, 400), (it1, "fade", 250, 320), (it2, "fade", 280, 340),
        (qr_card, "float_up", 400, 400), (qr_pic, "fade", 440, 360), (qt1, "fade", 460, 320), (qt2, "fade", 480, 320),
    ])
    add_notes(s, "Здесь прямо на слайде запущен реальный таймлапс из Unity 6. Видно, как меняется свет солнца, переключается вывеска, персонажи обходят здания по NavMesh, а в правом углу можно на лету сравнить работу ИИ с Baseline 24/7. Справа — QR-код на полное HD-видео.")

    # =========================================================================
    # СЛАЙД 9: Эксперимент 1 — A/B сравнение (4 Hero KPI + Dark Chart)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(s, "08 · Эксперимент 1", "A/B-сравнение: Baseline 24/7 против предложенной системы",
               "Воспроизводимая 3-суточная симуляция в Unity PlayMode (seed = 42, автоматический экспорт CSV)", 9, C_EMERALD)

    k1 = add_kpi_card(s, 0.55, 1.54, 2.89, 1.30, f"{m['boris_actions_per_day']:.1f} / день", "Действий Бориса", "Baseline 24/7: 0.0 / день", C_TERRA)
    k2 = add_kpi_card(s, 3.66, 1.54, 2.89, 1.30, f"{m['boris_distance_per_day_m']:.1f} м", "Путь по NavMesh / сут", f"{m['boris_distance_per_day_m']*3:.1f} м за 3 дня (Baseline: 0)", C_CYAN)
    k3 = add_kpi_card(s, 6.77, 1.54, 2.89, 1.30, f"{m['nav_path_success_rate']*100:.0f} %", "Успешность путей", "63 / 63 PathComplete", C_EMERALD)
    k4 = add_kpi_card(s, 9.88, 1.54, 2.90, 1.30, "15 / 15", "Автотестов NUnit", "13 EditMode + 2 PlayMode", C_GOLD)

    chart_card = add_accent_card(s, 0.55, 3.02, 12.23, 3.86, accent=C_CYAN, top_bar=True)
    chart_pic = add_picture_fit(s, os.path.join(MEDIA_DIR, "dark_ab_comparison.png"), 0.72, 3.14, 11.90, 3.62)

    add_slide_transition(s, "fade", "med")
    add_staggered_animations(s, [
        *[(sh, "float_up", 0, 360) for sh in k1],
        *[(sh, "float_up", 110, 360) for sh in k2],
        *[(sh, "float_up", 220, 360) for sh in k3],
        *[(sh, "float_up", 330, 360) for sh in k4],
        (chart_card, "fade", 440, 440),
        (chart_pic, "fade", 480, 460),
    ])
    add_notes(s, "Первый эксперимент сравнивает предложенный ИИ с Baseline 24/7 за 3 полных игровых дня при seed = 42. Борис выполняет 8 действий в день и проходит 85.5 метров по NavMesh, Анна и Иван — по 6 действий. Все 63 маршрута построены со статусом PathComplete, все 15 тестов пройдены.")

    # =========================================================================
    # СЛАЙД 10: Эксперимент 2 — Суточная диаграмма Ганта (Full-Width Focus)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(s, "09 · Эксперимент 2", "Фактический суточный цикл состояний (лог Unity PlayMode)",
               "Диаграмма Ганта построена напрямую из CSV-лога 116 реальных переходов FSM без ручной коррекции", 10, C_CYAN)

    g_card = add_accent_card(s, 0.55, 1.54, 12.23, 4.44, accent=C_CYAN, top_bar=True)
    g_pic = add_picture_fit(s, os.path.join(MEDIA_DIR, "dark_daily_gantt.png"), 0.72, 1.66, 11.90, 4.20)

    # 3 нижних факта-вывода
    b1 = add_accent_card(s, 0.55, 6.14, 3.92, 0.74, accent=C_EMERALD, left_bar=True, top_bar=False)
    bt1a = add_text(s, 0.78, 6.21, 3.56, 0.26, "100 % покрытие 24 часов", size=11.2, color=C_EMERALD, bold=True)
    bt1b = add_text(s, 0.78, 6.49, 3.56, 0.26, "Ни одного пустого простоя у 3 NPC", size=10.4, color=C_TEXT_SUB)

    b2 = add_accent_card(s, 4.70, 6.14, 3.92, 0.74, accent=C_GOLD, left_bar=True, top_bar=False)
    bt2a = add_text(s, 4.93, 6.21, 3.56, 0.26, "116 переходов FSM за 3 дня", size=11.2, color=C_GOLD, bold=True)
    bt2b = add_text(s, 4.93, 6.49, 3.56, 0.26, "Точность срабатывания слота < 3 мин", size=10.4, color=C_TEXT_SUB)

    b3 = add_accent_card(s, 8.85, 6.14, 3.93, 0.74, accent=C_TERRA, left_bar=True, top_bar=False)
    bt3a = add_text(s, 9.08, 6.21, 3.56, 0.26, "Чистый перенос через 00:00", size=11.2, color=C_TERRA, bold=True)
    bt3b = add_text(s, 9.08, 6.49, 3.56, 0.26, "Сон 22→06 и караул 22→04 без сбоев", size=10.4, color=C_TEXT_SUB)

    add_slide_transition(s, "push_right", "med")
    add_staggered_animations(s, [
        (g_card, "fade", 0, 420), (g_pic, "wipe_right", 60, 560),
        (b1, "float_up", 360, 340), (bt1a, "fade", 390, 300), (bt1b, "fade", 400, 300),
        (b2, "float_up", 460, 340), (bt2a, "fade", 490, 300), (bt2b, "fade", 500, 300),
        (b3, "float_up", 560, 340), (bt3a, "fade", 590, 300), (bt3b, "fade", 600, 300),
    ])
    add_notes(s, "На диаграмме Ганта показан фактический второй день симуляции из CSV-лога Unity. Хорошо видно, что расписание покрывает все 24 часа, переходы через полночь у Бориса, Анны и ночного стражника Ивана отрабатывают без разрывов.")

    # =========================================================================
    # СЛАЙД 11: Эксперимент 3 — Масштабируемость 3 → 50 NPC
    # =========================================================================
    s = prs.slides.add_slide(blank)
    add_chrome(s, "10 · Производительность", "Масштабируемость производительности (3 → 50 NPC)",
               "Замер времени кадра Unity 6 и CPU-затрат решателя расписания (AMD Ryzen 7 7730U, PlayMode)", 11, C_GOLD)

    # Слева: тёмный двухпанельный график масштабируемости
    sc_card = add_accent_card(s, 0.55, 1.54, 7.85, 5.34, accent=C_GOLD, top_bar=True)
    sc_pic = add_picture_fit(s, os.path.join(MEDIA_DIR, "dark_scalability.png"), 0.68, 1.66, 7.60, 5.10)

    # Справа: 3 крупные инженерные KPI-карточки
    sk1 = add_kpi_card(s, 8.64, 1.54, 4.14, 1.62,
                       f"{m['scalability_50_agents_ms']:.3f} мс",
                       "Среднее время кадра при 50 NPC",
                       "95-й перцентиль p95: 0.791 мс (бюджет 16.67 мс)", C_CYAN)
    sk2 = add_kpi_card(s, 8.64, 3.40, 4.14, 1.62,
                       f"{m['scalability_50_eval_us']:.2f} мкс",
                       "Затраты CPU на решатель (50 NPC)",
                       "Менее 0.1 % от бюджета кадра для 60 FPS", C_GOLD)
    sk3 = add_kpi_card(s, 8.64, 5.26, 4.14, 1.62,
                       "O(N) · > 20×",
                       "Линейный рост и запас мощности",
                       "Система готова к крупному городу с десятками жителей", C_EMERALD)

    add_slide_transition(s, "fade", "med")
    add_staggered_animations(s, [
        (sc_card, "fade", 0, 420), (sc_pic, "fade", 50, 460),
        *[(sh, "float_up", 220, 380) for sh in sk1],
        *[(sh, "float_up", 360, 380) for sh in sk2],
        *[(sh, "float_up", 500, 380) for sh in sk3],
    ])
    add_notes(s, "Чтобы убедиться, что система не просадит FPS в большом городе, мы провели нагрузочный тест от 3 до 50 активных NavMesh-агентов. При 50 NPC кадр занимает всего 0.688 мс, а сам решатель расписания — 16.55 микросекунд: это меньше одной десятой процента от бюджета 60 FPS.")

    # =========================================================================
    # СЛАЙД 12: Кинематографичный финал + 2 QR-кода (GitHub и Видео)
    # =========================================================================
    s = prs.slides.add_slide(blank)
    set_full_bg_image(s, os.path.join(MEDIA_DIR, "bg_hero_closing.png"))
    add_rect(s, 0, 0, 13.333, 0.06, C_GOLD)

    f_pill = add_pill(s, 0.65, 0.56, 2.65, 0.34, "ИТОГИ КУРСОВОЙ РАБОТЫ", RGBColor(0x1E, 0x28, 0x3B), C_GOLD, border_color=C_GOLD, font_size=9.5)
    f_title = add_text(s, 0.65, 1.04, 7.25, 0.56, "Итоги работы и результаты", size=28, color=C_TEXT, bold=True, font_name=FONT_HEAD)

    res_card = add_accent_card(s, 0.65, 1.78, 7.15, 4.24, accent=C_EMERALD, fill=RGBColor(0x11, 0x17, 0x24), top_bar=False, left_bar=True)
    res_list = add_rich_bullets(s, 0.94, 2.00, 6.65, 3.82, [
        ("Архитектура Unity 6:", "декларативный ScriptableObject + чистый C#-FSM + NavMeshSurface, 3 разных жителя без дублирования кода."),
        ("3D-сцена и визуал:", "17 моделей из Blender 5.3, динамические сутки URP (ACES + Bloom), авто-фонари, вывеска и HUD."),
        ("Верификация:", "15 / 15 NUnit-тестов Passed, 63 / 63 путей PathComplete, 50 NPC за 0.688 мс/кадр (16.55 мкс на решатель)."),
        ("Готовая поставка:", "открытый репозиторий с Git LFS, Linux-билд v1.0, ГОСТ-записка (22 стр.) и HD-видеодемонстрация."),
    ], font_size=12.8, space_after=12, bullet_color=C_EMERALD)

    road_pill = add_rect(s, 0.65, 6.22, 7.15, 0.64, RGBColor(0x15, 0x1E, 0x2F), border_color=C_BORDER, rounded=True, radius=0.18)
    road_txt = add_text(s, 0.85, 6.40, 6.75, 0.32, "Развитие: прерывания (погода / тревога) · недельный цикл · диалоги с игроком",
                        size=10.8, color=C_GOLD, bold=True)

    # Правая стеклянная карточка «Спасибо за внимание!» + 2 QR-кода
    thx_card = add_accent_card(s, 8.15, 1.04, 4.58, 5.82, accent=C_GOLD, fill=RGBColor(0x11, 0x18, 0x27), top_bar=True)
    thx_h = add_text(s, 8.38, 1.32, 4.12, 0.82, "Спасибо за внимание!\nГотов к вопросам", size=22, color=C_TEXT, bold=True, align=PP_ALIGN.CENTER, font_name=FONT_HEAD)
    thx_s = add_text(s, 8.38, 2.24, 4.12, 0.54, "Евдокимов Дмитрий Денисович · ИВТ-465\nВолгГТУ · ФЭВТ · САПРиПК · 2026",
                     size=11.2, color=C_GOLD, align=PP_ALIGN.CENTER, line_spacing=1.3)
    thx_sep = add_rect(s, 8.60, 2.94, 3.68, 0.015, C_BORDER)

    # 2 QR-кода рядом: GitHub + Демо-видео
    qr_gh = add_picture_fit(s, os.path.join(MEDIA_DIR, "qr_github.png"), 8.44, 3.20, 1.85, 1.85)
    qr_vd = add_picture_fit(s, os.path.join(MEDIA_DIR, "qr_video.png"), 10.58, 3.20, 1.85, 1.85)
    ql1 = add_text(s, 8.36, 5.14, 2.00, 0.54, "GitHub + Билд v1.0\nnpc-daily-schedule", size=9.8, color=C_CYAN, bold=True, align=PP_ALIGN.CENTER, line_spacing=1.25)
    ql2 = add_text(s, 10.50, 5.14, 2.00, 0.54, "HD-демо видео\nGoogle Диск (58 сек)", size=9.8, color=C_TERRA, bold=True, align=PP_ALIGN.CENTER, line_spacing=1.25)
    thx_foot = add_text(s, 8.38, 6.26, 4.12, 0.36, "Тема № 9 · Игровой искусственный интеллект", size=10.0, color=C_TEXT_MUTE, align=PP_ALIGN.CENTER)

    add_slide_transition(s, "fade", "slow")
    add_staggered_animations(s, [
        (f_pill, "fade", 0, 360), (f_title, "float_up", 80, 460),
        (res_card, "float_up", 180, 420), (res_list, "fade", 230, 420),
        (road_pill, "fade", 360, 380), (road_txt, "fade", 390, 380),
        (thx_card, "float_up", 300, 460), (thx_h, "fade", 350, 400), (thx_s, "fade", 390, 380),
        (thx_sep, "wipe_right", 430, 320),
        (qr_gh, "float_up", 480, 380), (ql1, "fade", 520, 320),
        (qr_vd, "float_up", 560, 380), (ql2, "fade", 600, 320),
        (thx_foot, "fade", 640, 340),
    ])
    add_notes(s, "Подводя итог: все поставленные цели достигнуты и подтверждены тестами, бенчмарком до 50 агентов и готовой сборкой. На экране QR-коды на GitHub-репозиторий с релизом v1.0 и на полное HD-видео. Спасибо за внимание, готов ответить на вопросы и показать работу проекта вживую!")

    out_pptx = os.path.join(OUT_DIR, "Presentation_Tema_09_Evdokimov.pptx")
    prs.save(out_pptx)
    print(f"[Slides] Saved 12-slide GDC Keynote presentation to {out_pptx}")


if __name__ == "__main__":
    build_presentation()
