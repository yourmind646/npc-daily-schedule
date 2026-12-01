#!/usr/bin/env python3
"""
Генератор премиальных тёмно-тематических визуальных ассетов для GDC-презентации
(docs/defense/media/):
  - Кинематографичные фоны 1920x1080 (титул, финал, студийный dark ambient)
  - Тёмный граф конечного автомата FSM (Graphviz)
  - Тактическая карта-схема деревни «Солнечный перекрёсток»
  - Тёмные Keynote-графики (A/B, суточный Гант, масштабируемость 3..50 NPC)
  - Окно синтаксически подсвеченного кода ScheduleEntry.cs (JetBrains Mono)
  - QR-коды на GitHub-репозиторий и HD-видео на Google Диске
"""

import os
import subprocess
import numpy as np
import pandas as pd
import qrcode
from PIL import Image, ImageDraw, ImageFilter, ImageFont
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from matplotlib.lines import Line2D

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
IMG_DIR = os.path.join(REPO_ROOT, "docs", "img")
RAW_DIR = os.path.join(REPO_ROOT, "results", "raw")
MEDIA_DIR = os.path.join(REPO_ROOT, "docs", "defense", "media")
os.makedirs(MEDIA_DIR, exist_ok=True)

GITHUB_URL = "https://github.com/yourmind646/npc-daily-schedule"
VIDEO_URL = "https://drive.google.com/file/d/1vXuTw_xf8EBJ3gx_6SnNkm-41UhuXUP4/view?usp=sharing"

# Палитра GDC Keynote (согласована с VillagePalette.cs)
BG_HEX = "#0E131D"
CARD_HEX = "#151D2B"
GRID_HEX = "#273349"
TEXT_MAIN = "#F1F5F9"
TEXT_MUTE = "#94A3B8"
C_TERRA = "#E86F4B"
C_GOLD = "#F2B441"
C_CYAN = "#38BDF8"
C_EMERALD = "#34D399"
C_CRIMSON = "#F43F5E"
C_VIOLET = "#A78BFA"

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.unicode_minus"] = False


def make_ambient_bg():
    """1920x1080 глубокий студийный фон с мягкими радиальными акцентами и тонкой сеткой."""
    W, H = 1920, 1080
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)

    # Базовый глубокий градиент #0D121B -> #111827
    base_r = 13.0 + (x / W) * 5.0 + (y / H) * 3.0
    base_g = 18.0 + (x / W) * 6.0 + (y / H) * 4.0
    base_b = 27.0 + (x / W) * 9.0 + (y / H) * 6.0

    # Тёплое терракотово-золотое свечение в правом верхнем углу
    d1 = np.sqrt(((x - W * 0.88) / 760.0) ** 2 + ((y - H * 0.08) / 520.0) ** 2)
    g1 = np.clip(1.0 - d1, 0.0, 1.0) ** 2.2
    base_r += g1 * 48.0
    base_g += g1 * 22.0
    base_b += g1 * 12.0

    # Холодное голубое свечение в левом нижнем углу
    d2 = np.sqrt(((x - W * 0.10) / 700.0) ** 2 + ((y - H * 0.92) / 500.0) ** 2)
    g2 = np.clip(1.0 - d2, 0.0, 1.0) ** 2.2
    base_r += g2 * 10.0
    base_g += g2 * 28.0
    base_b += g2 * 52.0

    arr = np.stack([
        np.clip(base_r, 0, 255),
        np.clip(base_g, 0, 255),
        np.clip(base_b, 0, 255),
    ], axis=-1).astype(np.uint8)
    img = Image.fromarray(arr, mode="RGB").convert("RGBA")

    # Едва заметная инженерная точечная сетка
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    step = 42
    for gx in range(21, W, step):
        for gy in range(21, H, step):
            draw.ellipse((gx - 1, gy - 1, gx + 1, gy + 1), fill=(148, 163, 184, 22))
    out = Image.alpha_composite(img, overlay).convert("RGB")
    path = os.path.join(MEDIA_DIR, "bg_dark_ambient.png")
    out.save(path, optimize=True)
    print(f"[Asset] {path}")


