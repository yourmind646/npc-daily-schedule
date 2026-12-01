#!/usr/bin/env python3
"""
Обработка сырых CSV-логов из Unity (results/raw/) и генерация графиков высокого
разрешения (300 DPI) в results/figures/ для раздела 4 пояснительной записки и презентации:
  1) fig_ab_comparison.png      — Сравнение Baseline 24/7 vs Предложенное решение (действия и дистанция/день)
  2) fig_daily_gantt.png        — Суточная диаграмма Ганта реальных состояний 3 NPC по логу Unity
  3) fig_scalability.png        — Масштабируемость производительности (3..50 NavMesh-агентов: FPS и время кадра)
  4) fig_frame_stability.png    — Стабильность FPS и задержка прибытия агентов за 3 игровых дня
"""

import json
import os
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(SCRIPT_DIR, "..", ".."))
RAW_DIR = os.path.join(REPO_ROOT, "results", "raw")
FIG_DIR = os.path.join(REPO_ROOT, "results", "figures")
os.makedirs(FIG_DIR, exist_ok=True)

plt.rcParams["font.family"] = "DejaVu Sans"
plt.rcParams["axes.unicode_minus"] = False

STATE_COLORS = {
    "Sleeping":         "#7C93C4",
    "WakingUp":         "#F2C97D",
    "Traveling":        "#68A8D8",
    "OpeningShop":      "#8FD175",
    "WorkingAtShop":    "#4E9F57",
    "ShoppingAtMarket": "#F2B84B",
    "BakingBread":      "#E89B48",
    "Patrolling":       "#3B6E8C",
    "ClosingShop":      "#D98659",
    "RestingAtTavern":  "#D46A6A",
    "ReturningHome":    "#9E8DC9",
    "IdleStatic":       "#9AA5B1",
}

STATE_RU = {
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
    "IdleStatic":       "Стоит 24/7",
}


def plot_ab_comparison(df_ab: pd.DataFrame):
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 4.6), dpi=300)

    prop = df_ab[df_ab["mode"] == "proposed"].sort_values("npc_id")
    base = df_ab[df_ab["mode"] == "baseline"].sort_values("npc_id")
    names = prop["npc_name"].tolist()
    x = np.arange(len(names))
    w = 0.34

    # Левый график: действий в день
    ax = axes[0]
    b1 = ax.bar(x - w / 2, base["actions_per_day"], w, label="Baseline (статичный 24/7)", color="#94A3B8", edgecolor="#475569")
    b2 = ax.bar(x + w / 2, prop["actions_per_day"], w, label="Предложенная система (ИИ)", color="#C85A3A", edgecolor="#7C2D12")
    ax.set_title("Число осмысленных действий в игровые сутки", fontsize=10.5, fontweight="bold")
    ax.set_ylabel("Действий / день")
    ax.set_xticks(x)
    ax.set_xticklabels(names, fontsize=9)
    ax.set_ylim(0, max(prop["actions_per_day"].max() * 1.28, 10))
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    ax.legend(fontsize=8.5, loc="upper right")
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 0.25, f"{h:.1f}", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    # Правый график: пройденная дистанция по NavMesh за сутки (м)
    ax = axes[1]
    b1 = ax.bar(x - w / 2, base["distance_per_day_m"], w, label="Baseline (статичный 24/7)", color="#94A3B8", edgecolor="#475569")
    b2 = ax.bar(x + w / 2, prop["distance_per_day_m"], w, label="Предложенная система (ИИ)", color="#3B6E8C", edgecolor="#1E3A5F")
    ax.set_title("Средняя пройденная дистанция по NavMesh в сутки", fontsize=10.5, fontweight="bold")
    ax.set_ylabel("Дистанция, м / день")
    ax.set_xticks(x)
    ax.set_xticklabels(names, fontsize=9)
    ax.set_ylim(0, max(prop["distance_per_day_m"].max() * 1.25, 100))
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    ax.legend(fontsize=8.5, loc="upper right")
    for bar in list(b1) + list(b2):
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 2.0, f"{h:.1f} м", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    plt.suptitle("Сравнение Baseline и предложенной системы ИИ (усреднение за 3 игровых дня, seed=42)",
                 fontsize=11.5, fontweight="bold", y=1.02)
    plt.tight_layout()
    out = os.path.join(FIG_DIR, "fig_ab_comparison.png")
    plt.savefig(out, dpi=300, bbox_inches="tight")
    plt.close()
    print(f"[Chart] Saved {out}")


