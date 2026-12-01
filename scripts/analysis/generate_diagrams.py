#!/usr/bin/env python3
"""
Генерация 4 инженерных схем и диаграмм высокого разрешения (300 DPI)
для пояснительной записки, презентации и README:
  1) fig1_architecture.png        — Компонентная архитектура системы
  2) fig2_fsm_graph.png           — Граф состояний конечного автомата (FSM) Торговца Бориса
  3) fig3_village_map.png         — План деревни «Солнечный перекрёсток» и маршруты NavMesh
  4) fig4_sequence_transition.png — Диаграмма последовательности смены суточного слота (12:00)
"""

import os
import subprocess
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
OUT_DIR = os.path.join(REPO_ROOT, "docs", "img")
os.makedirs(OUT_DIR, exist_ok=True)

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.unicode_minus"] = False


def render_dot(dot_code: str, out_base: str):
    dot_path = out_base + ".dot"
    png_path = out_base + ".png"
    svg_path = out_base + ".svg"
    with open(dot_path, "w", encoding="utf-8") as f:
        f.write(dot_code)
    subprocess.run(["dot", "-Tpng", "-Gdpi=300", dot_path, "-o", png_path], check=True)
    subprocess.run(["dot", "-Tsvg", dot_path, "-o", svg_path], check=True)
    os.remove(dot_path)
    print(f"[Diagram] Rendered {png_path}")


def build_fig1_architecture():
    dot = r"""
digraph Arch {
    graph [rankdir=LR, bgcolor="white", pad="0.25", nodesep="0.45", ranksep="0.65", fontname="Liberation Sans"];
    node  [shape=box, style="rounded,filled", fontname="Liberation Sans", fontsize=11, margin="0.16,0.10", penwidth=1.4];
    edge  [fontname="Liberation Sans", fontsize=9.5, color="#4A5568", penwidth=1.3, arrowsize=0.8];

    subgraph cluster_data {
        label="Данные дизайнера (Unity Inspector)";
        style="rounded,dashed"; color="#B8860B"; fontcolor="#7C5800"; fontsize=11;
        ScheduleAsset [label="DailyScheduleAsset\n(ScriptableObject)\nслоты 0..24 ч, приоритеты", fillcolor="#FFF7E0", color="#C98A2B"];
        LocReg        [label="LocationRegistry\n12 точек LocationPoint\n(дом, лавка, рынок, таверна)", fillcolor="#FFF7E0", color="#C98A2B"];
    }

    subgraph cluster_core {
        label="Чистое ядро ИИ (без UnityEngine — EditMode тесты)";
        style="rounded,filled"; fillcolor="#EEF5FC"; color="#3B6E8C"; fontcolor="#1F455E"; fontsize=11;
        ClockModel [label="ClockModel\nсуточные часы 0..24 ч\nдни, пауза, масштаб", fillcolor="#FFFFFF", color="#3B6E8C"];
        Resolver   [label="DailyScheduleResolver\nвыбор активного слота\nучёт перехода через 00:00", fillcolor="#FFFFFF", color="#3B6E8C"];
        FSM        [label="StateMachine<NpcState>\nпереходы, счётчики,\nсобытие OnTransitionDetailed", fillcolor="#FFFFFF", color="#3B6E8C"];
    }

    subgraph cluster_runtime {
        label="Слой исполнения Unity 6 (URP + AI Navigation 2.0)";
        style="rounded,filled"; fillcolor="#F2F8F1"; color="#4A7C44"; fontcolor="#2B4E27"; fontsize=11;
        Agent    [label="NpcScheduleAgent\n(MonoBehaviour)\nрежимы Proposed / Baseline", fillcolor="#FFFFFF", color="#4A7C44", penwidth=2.0];
        NavMesh  [label="NavMeshAgent +\nNavMeshSurface\nпоиск пути и обход", fillcolor="#FFFFFF", color="#4A7C44"];
        Animator [label="NpcProceduralAnimator\nходьба, работа, отдых\n(Blender-суставы)", fillcolor="#FFFFFF", color="#4A7C44"];
        Lighting [label="DayNightLighting\nсолнце, фонари, окна,\nвывеска лавки, дым", fillcolor="#FFFFFF", color="#4A7C44"];
    }

    subgraph cluster_obs {
        label="Наблюдаемость и аналитика";
        style="rounded,dashed"; color="#7B5E8B"; fontcolor="#543864"; fontsize=11;
        UI  [label="VillageHudController +\nNpcWorldBadge\nшкала суток, статусы", fillcolor="#F9F2FC", color="#7B5E8B"];
        Tel [label="SimulationTelemetry\nCSV-экспорт переходов\nи FPS -> results/raw/", fillcolor="#F9F2FC", color="#7B5E8B"];
    }

    ClockModel -> Agent [label="CurrentHour"];
    ClockModel -> Lighting [label="час суток"];
    ScheduleAsset -> Resolver [label="Entries"];
    Resolver -> Agent [label="ScheduleEntry"];
    LocReg -> Agent [label="координаты"];
    Agent -> FSM [label="TrySetState()"];
    Agent -> NavMesh [label="SetDestination()"];
    NavMesh -> Agent [label="прибытие"];
    FSM -> Animator [label="CurrentState"];
    FSM -> Lighting [label="лавка открыта/дом"];
    FSM -> UI [label="состояние + бейдж"];
    FSM -> Tel [label="лог перехода"];
}
"""
    render_dot(dot, os.path.join(OUT_DIR, "fig1_architecture"))