def make_hero_backdrop(src_name: str, out_name: str, left_dark: float = 0.97, right_dark: float = 0.22):
    """Full-bleed кинематографичный фон без HUD-плашек для титульного и финального слайдов."""
    W, H = 1920, 1080
    raw = Image.open(os.path.join(IMG_DIR, src_name)).convert("RGB")
    rw, rh = raw.size
    # Чистый 16:9 кроп центральной 3D-деревни (убираем HUD по углам кадра!)
    crop_top = int(rh * 0.16)
    crop_bot = int(rh * 0.90)
    ch = crop_bot - crop_top
    cw = int(ch * (W / H))
    crop_left = max(0, min(rw - cw, int(rw * 0.14)))
    src = raw.crop((crop_left, crop_top, crop_left + cw, crop_bot)).resize((W, H), Image.LANCZOS).convert("RGBA")

    # Плавная горизонтальная и нижняя кинематографичная виньетка
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    t_x = np.clip((x / W - 0.14) / 0.56, 0.0, 1.0)
    smooth = t_x * t_x * (3.0 - 2.0 * t_x)
    alpha = left_dark * (1.0 - smooth) + right_dark * smooth

    # Лёгкое затемнение у верхнего и нижнего края
    edge_v = np.clip((y / H - 0.80) / 0.20, 0.0, 1.0) ** 1.6 * 0.42
    edge_t = np.clip((0.12 - y / H) / 0.12, 0.0, 1.0) ** 1.6 * 0.35
    alpha = np.clip(alpha + edge_v + edge_t, 0.0, 0.97)

    tint = np.zeros((H, W, 4), dtype=np.uint8)
    tint[:, :, 0] = 12
    tint[:, :, 1] = 17
    tint[:, :, 2] = 27
    tint[:, :, 3] = (alpha * 255.0).astype(np.uint8)

    merged = Image.alpha_composite(src, Image.fromarray(tint, mode="RGBA"))

    # Лёгкий тёплый акцент-ореол в верхнем левом углу
    d = np.sqrt(((x - W * 0.12) / 560.0) ** 2 + ((y - H * 0.16) / 420.0) ** 2)
    glow = np.clip(1.0 - d, 0.0, 1.0) ** 2.3
    glow_arr = np.zeros((H, W, 4), dtype=np.uint8)
    glow_arr[:, :, 0] = 232
    glow_arr[:, :, 1] = 111
    glow_arr[:, :, 2] = 75
    glow_arr[:, :, 3] = (glow * 46.0).astype(np.uint8)
    merged = Image.alpha_composite(merged, Image.fromarray(glow_arr, mode="RGBA")).convert("RGB")

    path = os.path.join(MEDIA_DIR, out_name)
    merged.save(path, optimize=True)
    print(f"[Asset] {path}")


def make_dark_fsm_graph():
    """Тёмный граф конечного автомата (FSM) Торговца Бориса для слайда 5."""
    dot = r"""
digraph DarkFSM {
    rankdir=TB;
    dpi=300;
    bgcolor="#151D2B";
    pad="0.18";
    nodesep="0.34";
    ranksep="0.42";
    fontname="DejaVu Sans";
    node [shape=box, style="rounded,filled", fontname="DejaVu Sans", fontsize=10.5, fontcolor="#F8FAFC", penwidth=2.0, margin="0.16,0.09"];
    edge [fontname="DejaVu Sans", fontsize=9.0, color="#94A3B8", fontcolor="#CBD5E1", arrowsize=0.75, penwidth=1.6];

    Sleeping      [label="Sleeping · 22:00–06:00\nСон дома (Zzz)", fillcolor="#1E2942", color="#818CF8"];
    WakingUp      [label="WakingUp · 06:00–06:45\nПодъём дома", fillcolor="#2E261C", color="#F2B441"];
    TravOpen      [label="Traveling (NavMesh)\nПереход к лавке", fillcolor="#162A3E", color="#38BDF8"];
    OpeningShop   [label="OpeningShop · 06:45–08:00\nВывеска «ОТКРЫТО»", fillcolor="#163026", color="#34D399"];
    WorkingShop   [label="WorkingAtShop · 08–12 / 14–18\nТорговля за прилавком", fillcolor="#173828", color="#34D399"];
    TravMarket    [label="Traveling (NavMesh)\nПереход на рынок", fillcolor="#162A3E", color="#38BDF8"];
    Market        [label="ShoppingAtMarket · 12–14\nПриоритет 3 · Лавка закрыта", fillcolor="#332617", color="#F59E0B"];
    ClosingShop   [label="ClosingShop · 18:00–19:00\nЗакрытие · Фонари ВКЛ", fillcolor="#36201B", color="#E86F4B"];
    TravTavern    [label="Traveling (NavMesh)\nПереход в таверну", fillcolor="#162A3E", color="#38BDF8"];
    Tavern        [label="RestingAtTavern · 19:00–21:30\nВечерний отдых", fillcolor="#341B29", color="#F472B6"];
    ReturnHome    [label="ReturningHome · 21:30–22:00\nВозврат домой", fillcolor="#251F3A", color="#A78BFA"];

    { rank=same; Sleeping; WakingUp; }
    { rank=same; TravOpen; OpeningShop; }
    { rank=same; WorkingShop; TravMarket; }
    { rank=same; Market; ClosingShop; }
    { rank=same; TravTavern; Tavern; }

    Sleeping -> WakingUp [label=" 06:00"];
    WakingUp -> TravOpen [label=" 06:45"];
    TravOpen -> OpeningShop [label=" ≤ 0.75 м"];
    OpeningShop -> WorkingShop [label=" 08:00"];
    WorkingShop -> TravMarket [label=" 12:00"];
    TravMarket -> Market [label=" ≤ 0.75 м"];
    Market -> TravOpen [label=" 14:00 (возврат)", style=dashed, color="#38BDF8", fontcolor="#7DD3FC"];
    TravOpen -> WorkingShop [label=" 14:00+", style=dashed, color="#38BDF8", fontcolor="#7DD3FC"];
    WorkingShop -> ClosingShop [label=" 18:00"];
    ClosingShop -> TravTavern [label=" 19:00"];
    TravTavern -> Tavern [label=" ≤ 0.75 м"];
    Tavern -> ReturnHome [label=" 21:30"];
    ReturnHome -> Sleeping [label=" ≤ 0.75 м"];
}
"""
    dot_path = "/tmp/dark_fsm.dot"
    out_png = os.path.join(MEDIA_DIR, "dark_fsm_graph.png")
    with open(dot_path, "w", encoding="utf-8") as f:
        f.write(dot)
    subprocess.run(["dot", "-Tpng", dot_path, "-o", out_png], check=True)
    os.remove(dot_path)
    print(f"[Asset] {out_png}")


