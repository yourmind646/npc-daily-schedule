namespace GameAI.AI
{
    /// <summary>
    /// Все состояния конечного автомата неигрового персонажа в течение игровых суток.
    /// </summary>
    public enum NpcState
    {
        IdleStatic = 0,       // Baseline-режим: стоит на месте 24/7
        Sleeping = 1,         // Спит дома ночью
        WakingUp = 2,         // Просыпается утром у крыльца
        Traveling = 3,        // Идёт к следующей локации по NavMesh
        OpeningShop = 4,      // Открывает лавку / готовит прилавок
        WorkingAtShop = 5,    // Торгует в лавке
        ShoppingAtMarket = 6, // Покупает / осматривает товары на рынке
        BakingBread = 7,      // Печёт и продаёт хлеб в пекарне
        Patrolling = 8,       // Патрулирует деревню / несёт караул
        ClosingShop = 9,      // Закрывает лавку вечером
        RestingAtTavern = 10, // Отдыхает в таверне или у колодца
        ReturningHome = 11    // Возвращается домой перед сном
    }

    /// <summary>
    /// Человекочитаемые русские подписи состояний для HUD, бейджей над головой и отчёта.
    /// </summary>
    public static class NpcStateLabels
    {
        public static string ToRussian(NpcState state)
        {
            return state switch
            {
                NpcState.IdleStatic       => "Стоит без дела (Baseline)",
                NpcState.Sleeping         => "Спит дома",
                NpcState.WakingUp         => "Просыпается",
                NpcState.Traveling        => "Идёт по маршруту",
                NpcState.OpeningShop      => "Открывает лавку",
                NpcState.WorkingAtShop    => "Торгует в лавке",
                NpcState.ShoppingAtMarket => "На рынке",
                NpcState.BakingBread      => "Работает в пекарне",
                NpcState.Patrolling       => "На посту / патруль",
                NpcState.ClosingShop      => "Закрывает лавку",
                NpcState.RestingAtTavern  => "Отдыхает вечером",
                NpcState.ReturningHome    => "Возвращается домой",
                _                         => state.ToString()
            };
        }
    }
}