def build_fig2_fsm_graph():
    dot = r"""
digraph FSM {
    graph [rankdir=TB, bgcolor="white", pad="0.25", nodesep="0.42", ranksep="0.55", fontname="Liberation Sans"];
    node  [shape=box, style="rounded,filled", fontname="Liberation Sans", fontsize=10.5, margin="0.16,0.09", penwidth=1.5];
    edge  [fontname="Liberation Sans", fontsize=9, color="#374151", penwidth=1.25, arrowsize=0.8];

    Start [shape=circle, label="", width=0.26, fixedsize=true, fillcolor="#1F2937", color="#1F2937"];

    Sleeping      [label="Sleeping\n(Спит дома)\n22:00–06:00 · MerchantHouse", fillcolor="#DCE6F7", color="#4B6CA8"];
    WakingUp      [label="WakingUp\n(Просыпается)\n06:00–06:45 · MerchantHouse", fillcolor="#FFF3D6", color="#C98A2B"];
    TravOpen      [label="Traveling\n(В пути по NavMesh)\nк MerchantShop", fillcolor="#E0F2FE", color="#2B7BB9"];
    OpeningShop   [label="OpeningShop\n(Открывает лавку)\n06:45–08:00 · вывеска ОТКРЫТА", fillcolor="#E3F7DF", color="#3F8E47"];
    WorkingShop   [label="WorkingAtShop\n(Торгует в лавке)\n08:00–12:00 и 14:00–18:00", fillcolor="#C9F0C4", color="#2F7A38", penwidth=2.0];
    TravMarket    [label="Traveling\n(В пути по NavMesh)\nк MarketFruits", fillcolor="#E0F2FE", color="#2B7BB9"];
    Market        [label="ShoppingAtMarket\n(Закупка на рынке)\n12:00–14:00 · лавка ЗАКРЫТА", fillcolor="#FEF3C7", color="#B7791F"];
    ClosingShop   [label="ClosingShop\n(Закрывает лавку)\n18:00–19:00 · фонари ВКЛ", fillcolor="#FDE8D8", color="#C85A3A"];
    TravTavern    [label="Traveling\n(В пути по NavMesh)\nк TavernPorch", fillcolor="#E0F2FE", color="#2B7BB9"];
    Tavern        [label="RestingAtTavern\n(Вечер в таверне)\n19:00–21:30 · TavernPorch", fillcolor="#FBE2E2", color="#B84A4A"];
    ReturnHome    [label="ReturningHome\n(Возврат домой)\n21:30 · NavMesh -> Дом", fillcolor="#EDE5F7", color="#6B4C9A"];

    Start -> Sleeping [label=" старт 00:00"];
    Sleeping -> WakingUp [label=" 06:00"];
    WakingUp -> TravOpen [label=" 06:45 смена слота"];
    TravOpen -> OpeningShop [label=" arrival <= 0.75 м"];
    OpeningShop -> WorkingShop [label=" 08:00"];
    WorkingShop -> TravMarket [label=" 12:00 (приоритет 3)"];
    TravMarket -> Market [label=" arrival <= 0.75 м"];
    Market -> TravOpen [label=" 14:00 возврат в лавку", style=dashed, color="#2B7BB9"];
    TravOpen -> WorkingShop [label=" 14:00+ arrival", style=dashed, color="#2B7BB9"];
    WorkingShop -> ClosingShop [label=" 18:00"];
    ClosingShop -> TravTavern [label=" 19:00"];
    TravTavern -> Tavern [label=" arrival <= 0.75 м"];
    Tavern -> ReturnHome [label=" 21:30"];
    ReturnHome -> Sleeping [label=" arrival <= 0.75 м"];
}
"""
    render_dot(dot, os.path.join(OUT_DIR, "fig2_fsm_graph"))


