#!/usr/bin/env python3
"""
Генерация презентации к защите курсовой работы (11 слайдов, 16:9) в единой
визуальной палитре проекта («Солнечный перекрёсток» — тёмный сланец, тёплый
крем, терракота и золотой акцент).

Выход: docs/defense/Presentation_Tema_07_Evdokimov.pptx
"""

import json
import os
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
IMG_DIR = os.path.join(REPO_ROOT, "docs", "img")
FIG_DIR = os.path.join(REPO_ROOT, "results", "figures")
OUT_DIR = os.path.join(REPO_ROOT, "docs", "defense")
os.makedirs(OUT_DIR, exist_ok=True)

# Единая цветовая палитра (согласована с VillagePalette.cs)
C_DARK_BG   = RGBColor(0x18, 0x1E, 0x2A)
C_LIGHT_BG  = RGBColor(0xFA, 0xF7, 0xF2)
C_CARD_BG   = RGBColor(0xFF, 0xFF, 0xFF)
C_TERRACOT  = RGBColor(0xC8, 0x5A, 0x3A)
C_GOLD      = RGBColor(0xD9, 0x9B, 0x2B)
C_SLATE     = RGBColor(0x2B, 0x45, 0x62)
C_TEXT_DARK = RGBColor(0x1F, 0x29, 0x37)
C_TEXT_MUTE = RGBColor(0x5A, 0x64, 0x72)
C_TEXT_LT   = RGBColor(0xF7, 0xEF, 0xE1)
C_GREEN     = RGBColor(0x3F, 0x8E, 0x47)
C_BORDER    = RGBColor(0xE2, 0xD9, 0xCC)

FONT_MAIN = "Liberation Sans"


def load_metrics():
    path = os.path.join(REPO_ROOT, "results", "summary_metrics.json")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def set_bg(slide, color):
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = color


def add_header(slide, title_text, subtitle_text, page_num, total_pages=11):
    set_bg(slide, C_LIGHT_BG)
    # Верхняя декоративная полоса
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(13.333), Inches(0.12))
    bar.fill.solid()
    bar.fill.fore_color.rgb = C_TERRACOT
    bar.line.fill.background()

    # Заголовок
    tb = slide.shapes.add_textbox(Inches(0.55), Inches(0.24), Inches(11.6), Inches(0.55))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = 0
    p = tf.paragraphs[0]
    p.text = title_text
    p.font.name = FONT_MAIN
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = C_DARK_BG

    if subtitle_text:
        p2 = tf.add_paragraph()
        p2.text = subtitle_text
        p2.font.name = FONT_MAIN
        p2.font.size = Pt(12.5)
        p2.font.color.rgb = C_TEXT_MUTE

    # Номер слайда внизу справа
    ft = slide.shapes.add_textbox(Inches(0.55), Inches(7.12), Inches(12.2), Inches(0.28))
    ftf = ft.text_frame
    ftf.margin_left = ftf.margin_top = ftf.margin_right = ftf.margin_bottom = 0
    fp = ftf.paragraphs[0]
    fp.text = f"ВолгГТУ · ИИИ · Тема № 7 · Евдокимов Д. Д. (ИВТ-465)                                                                                                  {page_num} / {total_pages}"
    fp.font.name = FONT_MAIN
    fp.font.size = Pt(9.5)
    fp.font.color.rgb = C_TEXT_MUTE


def add_card(slide, left, top, width, height, fill_color=C_CARD_BG, border_color=C_BORDER):
    sh = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(left), Inches(top), Inches(width), Inches(height))
    sh.adjustments[0] = 0.04
    sh.fill.solid()
    sh.fill.fore_color.rgb = fill_color
    sh.line.color.rgb = border_color
    sh.line.width = Pt(1.0)
    return sh


