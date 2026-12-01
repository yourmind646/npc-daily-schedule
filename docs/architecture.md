# Архитектура системы управления распорядком дня NPC

## 1. Общая компонентная архитектура

Система разделена на **чистое ядро принятия решений** (без зависимостей от `UnityEngine`, полностью покрытое EditMode-тестами) и **игровой слой Unity 6** (навигация `NavMesh`, освещение, анимация, HUD и телеметрия).

```mermaid
flowchart LR
    Clock["GameClock<br/>(00:00–24:00)"] --> Agent["NpcScheduleAgent<br/>(оркестратор)"]
    Asset["DailyScheduleAsset<br/>(ScriptableObject)"] --> Resolver["DailyScheduleResolver<br/>(чистый C#)"]
    Resolver --> Agent
    Agent --> FSM["StateMachine&lt;NpcState&gt;<br/>(чистый C# FSM)"]
    LocReg["LocationRegistry<br/>(12 точек интереса)"] --> Agent
    Agent --> Nav["Unity NavMeshAgent<br/>(AI Navigation 2.0)"]
    Agent --> Anim["NpcProceduralAnimator<br/>(Blender-иерархия)"]
    Agent --> World["DayNightLighting<br/>(лавка, фонари, дым)"]
    FSM --> Tel["SimulationTelemetry<br/>(CSV -> results/raw/)"]
    FSM --> UI["VillageHudController &amp;<br/>NpcWorldBadge"]
```

## 2. Граф состояний конечного автомата (FSM) Торговца Бориса

```mermaid
stateDiagram-v2
    [*] --> Sleeping : старт 00:00 (MerchantHouse)
    Sleeping --> WakingUp : 06:00 подъём
    WakingUp --> Traveling : 06:45 цель MerchantShop
    Traveling --> OpeningShop : прибытие к лавке (NavMesh)
    OpeningShop --> WorkingAtShop : 08:00 лавка открыта
    WorkingAtShop --> Traveling : 12:00 цель MarketFruits
    Traveling --> ShoppingAtMarket : прибытие на рынок
    ShoppingAtMarket --> Traveling : 14:00 цель MerchantShop
    Traveling --> WorkingAtShop : возврат в лавку
    WorkingAtShop --> ClosingShop : 18:00 закрытие лавки
    ClosingShop --> Traveling : 19:00 цель TavernPorch
    Traveling --> RestingAtTavern : прибытие в таверну
    RestingAtTavern --> ReturningHome : 21:30 цель MerchantHouse
    ReturningHome --> Sleeping : прибытие домой (22:00)
```

## 3. Суточное расписание трёх жителей (переиспользуемость без программирования)

| Персонаж | 00:00–06:00 | 06:00–08:00 | 08:00–12:00 | 12:00–14:00 | 14:00–18:00 | 18:00–21:30 | 21:30–24:00 |
|---|---|---|---|---|---|---|---|
| **Торговец Борис** | Сон дома | Подъём → Открытие лавки | Торговля в лавке | Поход на рынок | Торговля в лавке | Закрытие лавки → Таверна | Возврат → Сон дома |
| **Пекарь Анна** | Сон (до 05:00) → Выпечка | Работа в пекарне | Пекарня → Рынок (11:00) | Рынок → Пекарня (13:00) | Продажа хлеба | Отдых у колодца → Таверна | Сон |
| **Стражник Иван** | Ночной пост у ворот → Отдых в башне (04:00) | Отдых в башне | Патруль площади у колодца | Охрана рынка | Пост у южных ворот | Вечерний обход таверны | Ночной пост у ворот |