def plot_daily_gantt(df_tr: pd.DataFrame):
    # Берём второй полный день симуляции (day == 2), чтобы видеть чистый установившийся 24-часовой цикл
    target_day = 2 if (df_tr["day"] == 2).any() else int(df_tr["day"].min())
    day_df = df_tr[(df_tr["day"] == target_day) & (df_tr["mode"] == "proposed")].copy()
    if day_df.empty:
        day_df = df_tr[df_tr["mode"] == "proposed"].copy()

    order = ["merchant_boris", "baker_anna", "guard_ivan"]
    labels = {
        "merchant_boris": "Торговец Борис",
        "baker_anna": "Пекарь Анна",
        "guard_ivan": "Стражник Иван",
    }

    fig, ax = plt.subplots(figsize=(11.2, 4.4), dpi=300)
    used_states = set()

    for row_idx, npc_id in enumerate(order):
        sub = day_df[day_df["npc_id"] == npc_id].sort_values("game_hour")
        y = len(order) - 1 - row_idx

        # Строим сегменты от каждого перехода до следующего
        prev_h = 0.0
        prev_st = "Sleeping" if npc_id != "guard_ivan" else "Patrolling"
        if not sub.empty:
            prev_st = sub.iloc[0]["from_state"]

        for _, r in sub.iterrows():
            h = float(r["game_hour"])
            if h > prev_h:
                col = STATE_COLORS.get(prev_st, "#999999")
                ax.barh(y, h - prev_h, left=prev_h, height=0.55, color=col, edgecolor="#1F2937", linewidth=0.7)
                used_states.add(prev_st)
            prev_h = h
            prev_st = r["to_state"]

        if prev_h < 24.0:
            col = STATE_COLORS.get(prev_st, "#999999")
            ax.barh(y, 24.0 - prev_h, left=prev_h, height=0.55, color=col, edgecolor="#1F2937", linewidth=0.7)
            used_states.add(prev_st)

    ax.set_yticks(range(len(order)))
    ax.set_yticklabels([labels[k] for k in reversed(order)], fontsize=10, fontweight="bold")
    ax.set_xlim(0, 24)
    ax.set_xticks(range(0, 25, 2))
    ax.set_xticklabels([f"{h:02d}:00" for h in range(0, 25, 2)], fontsize=8.5)
    ax.set_xlabel("Игровое время суток (часы)", fontsize=9.5)
    ax.set_title(f"Фактический суточный цикл состояний FSM трёх NPC (день {target_day}, лог Unity PlayMode)",
                 fontsize=11, fontweight="bold", pad=10)
    ax.grid(axis="x", linestyle=":", alpha=0.5)

    handles = [
        mpatches.Patch(facecolor=STATE_COLORS[s], edgecolor="#1F2937", label=STATE_RU.get(s, s))
        for s in STATE_COLORS if s in used_states
    ]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, -0.18), ncol=4, fontsize=8.3, frameon=True)

    plt.tight_layout()
    out = os.path.join(FIG_DIR, "fig_daily_gantt.png")
    plt.savefig(out, dpi=300, bbox_inches="tight")
    plt.close()
    print(f"[Chart] Saved {out}")