def make_dark_village_map():
    """Тактическая dark-mode карта деревни «Солнечный перекрёсток» с маршрутами NavMesh."""
    fig, ax = plt.subplots(figsize=(9.2, 7.2), dpi=300)
    fig.patch.set_facecolor(CARD_HEX)
    ax.set_facecolor("#101723")
    ax.set_xlim(-24.5, 21.5)
    ax.set_ylim(-22.5, 17.5)
    ax.set_aspect("equal")

    # Мощёная зона NavMeshSurface
    roads = [
        (-8.5, -8.5, 17.0, 13.0),
        (-10.6, -3.75, 4.2, 12.5),
        (-20.25, -3.9, 11.5, 3.8),
        (-0.5, 2.75, 4.0, 9.5),
        (8.25, -3.25, 4.5, 11.5),
        (-2.4, -18.5, 4.8, 12.0),
        (-10.75, 4.4, 23.5, 3.6),
    ]
    for rx, ry, rw, rh in roads:
        ax.add_patch(mpatches.Rectangle((rx, ry), rw, rh, facecolor="#1E293B", edgecolor="#334155", lw=1.0, zorder=1))

    # Здания (контрастная тёмная палитра с цветными контурами)
    buildings = [
        (-18.5, -1.8, 5.8, 5.2, "#3B2821", "#E86F4B", "Дом\nБориса"),
        (-9.5,  10.2, 5.8, 4.4, "#4A2520", "#FB7185", "Лавка\nБориса"),
        ( 1.5,  12.2, 5.4, 4.2, "#423219", "#F2B441", "Пекарня\nАнны"),
        (13.2,   9.8, 8.2, 5.4, "#1C3247", "#38BDF8", "Таверна\n«Золотая кружка»"),
        (-12.5, -12.5, 5.2, 3.8, "#1E2D45", "#818CF8", "Сторожевая\nбашня"),
        (-4.2,  -4.6, 4.2, 1.8, "#4A261E", "#E86F4B", "Фрукты"),
        ( 4.2,  -4.6, 4.2, 1.8, "#1C364A", "#38BDF8", "Посуда"),
        ( 0.0,   1.2, 3.4, 2.2, "#17373B", "#34D399", "Колодец"),
        ( 0.0, -18.5, 6.8, 1.8, "#293140", "#94A3B8", "Южные ворота"),
    ]
    for cx, cy, w, h, fcol, ecol, lbl in buildings:
        ax.add_patch(FancyBboxPatch(
            (cx - w / 2, cy - h / 2), w, h,
            boxstyle="round,pad=0.22", facecolor=fcol, edgecolor=ecol, lw=1.7, zorder=3
        ))
        ax.text(cx, cy, lbl, ha="center", va="center", color="#F8FAFC", fontsize=8.3, fontweight="bold", zorder=4)

    # Маршруты с мягким свечением
    def draw_route(pts, color, ls, lw, rad_fn):
        for i in range(len(pts) - 1):
            p1, p2 = pts[i], pts[i + 1]
            r = rad_fn(i)
            # Glow pass
            ax.add_patch(FancyArrowPatch(
                p1, p2, connectionstyle=f"arc3,rad={r}",
                color=color, lw=lw + 3.0, alpha=0.18, arrowstyle="-|>", mutation_scale=15, zorder=4
            ))
            ax.add_patch(FancyArrowPatch(
                p1, p2, connectionstyle=f"arc3,rad={r}",
                color=color, lw=lw, linestyle=ls, arrowstyle="-|>", mutation_scale=14, zorder=5
            ))

    boris_pts = [(-14.6, -2.5), (-8.5, 6.2), (-4.0, -6.2), (-8.5, 6.2), (11.6, 6.1), (-14.6, -2.5)]
    anna_pts  = [(4.6, 9.5), (1.2, 8.6), (4.0, -6.2), (2.4, 0.6), (9.2, 4.0), (4.6, 9.5)]
    ivan_pts  = [(-10.2, -10.5), (2.4, 0.6), (0.0, -4.2), (0.0, -15.5), (6.8, 5.6), (-10.2, -10.5)]

    draw_route(boris_pts, C_TERRA, "-",  2.4, lambda i: 0.14 if i in (1, 2) else 0.08)
    draw_route(anna_pts,  C_GOLD,  "--", 2.0, lambda i: -0.12)
    draw_route(ivan_pts,  C_CYAN,  "-.", 1.9, lambda i: 0.10)

    loc_dots = [
        (-14.6, -2.5, "1"), (-8.5, 6.2, "2"), (-4.0, -6.2, "3"),
        (11.6, 6.1, "4"), (1.2, 8.6, "5"), (4.0, -6.2, "6"),
        (2.4, 0.6, "7"), (0.0, -15.5, "8"), (-10.2, -10.5, "9"),
        (6.8, 5.6, "10"),
    ]
    for lx, ly, num in loc_dots:
        ax.scatter(lx, ly, s=145, facecolor="#F8FAFC", edgecolor=BG_HEX, lw=1.6, zorder=6)
        ax.text(lx, ly, num, ha="center", va="center", fontsize=8.0, fontweight="bold", color=BG_HEX, zorder=7)

    legend_items = [
        Line2D([0], [0], color=C_TERRA, lw=2.5, label="Торговец Борис (8 действий/сут)"),
        Line2D([0], [0], color=C_GOLD,  lw=2.1, ls="--", label="Пекарь Анна (6 действий/сут)"),
        Line2D([0], [0], color=C_CYAN,  lw=2.0, ls="-.", label="Стражник Иван (патруль 24/7)"),
        mpatches.Patch(facecolor="#1E293B", edgecolor="#334155", label="NavMeshSurface (13 точек, 17/17 путей)"),
    ]
    leg = ax.legend(
        handles=legend_items, loc="lower center", bbox_to_anchor=(0.5, -0.16),
        ncol=2, frameon=True, facecolor="#0E131D", edgecolor="#273349", fontsize=9.0
    )
    for t in leg.get_texts():
        t.set_color(TEXT_MAIN)

    ax.tick_params(colors=TEXT_MUTE, labelsize=8.5)
    for sp in ax.spines.values():
        sp.set_color("#273349")
    ax.set_xlabel("X, м", color=TEXT_MUTE, fontsize=9.5)
    ax.set_ylabel("Z, м", color=TEXT_MUTE, fontsize=9.5)
    ax.grid(True, linestyle=":", alpha=0.28, color="#64748B")

    out_png = os.path.join(MEDIA_DIR, "dark_village_map.png")
    plt.tight_layout()
    plt.savefig(out_png, dpi=300, facecolor=CARD_HEX, bbox_inches="tight")
    plt.close()
    print(f"[Asset] {out_png}")