def add_bullets(slide, left, top, width, height, items, font_size=14, title=None, title_color=C_TERRACOT):
    tb = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_top = tf.margin_right = tf.margin_bottom = Inches(0.05)

    first = True
    if title:
        p = tf.paragraphs[0]
        first = False
        p.text = title
        p.font.name = FONT_MAIN
        p.font.size = Pt(font_size + 2)
        p.font.bold = True
        p.font.color.rgb = title_color
        p.space_after = Pt(6)

    for item in items:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.text = f"•  {item}"
        p.font.name = FONT_MAIN
        p.font.size = Pt(font_size)
        p.font.color.rgb = C_TEXT_DARK
        p.space_after = Pt(5)


def add_picture_fit(slide, img_path, left, top, max_w, max_h):
    from PIL import Image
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
    slide.shapes.add_picture(img_path, Inches(cx), Inches(cy), Inches(w), Inches(h))


def add_kpi_box(slide, left, top, width, height, value, label, accent=C_TERRACOT):
    add_card(slide, left, top, width, height, C_CARD_BG, accent)
    tb = slide.shapes.add_textbox(Inches(left + 0.1), Inches(top + 0.12), Inches(width - 0.2), Inches(height - 0.2))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    p.text = value
    p.font.name = FONT_MAIN
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = accent

    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    p2.text = label
    p2.font.name = FONT_MAIN
    p2.font.size = Pt(11.5)
    p2.font.color.rgb = C_TEXT_MUTE


