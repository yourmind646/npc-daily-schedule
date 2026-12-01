using System;

namespace GameAI.AI
{
    /// <summary>
    /// Один временной интервал суточного распорядка дня NPC.
    /// Чистый C#-класс без привязки к UnityEngine (подходит для EditMode-тестов).
    /// Поддерживает перенос через полночь (например, StartHour = 22, EndHour = 6).
    /// </summary>
    [Serializable]
    public sealed class ScheduleEntry
    {
        public string ActivityId = "activity";
        public string ActivityLabel = "Занятие";
        public float StartHour = 8f;
        public float EndHour = 12f;
        public NpcState TargetState = NpcState.WorkingAtShop;
        public string LocationId = "MerchantShop";
        public int Priority = 0;

        public ScheduleEntry() { }

        public ScheduleEntry(
            string activityId,
            string activityLabel,
            float startHour,
            float endHour,
            NpcState targetState,
            string locationId,
            int priority = 0)
        {
            ActivityId = activityId;
            ActivityLabel = activityLabel;
            StartHour = NormalizeHour(startHour);
            EndHour = NormalizeHour(endHour);
            TargetState = targetState;
            LocationId = locationId;
            Priority = priority;
        }

        /// <summary>
        /// Проверяет, попадает ли заданный час (0..24) в интервал [StartHour, EndHour).
        /// Корректно обрабатывает ночные интервалы через полночь (StartHour > EndHour).
        /// </summary>
        public bool ContainsHour(float hour)
        {
            float h = NormalizeHour(hour);
            float start = NormalizeHour(StartHour);
            float end = NormalizeHour(EndHour);

            if (Math.Abs(start - end) < 0.0001f)
                return true; // Круглосуточный слот

            if (start < end)
                return h >= start && h < end;

            // Перенос через полночь: например, [22:00, 06:00)
            return h >= start || h < end;
        }

        /// <summary>Форматирует интервал для UI и логов: "08:00–12:00".</summary>
        public string FormatRange()
        {
            return $"{FormatHour(StartHour)}–{FormatHour(EndHour)}";
        }

        public static float NormalizeHour(float hour)
        {
            float h = hour % 24f;
            if (h < 0f) h += 24f;
            return h;
        }

        public static string FormatHour(float hour)
        {
            float h = NormalizeHour(hour);
            int hh = (int)Math.Floor(h);
            int mm = (int)Math.Floor((h - hh) * 60f);
            return $"{hh:00}:{mm:00}";
        }
    }
}