def make_dark_ab_chart():
    """Тёмный Keynote-график A/B сравнения (Proposed vs Baseline 24/7)."""
    df = pd.read_csv(os.path.join(RAW_DIR, "ab_comparison_summary.csv"))
    prop = df[df["mode"] == "proposed"].sort_values("npc_id")
    base = df[df["mode"] == "baseline"].sort_values("npc_id")
    names = [n.replace(" ", "\n") for n in prop["npc_name"].tolist()]
    x = np.arange(len(names))
    w = 0.34

    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.1), dpi=300)
    fig.patch.set_facecolor(CARD_HEX)

    for ax in axes:
        ax.set_facecolor("#101723")
        ax.tick_params(colors=TEXT_MAIN, labelsize=10)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color("#334155")
        ax.grid(axis="y", linestyle=":", alpha=0.28, color="#64748B")

    # Левый: действий/день
    ax = axes[0]
    b1 = ax.bar(x - w / 2, base["actions_per_day"], w, label="Baseline 24/7 (статичный)", color="#475569", edgecolor="#64748B", lw=1.0)
    b2 = ax.bar(x + w / 2, prop["actions_per_day"], w, label="Предложенная система (ИИ)", color=C_TERRA, edgecolor="#FDBA74", lw=1.0)
    ax.set_title("Осмысленных действий за игровые сутки", color=TEXT_MAIN, fontsize=12, fontweight="bold", pad=12)
    ax.set_ylabel("Действий / день", color=TEXT_MUTE, fontsize=10.5)
    ax.set_xticks(x)
    ax.set_xticklabels(names, color=TEXT_MAIN, fontsize=10, fontweight="bold")
    ax.set_ylim(0, 11.2)
    leg = ax.legend(fontsize=9.2, loc="upper left", facecolor="#151D2B", edgecolor="#334155")
    for t in leg.get_texts():
        t.set_color(TEXT_MAIN)
    for bar, col in [(b, "#94A3B8") for b in b1] + [(b, "#FDBA74") for b in b2]:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 0.28, f"{h:.1f}", ha="center", va="bottom",
                fontsize=10.5, fontweight="bold", color=col)

    # Правый: дистанция NavMesh/день
    ax = axes[1]
    b1 = ax.bar(x - w / 2, base["distance_per_day_m"], w, label="Baseline 24/7 (статичный)", color="#475569", edgecolor="#64748B", lw=1.0)
    b2 = ax.bar(x + w / 2, prop["distance_per_day_m"], w, label="Предложенная система (ИИ)", color=C_CYAN, edgecolor="#BAE6FD", lw=1.0)
    ax.set_title("Пройденная дистанция по NavMesh за сутки", color=TEXT_MAIN, fontsize=12, fontweight="bold", pad=12)
    ax.set_ylabel("Дистанция, м / день", color=TEXT_MUTE, fontsize=10.5)
    ax.set_xticks(x)
    ax.set_xticklabels(names, color=TEXT_MAIN, fontsize=10, fontweight="bold")
    ax.set_ylim(0, 118)
    leg = ax.legend(fontsize=9.2, loc="upper left", facecolor="#151D2B", edgecolor="#334155")
    for t in leg.get_texts():
        t.set_color(TEXT_MAIN)
    for bar, col in [(b, "#94A3B8") for b in b1] + [(b, "#7DD3FC") for b in b2]:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 2.4, f"{h:.1f} м", ha="center", va="bottom",
                fontsize=10.5, fontweight="bold", color=col)

    out_png = os.path.join(MEDIA_DIR, "dark_ab_comparison.png")
    plt.tight_layout(w_pad=3.0)
    plt.savefig(out_png, dpi=300, facecolor=CARD_HEX, bbox_inches="tight")
    plt.close()
    print(f"[Asset] {out_png}")