def build_presentation():
    m = load_metrics()
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # --- Слайд 1: Титульный ---
    s = prs.slides.add_slide(blank)
    set_bg(s, C_DARK_BG)
    # Фоновое превью сцены справа
    add_picture_fit(s, os.path.join(IMG_DIR, "scene_01_morning_overview.png"), 6.45, 0.95, 6.4, 5.2)
    # Левая цветная вертикальная полоса
    bar = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(0), Inches(0), Inches(0.22), Inches(7.5))
    bar.fill.solid()
    bar.fill.fore_color.rgb = C_TERRACOT
    bar.line.fill.background()

    tb = s.shapes.add_textbox(Inches(0.65), Inches(0.75), Inches(5.65), Inches(5.9))
    tf = tb.text_frame
    tf.word_wrap = True

    p = tf.paragraphs[0]
    p.text = "ВОЛГОГРАДСКИЙ ГОСУДАРСТВЕННЫЙ ТЕХНИЧЕСКИЙ УНИВЕРСИТЕТ\nКафедра САПРиПК · Дисциплина «Игровой искусственный интеллект»"
    p.font.name = FONT_MAIN
    p.font.size = Pt(11)
    p.font.color.rgb = C_GOLD
    p.space_after = Pt(18)

    p = tf.add_paragraph()
    p.text = "Разработка системы игрового ИИ для управления распорядком дня неигрового персонажа"
    p.font.name = FONT_MAIN
    p.font.size = Pt(27)
    p.font.bold = True
    p.font.color.rgb = C_TEXT_LT
    p.space_after = Pt(16)

    p = tf.add_paragraph()
    p.text = "Расписание (ScriptableObject) + Конечный автомат (FSM) + Unity 6 NavMesh"
    p.font.name = FONT_MAIN
    p.font.size = Pt(14.5)
    p.font.color.rgb = RGBColor(0x9E, 0xC6, 0xE8)
    p.space_after = Pt(28)

    p = tf.add_paragraph()
    p.text = "Выполнил: студент гр. ИВТ-465 Евдокимов Дмитрий Денисович\nРуководитель: Колесников Никита Сергеевич\nТема № 7 (№ 9 в приказе) · Волгоград, 2026"
    p.font.name = FONT_MAIN
    p.font.size = Pt(12.5)
    p.font.color.rgb = C_TEXT_LT

    # --- Слайд 2: Актуальность и постановка задачи ---
    s = prs.slides.add_slide(blank)
    add_header(s, "Актуальность задачи и индустриальный кейс", "Зачем открытым мирам нужна настраиваемая система суточного распорядка NPC", 2)
    add_card(s, 0.55, 1.15, 5.85, 5.7)
    add_bullets(s, 0.72, 1.32, 5.5, 5.4, [
        "Проблема («кому больно»): дизайнер открытого мира сталкивается с тем, что NPC стоят на месте 24/7 — мир ощущается «мёртвой» декорацией.",
        "Цель работы: создать на Unity 6 понятную, детерминированную и настраиваемую без кода систему суточного ИИ.",
        "Ключевой сценарий: торговец Борис спит дома ночью, утром открывает лавку, днём ходит на рынок, вечером закрывает лавку и отдыхает в таверне.",
        "Доказательство переиспользуемости: в той же сцене живут Пекарь Анна и Стражник Иван на тех же скриптах с разными ScriptableObject-расписаниями.",
        "Метрики успеха: ≥ 6 осмысленных действий/день, 100 % покрытие 24 ч, 100 % проходимость NavMesh, наблюдаемость игроком и FPS ≥ 60.",
    ], font_size=13.5, title="Постановка задачи")

    add_card(s, 6.65, 1.15, 6.15, 5.7)
    add_picture_fit(s, os.path.join(IMG_DIR, "scene_06_baseline_static.png"), 6.8, 1.3, 5.85, 4.35)
    cap = s.shapes.add_textbox(Inches(6.8), Inches(5.78), Inches(5.85), Inches(0.95))
    ctf = cap.text_frame
    ctf.word_wrap = True
    cp = ctf.paragraphs[0]
    cp.text = "Baseline 24/7 (проблема): в полдень 12:45 лавка закрыта, рынок пуст, все 3 NPC неподвижно стоят на стартовых точках (0 действий/день)."
    cp.font.name = FONT_MAIN
    cp.font.size = Pt(12)
    cp.font.color.rgb = C_TEXT_MUTE

    # --- Слайд 3: Обзор подходов ---
    s = prs.slides.add_slide(blank)
    add_header(s, "Обзор подходов и обоснование выбора", "Сравнение архитектур суточного поведения NPC в игровой индустрии", 3)

    rows_data = [
        ["Подход", "Принцип работы", "Преимущества", "Недостатки", "Применимость"],
        ["Расписание (SO) + FSM + NavMesh", "Таблица слотов 0..24 ч + конечный автомат + путь", "100 % детерминизм, правки без кода, O(N), быстрые тесты", "Ограниченная импровизация", "Выбрано"],
        ["Radiant AI (Skyrim)", "Приоритетный стек AI-пакетов + NavMesh", "Индустриальный эталон RPG", "Высокая сложность движка", "Референс"],
        ["Behavior Tree (BT)", "Дерево узлов Selector / Sequence", "Хорошо для тактики и боя", "Громоздкие проверки часов", "Средняя"],
        ["Utility AI (The Sims)", "Выбор действия по кривым полезности", "Органичные потребности", "Трудно гарантировать точный час", "Средняя"],
        ["GOAP (F.E.A.R.)", "Динамический поиск плана действий", "Адаптивность к хаосу", "Избыточен по CPU и отладке", "Низкая"],
    ]
    tbl_shape = s.shapes.add_table(len(rows_data), 5, Inches(0.55), Inches(1.2), Inches(12.23), Inches(4.5))
    tbl = tbl_shape.table
    widths = [2.35, 2.75, 2.85, 2.68, 1.6]
    for idx, w in enumerate(widths):
        tbl.columns[idx].width = Inches(w)

    for r_i, row in enumerate(rows_data):
        for c_i, val in enumerate(row):
            cell = tbl.cell(r_i, c_i)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.fill.solid()
            if r_i == 0:
                cell.fill.fore_color.rgb = C_SLATE
            elif r_i == 1:
                cell.fill.fore_color.rgb = RGBColor(0xEB, 0xF7, 0xEC)
            else:
                cell.fill.fore_color.rgb = C_CARD_BG if r_i % 2 == 0 else RGBColor(0xF5, 0xF1, 0xEA)
            p = cell.text_frame.paragraphs[0]
            p.text = val
            p.font.name = FONT_MAIN
            p.font.size = Pt(12 if r_i > 0 else 12.5)
            p.font.bold = (r_i == 0 or r_i == 1 and c_i in (0, 4))
            p.font.color.rgb = C_TEXT_LT if r_i == 0 else (C_GREEN if (r_i == 1 and c_i == 4) else C_TEXT_DARK)

    add_card(s, 0.55, 5.9, 12.23, 0.95, RGBColor(0xFF, 0xF8, 0xEC), C_GOLD)
    add_bullets(s, 0.72, 5.98, 11.9, 0.8, [
        "Вывод: облегчённый аналог Radiant AI (ScriptableObject + приоритетный DailyScheduleResolver + FSM + NavMesh) закрывает задачу дизайнера с минимальной сложностью кода и 100 % тестируемостью (ADR-0001..0003).",
    ], font_size=13)

    # --- Слайд 4: Архитектура ---
    s = prs.slides.add_slide(blank)
    add_header(s, "Компонентная архитектура системы", "Чёткое разделение данных дизайнера, чистого C#-ядра и слоя Unity 6", 4)
    add_card(s, 0.55, 1.12, 12.23, 5.05)
    add_picture_fit(s, os.path.join(IMG_DIR, "fig1_architecture.png"), 0.7, 1.22, 11.9, 4.85)
    add_bullets(s, 0.55, 6.26, 12.23, 0.75, [
        "Чистое ядро (ClockModel, DailyScheduleResolver, StateMachine<NpcState>) не зависит от UnityEngine → 13 EditMode-тестов выполняются за 0.04 с.",
    ], font_size=13)

    # --- Слайд 5: Граф FSM и расписание ---
    s = prs.slides.add_slide(blank)
    add_header(s, "Конечный автомат (FSM) и суточные расписания", "Полный 24-часовой цикл с поддержкой переноса через полночь (22:00 → 06:00)", 5)
    add_card(s, 0.55, 1.12, 5.75, 5.78)
    add_picture_fit(s, os.path.join(IMG_DIR, "fig2_fsm_graph.png"), 0.65, 1.2, 5.55, 5.62)

    add_card(s, 6.5, 1.12, 6.28, 5.78)
    add_bullets(s, 6.68, 1.28, 5.95, 5.45, [
        "Торговец Борис (9 слотов, 100 % покрытие 24 ч): Сон дома (22–06) → Подъём (06:00) → Открытие лавки (06:45) → Торговля (08–12) → Рынок (12–14, приоритет 3) → Торговля (14–18) → Закрытие лавки (18–19) → Таверна (19–21:30) → Возврат домой.",
        "Пекарь Анна (6 слотов): ранний подъём в 05:00 → выпечка в пекарне → рынок (11–13) → продажа хлеба → отдых у колодца и таверны → сон.",
        "Стражник Иван (6 слотов): ночной пост у южных ворот (22–04) → отдых в башне → патруль у колодца и на рынке → вечерний обход таверны.",
        "Взаимодействие с миром: вход Бориса в OpeningShop/WorkingAtShop автоматически меняет табличку «ЛАВКА ОТКРЫТА» и включает свет над прилавком; уход домой включает дым из трубы.",
    ], font_size=13.2, title="Переиспользуемость на 3 жителях деревни")

    # --- Слайд 6: 3D-сцена (Blender + NavMesh) ---
    s = prs.slides.add_slide(blank)
    add_header(s, "3D-сцена деревни «Солнечный перекрёсток» и NavMesh", "17 стилизованных 3D-моделей (Blender 5.3) + AI Navigation 2.0 (Unity 6 URP)", 6)
    add_card(s, 0.55, 1.12, 6.35, 5.75)
    add_picture_fit(s, os.path.join(IMG_DIR, "fig3_village_map.png"), 0.65, 1.2, 6.15, 5.55)

    add_card(s, 7.1, 1.12, 5.68, 3.6)
    add_picture_fit(s, os.path.join(IMG_DIR, "assets_showcase.png"), 7.22, 1.22, 5.44, 3.4)

    add_card(s, 7.1, 4.88, 5.68, 1.99)
    add_bullets(s, 7.25, 4.98, 5.38, 1.85, [
        "17 воспроизводимых FBX-моделей из Python-скрипта Blender: 5 зданий, 2 прилавка, колодец, ворота, фонари, деревья и 3 NPC с суставами.",
        "NavMeshSurface: 13 точек LocationPoint, 17/17 проверенных маршрутов PathComplete, автоматический обход зданий и препятствий.",
    ], font_size=12.3, title="Технологические детали")

    # --- Слайд 7: Демонстрация — Утро и День ---
    s = prs.slides.add_slide(blank)
    add_header(s, "Визуальная демонстрация: Утро и День", "Торговец Борис открывает лавку (09:30) и отправляется за товаром на рынок (12:45)", 7)
    add_card(s, 0.55, 1.12, 6.0, 5.75)
    add_picture_fit(s, os.path.join(IMG_DIR, "scene_02_shop_closeup.png"), 0.67, 1.24, 5.76, 4.4)
    add_bullets(s, 0.7, 5.72, 5.7, 1.05, [
        "09:30 (Утро): вывеска «ЛАВКА ОТКРЫТА», Борис за прилавком с процедурной анимацией работы, Анна печёт хлеб.",
    ], font_size=12.5)

    add_card(s, 6.78, 1.12, 6.0, 5.75)
    add_picture_fit(s, os.path.join(IMG_DIR, "scene_03_noon_market.png"), 6.9, 1.24, 5.76, 4.4)
    add_bullets(s, 6.93, 5.72, 5.7, 1.05, [
        "12:45 (Полдень): лавка закрыта на обед («ЛАВКА ЗАКРЫТА»), Борис и Анна на рынке, Иван патрулирует площадь.",
    ], font_size=12.5)

    # --- Слайд 8: Демонстрация — Закат и Ночь ---
    s = prs.slides.add_slide(blank)
    add_header(s, "Визуальная демонстрация: Закат и Ночь", "Динамическое освещение URP (ACES + Bloom), авто-фонари, таверна (19:30) и сон (23:00)", 8)
    add_card(s, 0.55, 1.12, 6.0, 5.75)
    add_picture_fit(s, os.path.join(IMG_DIR, "scene_04_sunset_tavern.png"), 0.67, 1.24, 5.76, 4.4)
    add_bullets(s, 0.7, 5.72, 5.7, 1.05, [
        "19:30 (Вечер): тёплый закат, автоматически зажглись 7 уличных фонарей и окна; Борис, Анна и Иван отдыхают у таверны.",
    ], font_size=12.5)

    add_card(s, 6.78, 1.12, 6.0, 5.75)
    add_picture_fit(s, os.path.join(IMG_DIR, "scene_05_night_village.png"), 6.9, 1.24, 5.76, 4.4)
    add_bullets(s, 6.93, 5.72, 5.7, 1.05, [
        "23:00 (Ночь): Борис и Анна спят дома (бейдж «Спит дома (Zzz)»), Стражник Иван несёт ночную вахту у южных ворот.",
    ], font_size=12.5)

    # --- Слайд 9: Эксперименты — A/B сравнение ---
    s = prs.slides.add_slide(blank)
    add_header(s, "Экспериментальная оценка: Baseline vs Предложенная система", "Воспроизводимый прогон в Unity PlayMode (3 полных игровых дня, seed=42)", 9)
    add_kpi_box(s, 0.55, 1.12, 2.85, 1.18, f"{m['boris_actions_per_day']:.1f} / день", "Действий Бориса (Baseline: 0)", C_TERRACOT)
    add_kpi_box(s, 3.68, 1.12, 2.85, 1.18, f"{m['boris_distance_per_day_m']:.1f} м/д", "Путь Бориса по NavMesh", C_SLATE)
    add_kpi_box(s, 6.81, 1.12, 2.85, 1.18, f"{m['nav_path_success_rate']*100:.0f} %", "Успешность путей NavMesh", C_GREEN)
    add_kpi_box(s, 9.93, 1.12, 2.85, 1.18, "15 / 15", "EditMode + PlayMode тестов", C_GOLD)

    add_card(s, 0.55, 2.48, 12.23, 4.4)
    add_picture_fit(s, os.path.join(FIG_DIR, "fig_ab_comparison.png"), 0.72, 2.58, 11.9, 4.2)

    # --- Слайд 10: Динамика суток и масштабируемость ---
    s = prs.slides.add_slide(blank)
    add_header(s, "Динамика суточного цикла и масштабируемость (3–50 NPC)", "Фактическая диаграмма Ганта из лога Unity и нагрузочный бенчмарк", 10)
    add_card(s, 0.55, 1.12, 12.23, 2.85)
    add_picture_fit(s, os.path.join(FIG_DIR, "fig_daily_gantt.png"), 0.7, 1.2, 11.9, 2.68)

    add_card(s, 0.55, 4.1, 12.23, 2.82)
    add_picture_fit(s, os.path.join(FIG_DIR, "fig_scalability.png"), 0.7, 4.18, 11.9, 2.66)

    # --- Слайд 11: Заключение ---
    s = prs.slides.add_slide(blank)
    add_header(s, "Заключение и итоги работы", "Все поставленные задачи выполнены и подтверждены тестами и метриками", 11)
    add_card(s, 0.55, 1.15, 7.2, 5.65)
    add_bullets(s, 0.75, 1.32, 6.85, 5.3, [
        "Разработана и реализована на Unity 6 (URP + AI Navigation 2.0) система суточного распорядка дня NPC на базе ScriptableObject + FSM + NavMesh.",
        "Собрана стилизованная 3D-деревня «Солнечный перекрёсток» (17 моделей в Blender 5.3), динамическое освещение суток, HUD, бейджи и телеметрия.",
        f"Подтверждены метрики: Борис совершает {m['boris_actions_per_day']:.1f} действий/день ({m['boris_distance_per_day_m']:.1f} м/день) против 0 в Baseline; 100 % путей PathComplete; 50 активных агентов тратят всего {m['scalability_50_eval_us']:.1f} мкс на решатель и {m['scalability_50_agents_ms']:.2f} мс на кадр.",
        "Автоматизация: 13 EditMode + 2 PlayMode теста (100 % Passed), воспроизводимые CSV-логи, 300 DPI графики, видеодемонстрация и Linux-билд.",
        "Развитие: добавление приоритетных прерываний (дождь, тревога), динамический диалог с игроком и расписание на 7 дней недели.",
    ], font_size=13.3, title="Основные результаты")

    add_card(s, 8.0, 1.15, 4.78, 5.65, C_DARK_BG, C_GOLD)
    add_picture_fit(s, os.path.join(IMG_DIR, "scene_05_night_village.png"), 8.15, 1.32, 4.48, 3.0)
    tb = s.shapes.add_textbox(Inches(8.18), Inches(4.55), Inches(4.42), Inches(2.0))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    p.text = "Спасибо за внимание!\nГотов ответить на вопросы\nи показать работу проекта"
    p.font.name = FONT_MAIN
    p.font.size = Pt(16)
    p.font.bold = True
    p.font.color.rgb = C_TEXT_LT
    p.space_after = Pt(10)

    p2 = tf.add_paragraph()
    p2.alignment = PP_ALIGN.CENTER
    p2.text = "Евдокимов Д. Д. · ИВТ-465 · ВолгГТУ 2026"
    p2.font.name = FONT_MAIN
    p2.font.size = Pt(11.5)
    p2.font.color.rgb = C_GOLD

    out_pptx = os.path.join(OUT_DIR, "Presentation_Tema_07_Evdokimov.pptx")
    prs.save(out_pptx)
    print(f"[Slides] Saved 11-slide presentation to {out_pptx}")


if __name__ == "__main__":
    build_presentation()
