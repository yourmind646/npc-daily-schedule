# Система игрового ИИ для управления распорядком дня NPC («Солнечный перекрёсток»)

> Курсовая работа по дисциплине «Игровой искусственный интеллект» (ВолгГТУ, ФЭВТ, кафедра САПРиПК).  
> **Тема (№ 9 по приказу / № 7 по таблице):** Разработка системы игрового искусственного интеллекта для управления распорядком дня неигрового персонажа  
> **Индустриальный кейс:** Дизайнер открытого мира — NPC стоят на месте 24/7  
> **Студент:** Евдокимов Дмитрий Денисович, группа ИВТ-465 · **Руководитель:** Колесников Никита Сергеевич

**Демо-видео (полные сутки + Baseline):** [Смотреть на Google Диске](https://drive.google.com/file/d/1vXuTw_xf8EBJ3gx_6SnNkm-41UhuXUP4/view?usp=sharing) · **Готовый Linux-билд:** [Release v1.0](https://github.com/yourmind646/npc-daily-schedule/releases/tag/v1.0)  
**Пояснительная записка:** `docs/report/` (ГОСТ `.docx` и `.pdf`) · **Презентация:** `docs/defense/` (`.pptx`) · **Unity:** `6000.6.10f1` (URP + AI Navigation 2.0)

![Утренний обзор деревни — лавка Бориса открыта](docs/img/scene_01_morning_overview.png)

## Что это

Система управления суточным распорядком неигровых персонажей в стилизованной 3D-деревне на Unity 6. Построена на связке **декларативного расписания (`ScriptableObject`) + конечного автомата (`StateMachine<NpcState>`) + `Unity NavMesh`**.

В демонстрационной сцене живут **3 разных NPC**, настроенных без единой строчки дополнительного кода (только разными `ScriptableObject`-ассетами):
- **Торговец Борис** (основной персонаж): спит дома ночью (`22:00–06:00`) → просыпается → открывает лавку (`06:45`, вывеска меняется на «ЛАВКА ОТКРЫТА») → торгует → идёт за товаром на рынок (`12:00–14:00`) → продолжает торговлю → закрывает лавку (`18:00`) → отдыхает в таверне (`19:00–21:30`) → возвращается домой.
- **Пекарь Анна:** рано открывает пекарню (`05:00`), ходит на рынок, отдыхает вечером у колодца и таверны.
- **Стражник Иван:** несёт ночной караул у южных ворот, отдыхает в башне на рассвете, патрулирует площадь и рынок днём.

В проекте также реализован интерактивный переключатель **ИИ-распорядок (Proposed) / Baseline 24/7 (Статичный)** для наглядного сравнения «до и после».

## Быстрый старт

### 1. Открытие и запуск в Unity 6 (`6000.6.10f1`)
1. Установите Git LFS (один раз): `git lfs install`.
2. Откройте папку `UnityProject/` в **Unity 6 (`6000.6.10f1`)**.
3. Откройте сцену `Assets/_Project/Scenes/VillageDemo.unity` и нажмите **Play**.
4. Управление в сцене:
   - **Панель слева вверху:** пауза, ускорение времени (`1×`, `15×`, `60×`, `120×`), быстрый переход к часам (`06:15`, `09:00`, `12:45`, `19:30`, `23:00`).
   - **Панель справа вверху:** переключение режима `Proposed / Baseline 24/7`, включение/выключение бейджей над головами NPC, пресеты камеры (`Обзор`, `Лавка`, `Рынок`, `Борис`).
   - **Камера:** `WASD` / стрелки — панорамирование, `ПКМ` — вращение, колёсико мыши — зум.

### 2. Пересборка 3D-моделей (Blender 5.3) и сцены
```bash
# Генерация всех 17 стилизованных FBX-моделей в UnityProject/Assets/_Project/Models/
flatpak run org.blender.Blender --background --python blender/generate_village_assets.py
```
В редакторе Unity доступно меню `GameAI → Rebuild Village Scene` и `GameAI → Validate Scene Only`.

### 3. Запуск тестов (Unity Test Framework / NUnit)
- **EditMode-тесты (13 тестов ядра FSM, расписания и часов):** `Window → General → Test Runner → EditMode → Run All`.
- **PlayMode-эксперименты (3-суточное сравнение Proposed vs Baseline + масштабируемость 3..50 NPC):** `Test Runner → PlayMode → Run All` (выгружает CSV в `results/raw/`).

### 4. Воспроизведение графиков и диаграмм (Python)
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install numpy pandas matplotlib seaborn python-docx python-pptx pillow
python scripts/analysis/generate_diagrams.py   # схемы -> docs/img/
python scripts/analysis/analyze_results.py     # графики -> results/figures/
```

## Структура репозитория

```text
UnityProject/          Unity 6 проект (URP, AI Navigation 2.0, Input System)
  Assets/_Project/     Весь код, 3D-модели, материалы, префабы, сцена и тесты
    Data/              ScriptableObject-расписания, NavMesh, PostProcess профиль
    Fonts/             Шрифты с полной поддержкой кириллицы (Liberation Sans)
    Materials/         Палитра URP-материалов (VillagePalette)
    Models/            17 FBX-моделей, созданных в Blender 5.3
    Prefabs/           Префабы 3 NPC (MerchantBoris, BakerAnna, GuardIvan)
    Scenes/            VillageDemo.unity
    Scripts/           AI/, World/, Telemetry/, UI/, Camera/, Editor/
    Tests/             EditMode/ (13 тестов) и PlayMode/ (2 эксперимента)
blender/               Скрипт процедурной генерации 3D-ассетов (Blender 5.3)
docs/
  adr/                 Архитектурные решения (ADR-0001..0003)
  defense/             Презентация к защите (.pptx)
  img/                 Скриншоты сцены и инженерные диаграммы (300 DPI)
  report/              Разделы записки (00–05) + готовые ГОСТ .docx и .pdf
  architecture.md      Архитектура и Mermaid-диаграммы
results/
  raw/                 CSV-логи переходов, сводки и тесты из Unity
  figures/             Графики экспериментов (300 DPI)
scripts/
  analysis/            Python-скрипты анализа, диаграмм, сборки ГОСТ .docx и .pptx
  setup_github.sh      Создание вех и меток GitHub
```

## Этапы работы

Работа выполнена по 6 этапам жизненного цикла проекта (см. `docs/report/`, `docs/adr/`, `results/`, `docs/defense/`).