def make_dark_gantt_chart():
    """Просторный тёмный Keynote-Гант реального 24-часового лога Unity PlayMode."""
    df_tr = pd.read_csv(os.path.join(RAW_DIR, "proposed_3days_transitions.csv"))
    target_day = 2 if (df_tr["day"] == 2).any() else int(df_tr["day"].min())
    day_df = df_tr[(df_tr["day"] == target_day) & (df_tr["mode"] == "proposed")].copy()

    state_colors = {
        "Sleeping":         "#6366F1",
        "WakingUp":         "#F2B441",
        "Traveling":        "#38BDF8",
        "OpeningShop":      "#4ADE80",
        "WorkingAtShop":    "#10B981",
        "ShoppingAtMarket": "#F59E0B",
        "BakingBread":      "#FB923C",
        "Patrolling":       "#0EA5E9",
        "ClosingShop":      "#E86F4B",
        "RestingAtTavern":  "#EC4899",
        "ReturningHome":    "#A78BFA",
    }
    state_ru = {
        "Sleeping":         "Сон дома",
        "WakingUp":         "Подъём",
        "Traveling":        "В пути (NavMesh)",
        "OpeningShop":      "Открытие лавки",
        "WorkingAtShop":    "Торговля в лавке",
        "ShoppingAtMarket": "На рынке",
        "BakingBread":      "Работа в пекарне",
        "Patrolling":       "Патруль / караул",
        "ClosingShop":      "Закрытие лавки",
        "RestingAtTavern":  "Отдых в таверне",
        "ReturningHome":    "Возврат домой",
    }
    order = ["merchant_boris", "baker_anna", "guard_ivan"]
    labels = {
        "merchant_boris": "Торговец Борис\n(8 слотов/сут)",
        "baker_anna":     "Пекарь Анна\n(6 слотов/сут)",
        "guard_ivan":     "Стражник Иван\n(6 слотов/сут)",
    }

    fig, ax = plt.subplots(figsize=(12.4, 4.85), dpi=300)
    fig.patch.set_facecolor(CARD_HEX)
    ax.set_facecolor("#0F1522")

    # Мягкая подсветка фаз суток на фоне
    ax.axvspan(0, 6, color="#1E1B4B", alpha=0.42, zorder=0)
    ax.axvspan(6, 9, color="#78350F", alpha=0.20, zorder=0)
    ax.axvspan(9, 18, color="#0C4A6E", alpha=0.16, zorder=0)
    ax.axvspan(18, 21.5, color="#7C2D12", alpha=0.26, zorder=0)
    ax.axvspan(21.5, 24, color="#1E1B4B", alpha=0.42, zorder=0)

    # Подписи фаз суток сверху
    phase_lbls = [(3.0, "НОЧЬ"), (7.5, "УТРО"), (13.5, "ДЕНЬ"), (19.75, "ЗАКАТ"), (22.75, "НОЧЬ")]
    for px, plbl in phase_lbls:
        ax.text(px, 2.58, plbl, ha="center", va="center", fontsize=8.5, fontweight="bold", color="#94A3B8", alpha=0.85)

    used_states = set()
    for row_idx, npc_id in enumerate(order):
        sub = day_df[day_df["npc_id"] == npc_id].sort_values("game_hour")
        y = len(order) - 1 - row_idx
        prev_h = 0.0
        prev_st = sub.iloc[0]["from_state"] if not sub.empty else "Sleeping"

        for _, r in sub.iterrows():
            h = float(r["game_hour"])
            if h > prev_h:
                col = state_colors.get(prev_st, "#64748B")
                ax.barh(y, h - prev_h, left=prev_h, height=0.56, color=col, edgecolor="#0E131D", linewidth=1.1, zorder=3)
                used_states.add(prev_st)
            prev_h = h
            prev_st = r["to_state"]

        if prev_h < 24.0:
            col = state_colors.get(prev_st, "#64748B")
            ax.barh(y, 24.0 - prev_h, left=prev_h, height=0.56, color=col, edgecolor="#0E131D", linewidth=1.1, zorder=3)
            used_states.add(prev_st)

    ax.set_ylim(-0.55, 2.75)
    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([labels[k] for k in reversed(order)], fontsize=10.5, fontweight="bold", color=TEXT_MAIN)
    ax.set_xlim(0, 24)
    ax.set_xticks(range(0, 25, 2))
    ax.set_xticklabels([f"{h:02d}:00" for h in range(0, 25, 2)], fontsize=9.8, color=TEXT_MAIN, fontweight="bold")
    ax.set_xlabel("Игровое время суток (день 2 симуляции, seed = 42)", fontsize=10.5, color=TEXT_MUTE, labelpad=8)
    ax.grid(axis="x", linestyle=":", alpha=0.35, color="#64748B", zorder=1)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color("#334155")

    handles = [
        mpatches.Patch(facecolor=state_colors[s], edgecolor="#0E131D", label=state_ru[s])
        for s in state_colors if s in used_states
    ]
    leg = ax.legend(
        handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.20),
        ncol=5, fontsize=9.3, frameon=True, facecolor="#0E131D", edgecolor="#273349"
    )
    for t in leg.get_texts():
        t.set_color(TEXT_MAIN)

    out_png = os.path.join(MEDIA_DIR, "dark_daily_gantt.png")
    plt.tight_layout()
    plt.savefig(out_png, dpi=300, facecolor=CARD_HEX, bbox_inches="tight")
    plt.close()
    print(f"[Asset] {out_png}")