def build_fig3_village_map():
    fig, ax = plt.subplots(figsize=(10.5, 7.6), dpi=300)
    ax.set_facecolor("#DCEBD7")
    ax.set_xlim(-25, 22)
    ax.set_ylim(-23, 18)
    ax.set_aspect("equal")

    # Мощёные площади и дороги (точные координаты из VillageSceneBuilder.cs!)
    roads = [
        (-8.5, -8.5, 17.0, 13.0),     # CentralPlaza
        (-10.6, -3.75, 4.2, 12.5),    # RoadToShop
        (-20.25, -3.9, 11.5, 3.8),    # RoadToHouse
        (-0.5, 2.75, 4.0, 9.5),       # RoadToBakery
        (8.25, -3.25, 4.5, 11.5),     # RoadToTavern
        (-2.4, -18.5, 4.8, 12.0),     # RoadToGate
        (-10.75, 4.4, 23.5, 3.6),     # NorthAlley
    ]
    for rx, ry, rw, rh in roads:
        ax.add_patch(patches.Rectangle((rx, ry), rw, rh, facecolor="#DDD3C2", edgecolor="#B8AA96", lw=1.0, zorder=1))

    # Здания (точные позиции!)
    buildings = [
        (-18.5, -1.8, 5.8, 5.2, "#7C4D34", "Дом торговца\nБориса"),
        (-9.5,  10.2, 5.8, 4.4, "#B84E35", "Лавка\nБориса"),
        ( 1.5,  12.2, 5.4, 4.2, "#C98A2B", "Пекарня\nАнны"),
        (13.2,   9.8, 8.2, 5.4, "#3B6480", "Таверна\n«Золотая кружка»"),
        (-12.5, -12.5, 5.2, 3.8, "#4A6D8C", "Сторожевая\nбашня"),
        (-4.2,  -4.6, 4.2, 1.8, "#C85A3A", "Прилавок\n(фрукты)"),
        ( 4.2,  -4.6, 4.2, 1.8, "#3B6E8C", "Прилавок\n(посуда)"),
        ( 0.0,   1.2, 3.4, 2.2, "#5A90A4", "Колодец"),
        ( 0.0, -18.5, 6.8, 1.8, "#7A746C", "Южные ворота"),
    ]
    for cx, cy, w, h, col, lbl in buildings:
        ax.add_patch(FancyBboxPatch(
            (cx - w / 2, cy - h / 2), w, h,
            boxstyle="round,pad=0.22", facecolor=col, edgecolor="#2D231B", lw=1.4, alpha=0.93, zorder=3
        ))
        ax.text(cx, cy, lbl, ha="center", va="center", color="white", fontsize=7.6, fontweight="bold", zorder=4)

    # Маршрут Торговца Бориса (красно-терракотовый, сплошной со стрелками)
    boris_pts = [(-14.6, -2.5), (-8.5, 6.2), (-4.0, -6.2), (-8.5, 6.2), (11.6, 6.1), (-14.6, -2.5)]
    for i in range(len(boris_pts) - 1):
        p1, p2 = boris_pts[i], boris_pts[i + 1]
        rad = 0.14 if i in (1, 2) else 0.08
        arr = FancyArrowPatch(
            p1, p2, connectionstyle=f"arc3,rad={rad}",
            color="#C83E2B", lw=2.2, arrowstyle="-|>", mutation_scale=14, zorder=5
        )
        ax.add_patch(arr)

    # Маршрут Пекаря Анны (золотисто-оранжевый пунктир)
    anna_pts = [(4.6, 9.5), (1.2, 8.6), (4.0, -6.2), (2.4, 0.6), (9.2, 4.0), (4.6, 9.5)]
    for i in range(len(anna_pts) - 1):
        p1, p2 = anna_pts[i], anna_pts[i + 1]
        arr = FancyArrowPatch(
            p1, p2, connectionstyle="arc3,rad=-0.12",
            color="#D97706", lw=1.8, linestyle="--", arrowstyle="-|>", mutation_scale=12, zorder=5
        )
        ax.add_patch(arr)

    # Маршрут Стражника Ивана (синий штрих-пунктир)
    ivan_pts = [(-10.2, -10.5), (2.4, 0.6), (0.0, -4.2), (0.0, -15.5), (6.8, 5.6), (-10.2, -10.5)]
    for i in range(len(ivan_pts) - 1):
        p1, p2 = ivan_pts[i], ivan_pts[i + 1]
        arr = FancyArrowPatch(
            p1, p2, connectionstyle="arc3,rad=0.10",
            color="#1D4ED8", lw=1.7, linestyle="-.", arrowstyle="-|>", mutation_scale=12, zorder=5
        )
        ax.add_patch(arr)

    # Точки LocationPoint
    loc_dots = [
        (-14.6, -2.5, "1"), (-8.5, 6.2, "2"), (-4.0, -6.2, "3"),
        (11.6, 6.1, "4"), (1.2, 8.6, "5"), (4.0, -6.2, "6"),
        (2.4, 0.6, "7"), (0.0, -15.5, "8"), (-10.2, -10.5, "9"),
        (6.8, 5.6, "10"),
    ]
    for lx, ly, num in loc_dots:
        ax.scatter(lx, ly, s=110, facecolor="#FFFBEB", edgecolor="#1F2937", lw=1.4, zorder=6)
        ax.text(lx, ly, num, ha="center", va="center", fontsize=7.5, fontweight="bold", color="#1F2937", zorder=7)

    # Легенда
    from matplotlib.lines import Line2D
    legend_items = [
        Line2D([0], [0], color="#C83E2B", lw=2.3, label="Торговец Борис (Дом → Лавка → Рынок → Лавка → Таверна → Дом)"),
        Line2D([0], [0], color="#D97706", lw=1.8, ls="--", label="Пекарь Анна (Дом → Пекарня → Рынок → Колодец → Таверна)"),
        Line2D([0], [0], color="#1D4ED8", lw=1.7, ls="-.", label="Стражник Иван (Башня → Площадь → Рынок → Ворота → Таверна)"),
        patches.Patch(facecolor="#DDD3C2", edgecolor="#B8AA96", label="Мощёная зона навигации (NavMeshSurface)"),
    ]
    ax.legend(handles=legend_items, loc="lower center", bbox_to_anchor=(0.5, -0.17), ncol=2, frameon=True, fontsize=8.5)
    ax.set_title("План сцены деревни «Солнечный перекрёсток» и суточные маршруты NavMesh", fontsize=12, fontweight="bold", pad=12)
    ax.set_xlabel("Координата X, м", fontsize=9.5)
    ax.set_ylabel("Координата Z, м", fontsize=9.5)
    ax.grid(True, linestyle=":", alpha=0.35, color="#4A5568")

    out_png = os.path.join(OUT_DIR, "fig3_village_map.png")
    plt.tight_layout()
    plt.savefig(out_png, dpi=300, bbox_inches="tight")
    plt.close()
    print(f"[Diagram] Rendered {out_png}")


