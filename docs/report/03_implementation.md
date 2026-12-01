# Раздел 3. Реализация

## 3.1. Ключевые модули и организация проекта

Весь исходный код и ассеты проекта размещены внутри `UnityProject/Assets/_Project/` согласно требованиям шаблона курса `gameai-template-unity`:
- `Scripts/AI/` — `StateMachine.cs`, `NpcState.cs`, `ScheduleEntry.cs`, `DailyScheduleResolver.cs`, `DailyScheduleAsset.cs`, `NpcScheduleAgent.cs`, `NpcProceduralAnimator.cs`.
- `Scripts/World/` — `VillagePalette.cs`, `GameClock.cs`, `LocationPoint.cs`, `LocationRegistry.cs`, `DayNightLighting.cs`.
- `Scripts/Telemetry/` — `SimulationTelemetry.cs`.
- `Scripts/UI/` и `Scripts/Camera/` — `NpcWorldBadge.cs`, `VillageHudController.cs`, `VillageCameraController.cs`.
- `Scripts/Editor/` — `VillageSceneBuilder.cs` (детерминированный сборщик сцены, материалов и NavMesh) и `VillageVerifierAndExporter.cs` (автоматическая проверка NavMesh и снятие скриншотов).
- `Models/` — 17 стилизованных FBX-моделей (5 зданий, 2 рыночных прилавка, колодец, ворота, фонарь, 2 вида деревьев, пропсы и 3 персонажа с иерархией конечностей), сгенерированных скриптом `blender/generate_village_assets.py`.
- `Data/` — три ассета `DailyScheduleAsset` (`Schedule_MerchantBoris`, `Schedule_BakerAnna`, `Schedule_GuardIvan`), запечённый `VillageNavMesh.asset` и профиль постобработки `VillagePostProcess.asset`.
- `Tests/EditMode/` и `Tests/PlayMode/` — 13 модульных и 2 интеграционных экспериментальных теста на базе Unity Test Framework (NUnit).

## 3.2. Существенные фрагменты кода

### Обработка временных интервалов с переносом через полночь (`ScheduleEntry.cs`)

```csharp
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
```

### Приоритетный выбор текущего слота расписания (`DailyScheduleResolver.cs`)

```csharp
public static ScheduleEntry Resolve(IReadOnlyList<ScheduleEntry> entries, float currentHour)
{
    if (entries == null || entries.Count == 0) return null;

    ScheduleEntry best = null;
    for (int i = 0; i < entries.Count; i++)
    {
        var entry = entries[i];
        if (entry == null || !entry.ContainsHour(currentHour)) continue;
        if (best == null || entry.Priority > best.Priority)
            best = entry;
    }
    return best;
}
```

### Оркестрация перехода и движения по NavMesh (`NpcScheduleAgent.cs`)

При смене активного слота расписания агент определяет координаты следующей локации через `LocationRegistry`, выбирает промежуточное состояние перемещения (`Traveling` или `ReturningHome`), синхронизирует визуальные флаги мира (например, закрытие лавки при уходе на рынок) и задаёт цель для `NavMeshAgent.SetDestination(...)`. По достижении радиуса прибытия (`remainingDistance <= 0.75 м`) конечный автомат переходит в целевое состояние слота (`WorkingAtShop`, `ShoppingAtMarket`, `RestingAtTavern`, `Sleeping`), а счётчик суточных действий и лог телеметрии обновляются.

## 3.3. Диаграммы и визуализация сцены

- Компонентная архитектура: `docs/img/fig1_architecture.png`
- Граф состояний FSM Торговца Бориса: `docs/img/fig2_fsm_graph.png`
- План деревни «Солнечный перекрёсток» и маршруты NavMesh: `docs/img/fig3_village_map.png`
- Диаграмма последовательности перехода «Лавка → Рынок» в 12:00: `docs/img/fig4_sequence_transition.png`
- Скриншоты работы сцены в разное время суток: `docs/img/scene_01_morning_overview.png` .. `scene_06_baseline_static.png`.

## 3.4. Инструкция по запуску

Подробная инструкция по открытию в Unity 6, запуску тестов и повторному воспроизведению всех графиков приведена в корневом `README.md`.