def make_dark_scalability_chart():
    """Тёмный Keynote-график масштабируемости (3..50 NavMesh-агентов)."""
    df = pd.read_csv(os.path.join(RAW_DIR, "scalability_benchmark.csv"))
    agents = df["agent_count"]

    fig, axes = plt.subplots(2, 1, figsize=(7.6, 5.45), dpi=300, gridspec_kw={"height_ratios": [1.05, 1.0]})
    fig.patch.set_facecolor(CARD_HEX)

    for ax in axes:
        ax.set_facecolor("#101723")
        ax.tick_params(colors=TEXT_MAIN, labelsize=9.8)
        for sp in ("top", "right"):
            ax.spines[sp].set_visible(False)
        for sp in ("left", "bottom"):
            ax.spines[sp].set_color("#334155")
        ax.grid(axis="y", linestyle=":", alpha=0.28, color="#64748B")

    # Верхний: время кадра vs 60 FPS бюджет
    ax = axes[0]
    ax.plot(agents, df["avg_frame_ms"], marker="o", ms=7, lw=2.6, color=C_CYAN, label="Среднее время кадра (мс)")
    ax.plot(agents, df["p95_frame_ms"], marker="s", ms=6.5, lw=2.2, ls="--", color=C_TERRA, label="95-й перцентиль p95 (мс)")
    ax.fill_between(agents, 0, df["p95_frame_ms"], color=C_CYAN, alpha=0.10)
    ax.axhline(16.67, color=C_EMERALD, ls=":", lw=2.2, label="Бюджет 60 FPS (16.67 мс)")
    ax.text(26, 14.3, "Запас > 20× до лимита 60 FPS", color=C_EMERALD, fontsize=9.8, fontweight="bold", ha="center")
    ax.set_title("Время кадра Unity 6 при масштабировании числа NPC", color=TEXT_MAIN, fontsize=11.5, fontweight="bold", pad=8)
    ax.set_ylabel("Время кадра, мс", color=TEXT_MUTE, fontsize=10)
    ax.set_xticks(agents)
    ax.set_xticklabels([f"{a} NPC" for a in agents], fontweight="bold")
    ax.set_ylim(0, 18.8)
    leg = ax.legend(fontsize=8.8, loc="center right", facecolor="#151D2B", edgecolor="#334155")
    for t in leg.get_texts():
        t.set_color(TEXT_MAIN)

    # Нижний: CPU решателя расписания (мкс)
    ax = axes[1]
    x_pos = np.arange(len(agents))
    bars = ax.bar(x_pos, df["schedule_eval_us"], width=0.46, color=C_GOLD, edgecolor="#FEF08A", lw=1.0)
    ax.set_title("Затраты CPU на решатель расписания (1 тик на всех агентов)", color=TEXT_MAIN, fontsize=11.5, fontweight="bold", pad=8)
    ax.set_ylabel("Время, мкс", color=TEXT_MUTE, fontsize=10)
    ax.set_xticks(x_pos)
    ax.set_xticklabels([f"{a} агента" if a == 3 else f"{a} агентов" for a in agents], fontweight="bold")
    ax.set_ylim(0, 21.5)
    for b in bars:
        h = b.get_height()
        ax.text(b.get_x() + b.get_width() / 2, h + 0.65, f"{h:.1f} мкс", ha="center", va="bottom",
                fontsize=10.5, fontweight="bold", color="#FDE68A")

    out_png = os.path.join(MEDIA_DIR, "dark_scalability.png")
    plt.tight_layout(h_pad=1.8)
    plt.savefig(out_png, dpi=300, facecolor=CARD_HEX, bbox_inches="tight")
    plt.close()
    print(f"[Asset] {out_png}")


