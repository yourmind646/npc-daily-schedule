using System.Collections.Generic;
using GameAI.AI;
using GameAI.World;
using NUnit.Framework;

namespace GameAI.Tests.EditMode
{
    public class DailyScheduleResolverTests
    {
        private static List<ScheduleEntry> CreateMerchantSchedule() => new()
        {
            new ScheduleEntry("sleep",   "Сон дома",         22f,  6f, NpcState.Sleeping,         "MerchantHouse", 1),
            new ScheduleEntry("wake",    "Подъём",            6f,  7f, NpcState.WakingUp,         "MerchantHouse", 2),
            new ScheduleEntry("open",    "Открытие лавки",    7f,  8f, NpcState.OpeningShop,      "MerchantShop",  2),
            new ScheduleEntry("work_am", "Утренняя торговля", 8f, 12f, NpcState.WorkingAtShop,    "MerchantShop",  2),
            new ScheduleEntry("market",  "Поход на рынок",   12f, 14f, NpcState.ShoppingAtMarket, "MarketFruits",  3),
            new ScheduleEntry("work_pm", "Дневная торговля", 14f, 18f, NpcState.WorkingAtShop,    "MerchantShop",  2),
            new ScheduleEntry("close",   "Закрытие лавки",   18f, 19f, NpcState.ClosingShop,      "MerchantShop",  2),
            new ScheduleEntry("tavern",  "Отдых в таверне",  19f, 22f, NpcState.RestingAtTavern,  "TavernPorch",   2),
        };

        [Test]
        public void ContainsHour_MidnightWrapRange_MatchesLateNightAndEarlyMorning()
        {
            var sleep = new ScheduleEntry("sleep", "Сон", 22f, 6f, NpcState.Sleeping, "MerchantHouse");

            Assert.IsTrue(sleep.ContainsHour(22.0f));
            Assert.IsTrue(sleep.ContainsHour(23.75f));
            Assert.IsTrue(sleep.ContainsHour(0.0f));
            Assert.IsTrue(sleep.ContainsHour(5.99f));
            Assert.IsFalse(sleep.ContainsHour(6.0f));
            Assert.IsFalse(sleep.ContainsHour(12.0f));
        }

        [Test]
        public void Resolve_ReturnsExpectedActivityAcrossFullDay()
        {
            var entries = CreateMerchantSchedule();

            Assert.AreEqual(NpcState.Sleeping,         DailyScheduleResolver.Resolve(entries,  2.5f).TargetState);
            Assert.AreEqual(NpcState.WakingUp,         DailyScheduleResolver.Resolve(entries,  6.5f).TargetState);
            Assert.AreEqual(NpcState.OpeningShop,      DailyScheduleResolver.Resolve(entries,  7.2f).TargetState);
            Assert.AreEqual(NpcState.WorkingAtShop,    DailyScheduleResolver.Resolve(entries, 10.0f).TargetState);
            Assert.AreEqual(NpcState.ShoppingAtMarket, DailyScheduleResolver.Resolve(entries, 13.0f).TargetState);
            Assert.AreEqual(NpcState.WorkingAtShop,    DailyScheduleResolver.Resolve(entries, 16.0f).TargetState);
            Assert.AreEqual(NpcState.ClosingShop,      DailyScheduleResolver.Resolve(entries, 18.5f).TargetState);
            Assert.AreEqual(NpcState.RestingAtTavern,  DailyScheduleResolver.Resolve(entries, 20.5f).TargetState);
            Assert.AreEqual(NpcState.Sleeping,         DailyScheduleResolver.Resolve(entries, 23.0f).TargetState);
        }

        [Test]
        public void Resolve_OverlappingEntries_SelectsHigherPriority()
        {
            var entries = new List<ScheduleEntry>
            {
                new("base_work", "Работа", 8f, 18f, NpcState.WorkingAtShop, "MerchantShop", priority: 1),
                new("lunch_mkt", "Рынок", 12f, 14f, NpcState.ShoppingAtMarket, "MarketFruits", priority: 5),
            };

            Assert.AreEqual("lunch_mkt", DailyScheduleResolver.Resolve(entries, 12.5f).ActivityId);
            Assert.AreEqual("base_work", DailyScheduleResolver.Resolve(entries, 15.0f).ActivityId);
        }

        [Test]
        public void ComputeDayCoverage_FullMerchantSchedule_Is100Percent()
        {
            var entries = CreateMerchantSchedule();
            float coverage = DailyScheduleResolver.ComputeDayCoverage(entries, stepMinutes: 15);
            Assert.AreEqual(1.0f, coverage, 0.0001f);
        }

        [Test]
        public void CountDailyTransitions_ReturnsEightDistinctActionsPerDay()
        {
            var entries = CreateMerchantSchedule();
            int count = DailyScheduleResolver.CountDailyTransitions(entries, stepMinutes: 10);
            Assert.AreEqual(9, count); // sleep(0..6) -> wake -> open -> work_am -> market -> work_pm -> close -> tavern -> sleep(22..24)
        }

        [Test]
        public void Resolve_EmptySchedule_ReturnsNullSafely()
        {
            Assert.IsNull(DailyScheduleResolver.Resolve(new List<ScheduleEntry>(), 10f));
            Assert.AreEqual(0f, DailyScheduleResolver.ComputeDayCoverage(null));
        }

        [Test]
        public void ClockModel_AdvancesPastMidnight_IncrementsDayAndFiresEvents()
        {
            var clock = new ClockModel(startHour: 23.5f, startDay: 1, realSecondsPerGameDay: 24f);
            int daysCompleted = 0;
            int hourChanges = 0;
            clock.OnDayCompleted += _ => daysCompleted++;
            clock.OnHourChanged += _ => hourChanges++;

            clock.Tick(1.0f); // +1 игровой час -> 00:30, День 2

            Assert.AreEqual(2, clock.CurrentDay);
            Assert.AreEqual(0.5f, clock.CurrentHour, 0.001f);
            Assert.AreEqual(1, daysCompleted);
            Assert.AreEqual(1, hourChanges);
        }

        [Test]
        public void ClockModel_WhenPaused_DoesNotAdvance()
        {
            var clock = new ClockModel(startHour: 9.0f, startDay: 1, realSecondsPerGameDay: 24f) { IsPaused = true };
            clock.Tick(5.0f);
            Assert.AreEqual(9.0f, clock.CurrentHour, 0.0001f);
        }

        [Test]
        public void NpcStateLabels_ReturnsNonEmptyRussianTextForAllStates()
        {
            foreach (NpcState s in System.Enum.GetValues(typeof(NpcState)))
            {
                string label = NpcStateLabels.ToRussian(s);
                Assert.IsFalse(string.IsNullOrWhiteSpace(label), $"Empty label for {s}");
            }
        }
    }
}
