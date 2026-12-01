using System;
using UnityEngine;

namespace GameAI.World
{
    /// <summary>
    /// Чистая логика суточных игровых часов (0..24 ч) без зависимости от MonoBehaviour.
    /// Покрывается модульными тестами в EditMode.
    /// </summary>
    public sealed class ClockModel
    {
        public float CurrentHour { get; private set; }
        public int CurrentDay { get; private set; }
        public float RealSecondsPerGameDay { get; set; }
        public float TimeMultiplier { get; set; } = 1f;
        public bool IsPaused { get; set; }

        public event Action<int> OnHourChanged;
        public event Action<int> OnDayCompleted;

        private int _lastWholeHour;

        public ClockModel(float startHour = 6.0f, int startDay = 1, float realSecondsPerGameDay = 120f)
        {
            CurrentHour = Normalize(startHour);
            CurrentDay = Math.Max(1, startDay);
            RealSecondsPerGameDay = Math.Max(1f, realSecondsPerGameDay);
            _lastWholeHour = (int)Math.Floor(CurrentHour);
        }

        /// <summary>Продвигает игровое время на deltaRealSeconds реальных секунд.</summary>
        public void Tick(float deltaRealSeconds)
        {
            if (IsPaused || deltaRealSeconds <= 0f)
                return;

            float hoursToAdd = (deltaRealSeconds / RealSecondsPerGameDay) * 24f * TimeMultiplier;
            float nextHour = CurrentHour + hoursToAdd;

            while (nextHour >= 24f)
            {
                nextHour -= 24f;
                CurrentDay++;
                OnDayCompleted?.Invoke(CurrentDay);
            }

            CurrentHour = nextHour;
            int wholeHour = (int)Math.Floor(CurrentHour);
            if (wholeHour != _lastWholeHour)
            {
                _lastWholeHour = wholeHour;
                OnHourChanged?.Invoke(wholeHour);
            }
        }

        /// <summary>Мгновенно устанавливает заданный час (для демонстрации и тестов).</summary>
        public void SetHour(float hour)
        {
            CurrentHour = Normalize(hour);
            int wholeHour = (int)Math.Floor(CurrentHour);
            if (wholeHour != _lastWholeHour)
            {
                _lastWholeHour = wholeHour;
                OnHourChanged?.Invoke(wholeHour);
            }
        }

        public string GetFormattedTime()
        {
            int hh = (int)Math.Floor(CurrentHour);
            int mm = (int)Math.Floor((CurrentHour - hh) * 60f);
            return $"{hh:00}:{mm:00}";
        }

        public string GetTimeOfDayLabel()
        {
            if (CurrentHour >= 5.5f && CurrentHour < 9.5f) return "Утро";
            if (CurrentHour >= 9.5f && CurrentHour < 17.5f) return "День";
            if (CurrentHour >= 17.5f && CurrentHour < 21.0f) return "Вечер";
            return "Ночь";
        }

        private static float Normalize(float h)
        {
            float n = h % 24f;
            return n < 0f ? n + 24f : n;
        }
    }

    /// <summary>
    /// Компонент игровых часов на сцене. Управляет течением игровых суток.
    /// </summary>
    public sealed class GameClock : MonoBehaviour
    {
        [Header("Настройки времени суток")]
        [Tooltip("Стартовый час при запуске сцены (0..24)")]
        [Range(0f, 23.99f)]
        public float startHour = 6.25f;

        [Tooltip("Сколько реальных секунд длится 1 игровой день при скорости 1x")]
        public float realSecondsPerGameDay = 120f;

        [Tooltip("Текущий множитель скорости времени")]
        public float timeMultiplier = 1f;

        public bool isPaused;

        public ClockModel Model { get; private set; }

        public float CurrentHour => Model != null ? Model.CurrentHour : startHour;
        public int CurrentDay => Model != null ? Model.CurrentDay : 1;

        public event Action<float> OnTimeUpdated;
        public event Action<int> OnHourChanged;
        public event Action<int> OnDayCompleted;

        private void Awake()
        {
            EnsureInitialized();
        }

        public void EnsureInitialized()
        {
            if (Model != null) return;
            Model = new ClockModel(startHour, 1, realSecondsPerGameDay)
            {
                TimeMultiplier = timeMultiplier,
                IsPaused = isPaused
            };
            Model.OnHourChanged += h => OnHourChanged?.Invoke(h);
            Model.OnDayCompleted += d => OnDayCompleted?.Invoke(d);
        }

        private void Update()
        {
            EnsureInitialized();
            Model.RealSecondsPerGameDay = Mathf.Max(1f, realSecondsPerGameDay);
            Model.TimeMultiplier = timeMultiplier;
            Model.IsPaused = isPaused;
            Model.Tick(Time.deltaTime);
            OnTimeUpdated?.Invoke(Model.CurrentHour);
        }

        public void SetHour(float hour)
        {
            EnsureInitialized();
            Model.SetHour(hour);
            OnTimeUpdated?.Invoke(Model.CurrentHour);
        }

        public void SetMultiplier(float mult)
        {
            timeMultiplier = Mathf.Max(0f, mult);
            isPaused = mult <= 0.001f;
            if (Model != null)
            {
                Model.TimeMultiplier = timeMultiplier;
                Model.IsPaused = isPaused;
            }
        }
    }
}