def make_code_card():
    """Рендерит идеально чёткое VS Code Dark+ окно с кодом ScheduleEntry.cs (JetBrains Mono)."""
    W, H = 1120, 560
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Скруглённая карточка окна редактора
    draw.rounded_rectangle((4, 4, W - 5, H - 5), radius=24, fill=(18, 24, 38, 255), outline=(45, 58, 84, 255), width=2)
    # Верхняя панель заголовка
    draw.rounded_rectangle((4, 4, W - 5, 62), radius=24, fill=(24, 32, 50, 255))
    draw.rectangle((4, 36, W - 5, 62), fill=(24, 32, 50, 255))
    draw.line((4, 62, W - 5, 62), fill=(45, 58, 84, 255), width=2)

    # 3 точки macOS/VS Code
    for idx, col in enumerate([(244, 63, 94), (242, 180, 65), (52, 211, 153)]):
        cx = 36 + idx * 28
        draw.ellipse((cx - 8, 25, cx + 8, 41), fill=col)

    font_mono = ImageFont.truetype("/usr/share/fonts/truetype/JetBrainsMono-Medium.ttf", 23) if os.path.exists("/usr/share/fonts/truetype/JetBrainsMono-Medium.ttf") else None
    if font_mono is None:
        # Ищем JetBrains Mono через fc-match
        jb_path = subprocess.check_output(["fc-match", "-f", "%{file}", "JetBrains Mono:style=Medium"], text=True).strip()
        jb_bold = subprocess.check_output(["fc-match", "-f", "%{file}", "JetBrains Mono:style=Bold"], text=True).strip()
        font_mono = ImageFont.truetype(jb_path, 23)
        font_tab = ImageFont.truetype(jb_bold, 20)
    else:
        font_tab = font_mono

    draw.text((135, 20), "ScheduleEntry.cs  ·  Pure C# Core (0 deps)", font=font_tab, fill=(203, 213, 225))

    # Токенизированные строки кода (подсветка синтаксиса Dark+)
    KW = (86, 156, 214)    # public, bool, float, if, return
    TY = (78, 201, 176)    # ScheduleEntry
    FN = (220, 220, 170)   # ContainsHour, Resolve
    NM = (181, 206, 168)   # 24f, 0f
    CM = (106, 153, 85)    # // comment
    TX = (226, 232, 240)   # variables / operators
    HL = (242, 180, 65)    # highlight key midnight formula

    lines = [
        [(CM, "// Проверка попадания часа с поддержкой переноса через 00:00")],
        [(KW, "public bool "), (FN, "ContainsHour"), (TX, "("), (KW, "float "), (TX, "hour)")],
        [(TX, "{")],
        [(KW, "    float "), (TX, "h = ((hour % "), (NM, "24f"), (TX, ") + "), (NM, "24f"), (TX, ") % "), (NM, "24f"), (TX, ";")],
        [(KW, "    if "), (TX, "(StartHour < EndHour)")],
        [(KW, "        return "), (TX, "h >= StartHour && h < EndHour;")],
        [],
        [(CM, "    // Переход через полночь (например, Сон 22:00 -> 06:00)")],
        [(KW, "    return "), (HL, "h >= StartHour || h < EndHour"), (TX, ";")],
        [(TX, "}")],
        [],
        [(CM, "// Разрешение конфликтов: при наложении побеждает max(Priority)")],
        [(TY, "DailyScheduleResolver"), (TX, "."), (FN, "Resolve"), (TX, "(entries, hour); "), (CM, "// O(K), ~0.33 мкс")],
    ]

    # Лёгкая полупрозрачная подсветка ключевой строки №9 (перенос через полночь)
    y0 = 84
    lh = 35
    hl_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hl_draw = ImageDraw.Draw(hl_layer)
    hl_draw.rectangle((14, y0 + 8 * lh - 3, W - 15, y0 + 9 * lh - 5), fill=(242, 180, 65, 34))
    hl_draw.rectangle((14, y0 + 8 * lh - 3, 21, y0 + 9 * lh - 5), fill=(242, 180, 65, 255))
    img = Image.alpha_composite(img, hl_layer)
    draw = ImageDraw.Draw(img)

    for i, tokens in enumerate(lines):
        y = y0 + i * lh
        # Номер строки
        draw.text((28, y), f"{i + 1:2d}", font=font_mono, fill=(71, 85, 105))
        x = 76
        for col, txt in tokens:
            draw.text((x, y), txt, font=font_mono, fill=col)
            bbox = draw.textbbox((x, y), txt, font=font_mono)
            x = bbox[2]

    path = os.path.join(MEDIA_DIR, "code_midnight_wrap.png")
    img.save(path, optimize=True)
    print(f"[Asset] {path}")


