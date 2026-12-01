using System;
using System.Collections.Generic;

namespace GameAI.AI
{
    /// <summary>
    /// Чистый решатель суточного расписания NPC.
    /// По текущему игровому часу выбирает активную запись с учётом приоритета
    /// и умеет проверять полноту покрытия 24-часового цикла.
    /// </summary>
    public static class DailyScheduleResolver
    {
        /// <summary>
        /// Возвращает наиболее приоритетную запись расписания для указанного часа (0..24),
        /// либо null, если ни одна запись не подходит.
        /// </summary>
        public static ScheduleEntry Resolve(IReadOnlyList<ScheduleEntry> entries, float currentHour)
        {
            if (entries == null || entries.Count == 0)
                return null;

            ScheduleEntry best = null;
            for (int i = 0; i < entries.Count; i++)
            {
                var entry = entries[i];
                if (entry == null || !entry.ContainsHour(currentHour))
                    continue;

                if (best == null || entry.Priority > best.Priority)
                    best = entry;
            }

            return best;
        }

        /// <summary>
        /// Проверяет, покрывает ли расписание все 24 часа суток с шагом stepMinutes (по умолчанию 15 мин).
        /// Возвращает долю покрытых суток в диапазоне [0..1].
        /// </summary>
        public static float ComputeDayCoverage(IReadOnlyList<ScheduleEntry> entries, int stepMinutes = 15)
        {
            if (entries == null || entries.Count == 0 || stepMinutes <= 0)
                return 0f;

            int totalSteps = (24 * 60) / stepMinutes;
            int covered = 0;

            for (int i = 0; i < totalSteps; i++)
            {
                float hour = (i * stepMinutes) / 60f;
                if (Resolve(entries, hour) != null)
                    covered++;
            }

            return (float)covered / totalSteps;
        }

        /// <summary>
        /// Подсчитывает количество переключений активностей за полные игровые сутки (00:00 -> 24:00).
        /// Это ключевая метрика «число действий в игровом дне» из задания.
        /// </summary>
        public static int CountDailyTransitions(IReadOnlyList<ScheduleEntry> entries, int stepMinutes = 10)
        {
            if (entries == null || entries.Count == 0 || stepMinutes <= 0)
                return 0;

            int totalSteps = (24 * 60) / stepMinutes;
            ScheduleEntry prev = Resolve(entries, 0f);
            int transitions = prev != null ? 1 : 0;

            for (int i = 1; i < totalSteps; i++)
            {
                float hour = (i * stepMinutes) / 60f;
                ScheduleEntry curr = Resolve(entries, hour);
                if (curr != null && (prev == null || curr.ActivityId != prev.ActivityId))
                {
                    transitions++;
                    prev = curr;
                }
            }

            return transitions;
        }
    }
}