def plot_scalability(df_sc: pd.DataFrame):
    fig, axes = plt.subplots(1, 2, figsize=(11.0, 4.4), dpi=300)

    agents = df_sc["agent_count"]

    ax = axes[0]
    ax.plot(agents, df_sc["avg_frame_ms"], marker="o", lw=2.2, color="#2B6CB0", label="Среднее время кадра (мс)")
    ax.plot(agents, df_sc["p95_frame_ms"], marker="s", lw=2.0, ls="--", color="#C85A3A", label="95-й перцентиль p95 (мс)")
    ax.axhline(16.67, color="#16A34A", ls=":", lw=1.6, label="Бюджет 60 FPS (16.67 мс)")
    ax.set_title("Время кадра Unity при масштабировании числа NPC", fontsize=10.2, fontweight="bold")
    ax.set_xlabel("Количество активных NavMesh-агентов, шт.")
    ax.set_ylabel("Время кадра, мс")
    ax.set_xticks(agents)
    ax.grid(True, linestyle=":", alpha=0.5)
    ax.legend(fontsize=8.3)

    ax = axes[1]
    bars = ax.bar([str(int(n)) for n in agents], df_sc["schedule_eval_us"], color="#D99B2B", edgecolor="#78350F", width=0.52)
    ax.set_title("Затраты CPU на решатель расписания (1 тик на всех NPC)", fontsize=10.2, fontweight="bold")
    ax.set_xlabel("Количество активных агентов, шт.")
    ax.set_ylabel("Время расчёта, мкс (микросекунды)")
    ax.set_ylim(0, df_sc["schedule_eval_us"].max() * 1.20)
    ax.grid(axis="y", linestyle=":", alpha=0.5)
    for b in bars:
        h = b.get_height()
        ax.text(b.get_x() + b.get_width() / 2, h + max(df_sc["schedule_eval_us"]) * 0.03,
                f"{h:.1f} мкс", ha="center", va="bottom", fontsize=8.5, fontweight="bold")

    plt.suptitle("Исследование масштабируемости системы ИИ (Unity 6000.6.10f1, AMD Ryzen 7 7730U)",
                 fontsize=11.2, fontweight="bold", y=1.02)
    plt.tight_layout()
    out = os.path.join(FIG_DIR, "fig_scalability.png")
    plt.savefig(out, dpi=300, bbox_inches="tight")
    plt.close()
    print(f"[Chart] Saved {out}")


def main():
    ab_path = os.path.join(RAW_DIR, "ab_comparison_summary.csv")
    tr_path = os.path.join(RAW_DIR, "proposed_3days_transitions.csv")
    sc_path = os.path.join(RAW_DIR, "scalability_benchmark.csv")

    df_ab = pd.read_csv(ab_path)
    df_tr = pd.read_csv(tr_path)
    df_sc = pd.read_csv(sc_path)

    plot_ab_comparison(df_ab)
    plot_daily_gantt(df_tr)
    plot_scalability(df_sc)

    # Сводный JSON с ключевыми метриками для воспроизводимой подстановки в отчёт
    prop = df_ab[df_ab["mode"] == "proposed"]
    base = df_ab[df_ab["mode"] == "baseline"]
    boris = prop[prop["npc_id"] == "merchant_boris"].iloc[0]

    summary = {
        "seed": 42,
        "days_simulated": 3,
        "proposed_total_transitions_logged": int(len(df_tr)),
        "boris_actions_per_day": float(boris["actions_per_day"]),
        "boris_distance_per_day_m": float(boris["distance_per_day_m"]),
        "boris_fsm_transitions_3days": int(boris["fsm_transitions"]),
        "proposed_mean_actions_per_day": float(prop["actions_per_day"].mean()),
        "baseline_mean_actions_per_day": float(base["actions_per_day"].mean()),
        "proposed_mean_distance_per_day_m": float(prop["distance_per_day_m"].mean()),
        "nav_path_success_rate": float(prop["path_success_rate"].mean()),
        "scalability_3_agents_ms": float(df_sc[df_sc["agent_count"] == 3]["avg_frame_ms"].iloc[0]),
        "scalability_50_agents_ms": float(df_sc[df_sc["agent_count"] == 50]["avg_frame_ms"].iloc[0]),
        "scalability_50_agents_fps": float(df_sc[df_sc["agent_count"] == 50]["avg_fps"].iloc[0]),
        "scalability_50_eval_us": float(df_sc[df_sc["agent_count"] == 50]["schedule_eval_us"].iloc[0]),
    }
    summary_path = os.path.join(REPO_ROOT, "results", "summary_metrics.json")
    with open(summary_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(f"[Summary] Written {summary_path}")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