def make_qr(url: str, filename: str):
    """Чёткий контрастный QR-код на светлой скруглённой плитке для сканирования с экрана."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=12,
        border=2,
    )
    qr.add_data(url)
    qr.make(fit=True)
    qr_img = qr.make_image(fill_color="#0F172A", back_color="#F8FAFC").convert("RGBA")

    pad = 16
    W, H = qr_img.width + pad * 2, qr_img.height + pad * 2
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((0, 0, W - 1, H - 1), radius=24, fill=(248, 250, 252, 255))
    canvas.paste(qr_img, (pad, pad), qr_img)
    path = os.path.join(MEDIA_DIR, filename)
    canvas.save(path, optimize=True)
    print(f"[Asset] {path}")


def main():
    make_ambient_bg()
    make_hero_backdrop("scene_01_morning_overview.png", "bg_hero_title.png", left_dark=0.96, right_dark=0.14)
    make_hero_backdrop("scene_05_night_village.png", "bg_hero_closing.png", left_dark=0.93, right_dark=0.45)
    make_dark_fsm_graph()
    make_dark_village_map()
    make_dark_ab_chart()
    make_dark_gantt_chart()
    make_dark_scalability_chart()
    make_code_card()
    make_qr(GITHUB_URL, "qr_github.png")
    make_qr(VIDEO_URL, "qr_video.png")
    print("[Asset] All keynote dark-mode assets generated successfully!")


if __name__ == "__main__":
    main()