def build_fig4_sequence():
    fig, ax = plt.subplots(figsize=(11.5, 6.4), dpi=300)
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 10)
    ax.axis("off")

    actors = [
        (1.0, "GameClock"),
        (3.0, "NpcSchedule\nAgent"),
        (5.0, "DailySchedule\nResolver"),
        (7.0, "StateMachine\n<NpcState>"),
        (9.0, "NavMeshAgent\n+ Registry"),
        (11.0, "Lighting &\nTelemetry"),
    ]

    for x, name in actors:
        ax.add_patch(FancyBboxPatch((x - 0.85, 8.85), 1.7, 0.85, boxstyle="round,pad=0.08",
                                    facecolor="#EEF5FC", edgecolor="#2B5B84", lw=1.4))
        ax.text(x, 9.27, name, ha="center", va="center", fontsize=8.8, fontweight="bold", color="#1A365D")
        ax.plot([x, x], [0.5, 8.85], linestyle="--", color="#94A3B8", lw=1.1, zorder=1)

    steps = [
        (8.1, 1.0, 3.0, "1. Update(): CurrentHour = 12.00", "#1E40AF", False),
        (7.3, 3.0, 5.0, "2. Resolve(Entries, 12.00)", "#1E40AF", False),
        (6.5, 5.0, 3.0, "3. ScheduleEntry('market_trip', MarketFruits)", "#047857", True),
        (5.7, 3.0, 9.0, "4. TryGetLocation('MarketFruits') -> pos", "#1E40AF", False),
        (4.9, 3.0, 7.0, "5. TrySetState(Traveling, 'move_to:MarketFruits')", "#B45309", False),
        (4.1, 7.0, 11.0, "6. SetShopOpen(false) + запись в CSV", "#7C3AED", False),
        (3.3, 3.0, 9.0, "7. SetDestination(pos) -> движение по NavMesh", "#1E40AF", False),
        (2.5, 9.0, 3.0, "8. remainingDistance <= 0.75 м (прибытие)", "#047857", True),
        (1.7, 3.0, 7.0, "9. TrySetState(ShoppingAtMarket, 'arrive')", "#B45309", False),
        (0.95, 7.0, 11.0, "10. Обновление бейджа, HUD и метрик", "#7C3AED", False),
    ]

    for y, x1, x2, label, col, dashed in steps:
        ls = "--" if dashed else "-"
        ax.annotate("", xy=(x2, y), xytext=(x1, y),
                    arrowprops=dict(arrowstyle="-|>", color=col, lw=1.6, ls=ls, shrinkA=4, shrinkB=4))
        mx = (x1 + x2) / 2.0
        ax.text(mx, y + 0.16, label, ha="center", va="bottom", fontsize=8.4, color="#111827",
                bbox=dict(boxstyle="round,pad=0.14", facecolor="white", edgecolor="none", alpha=0.9))

    ax.set_title("Диаграмма последовательности: смена события расписания в 12:00 (Лавка → Рынок)",
                 fontsize=11.5, fontweight="bold", pad=6)
    out_png = os.path.join(OUT_DIR, "fig4_sequence_transition.png")
    plt.tight_layout()
    plt.savefig(out_png, dpi=300, bbox_inches="tight")
    plt.close()
    print(f"[Diagram] Rendered {out_png}")


if __name__ == "__main__":
    build_fig1_architecture()
    build_fig2_fsm_graph()
    build_fig3_village_map()
    build_fig4_sequence()
    print("[Diagram] All 4 diagrams generated!")
