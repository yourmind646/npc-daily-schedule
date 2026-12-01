using System;
using UnityEngine;
using UnityEngine.AI;
using GameAI.World;

namespace GameAI.AI
{
    /// <summary>
    /// Главный агент суточного распорядка дня NPC.
    /// Связывает три компонента:
    /// 1) Расписание (DailyScheduleAsset / DailyScheduleResolver) — решает, ЧТО делать сейчас.
    /// 2) Конечный автомат (StateMachine&lt;NpcState&gt;) — хранит и меняет состояние.
    /// 3) Unity NavMeshAgent — прокладывает путь и обходит препятствия в деревне.
    /// </summary>
    [RequireComponent(typeof(NavMeshAgent))]
    public sealed class NpcScheduleAgent : MonoBehaviour
    {
        [Header("Конфигурация ИИ")]
        public DailyScheduleAsset schedule;
        public GameClock clock;
        public LocationRegistry locationRegistry;
        public DayNightLighting worldLighting;

        [Header("Режим эксперимента")]
        [Tooltip("Baseline-режим: NPC стоит на месте 24/7 (для сравнения в разделе 4 записки)")]
        public bool baselineStaticMode;

        [Header("Параметры движения")]
        public float arrivalTolerance = 0.75f;
        public float turnSpeed = 6f;

        public StateMachine<NpcState> Fsm { get; private set; }
        public NavMeshAgent NavAgent { get; private set; }
        public ScheduleEntry CurrentEntry { get; private set; }
        public LocationPoint CurrentDestination { get; private set; }

        // Метрики работы агента (для HUD и экспорта в results/)
        public int CompletedActionsToday { get; private set; }
        public int TotalCompletedActions { get; private set; }
        public float TotalDistanceTraveled { get; private set; }
        public int NavPathSuccessCount { get; private set; }
        public int NavPathFailCount { get; private set; }
        public float LastArrivalDelayGameMinutes { get; private set; }
        public bool IsSleepingHidden { get; private set; }

        public string DisplayName => schedule != null ? schedule.DisplayName : gameObject.name;
        public string NpcId => schedule != null ? schedule.NpcId : gameObject.name;
        public NpcState CurrentState => Fsm != null ? Fsm.Current : NpcState.IdleStatic;

        /// <summary>Событие для телеметрии: (агент, пред. состояние, новое состояние, причина, локация).</summary>
        public event Action<NpcScheduleAgent, NpcState, NpcState, string, string> OnStateChanged;

        private Vector3 _lastPosition;
        private Vector3 _spawnPosition;
        private float _entryStartedHour;
        private bool _hasArrivedAtCurrentEntry;
        private Transform _visualRoot;

        private void Awake()
        {
            NavAgent = GetComponent<NavMeshAgent>();
            _spawnPosition = transform.position;
            _lastPosition = transform.position;
            _visualRoot = transform.Find("Visual");
            Fsm = new StateMachine<NpcState>(baselineStaticMode ? NpcState.IdleStatic : NpcState.Sleeping);
            Fsm.OnTransitionDetailed += HandleFsmTransition;
        }

        private void Start()
        {
            if (clock == null) clock = FindFirstObjectByType<GameClock>();
            if (locationRegistry == null) locationRegistry = FindFirstObjectByType<LocationRegistry>();
            if (worldLighting == null) worldLighting = FindFirstObjectByType<DayNightLighting>();

            if (clock != null)
                clock.OnDayCompleted += HandleDayCompleted;

            // Первичная синхронизация позиции с текущим часом при старте сцены
            SnapToCurrentSchedulePosition();
        }

        private void OnDestroy()
        {
            if (clock != null)
                clock.OnDayCompleted -= HandleDayCompleted;
        }

        private void Update()
        {
            if (clock == null || schedule == null) return;

            // Подсчёт пройденной дистанции
            float stepDist = Vector3.Distance(transform.position, _lastPosition);
            if (stepDist > 0.001f && stepDist < 10f)
                TotalDistanceTraveled += stepDist;
            _lastPosition = transform.position;

            if (baselineStaticMode)
            {
                UpdateBaselineMode();
                return;
            }

            // 1. Определяем активный слот расписания по текущему часу
            ScheduleEntry desired = schedule.ResolveAt(clock.CurrentHour);
            if (desired == null) return;

            // 2. Если наступило новое событие расписания — отправляем NPC к новой точке
            if (CurrentEntry == null || CurrentEntry.ActivityId != desired.ActivityId)
            {
                BeginScheduleEntry(desired);
            }

            // 3. Проверяем прибытие в целевую локацию по NavMesh
            if (!_hasArrivedAtCurrentEntry)
            {
                CheckArrivalAndEnterActivity();
            }
            else if (CurrentDestination != null)
            {
                // Плавно разворачиваемся лицом в нужную сторону (например, к прилавку)
                Quaternion targetRot = CurrentDestination.transform.rotation;
                transform.rotation = Quaternion.Slerp(transform.rotation, targetRot, Time.deltaTime * turnSpeed);
            }
        }

        /// <summary>Переключает режим работы: ИИ-распорядок или статичный Baseline 24/7.</summary>
        public void SetBaselineMode(bool enabled)
        {
            baselineStaticMode = enabled;
            if (enabled)
            {
                if (NavAgent != null && NavAgent.isOnNavMesh)
                {
                    NavAgent.ResetPath();
                    NavAgent.Warp(_spawnPosition);
                }
                _lastPosition = transform.position;
                SetSleepingVisual(false);
                CurrentEntry = null;
                CompletedActionsToday = 0;
                Fsm.TrySetState(NpcState.IdleStatic, "baseline_mode");
                SyncMerchantWorldFlags(NpcState.IdleStatic);
            }
            else
            {
                CurrentEntry = null;
                _hasArrivedAtCurrentEntry = false;
                SnapToCurrentSchedulePosition();
            }
        }

        /// <summary>Сбрасывает накопленные счётчики метрик (перед новым прогоном эксперимента).</summary>
        public void ResetMetrics()
        {
            CompletedActionsToday = 0;
            TotalCompletedActions = 0;
            TotalDistanceTraveled = 0f;
            NavPathSuccessCount = 0;
            NavPathFailCount = 0;
            LastArrivalDelayGameMinutes = 0f;
            _lastPosition = transform.position;
        }

        /// <summary>
        /// Телепортирует NPC в локацию, соответствующую текущему часу (при старте сцены или скачке времени).
        /// </summary>
        public void SnapToCurrentSchedulePosition()
        {
            if (clock == null || schedule == null || locationRegistry == null) return;
            if (baselineStaticMode)
            {
                Fsm.TrySetState(NpcState.IdleStatic, "baseline_init");
                return;
            }

            ScheduleEntry entry = schedule.ResolveAt(clock.CurrentHour);
            if (entry == null) return;

            CurrentEntry = entry;
            _entryStartedHour = clock.CurrentHour;
            _hasArrivedAtCurrentEntry = true;

            if (locationRegistry.TryGetLocation(entry.LocationId, out var point))
            {
                CurrentDestination = point;
                Vector3 pos = SampleNavMeshPosition(point.transform.position);
                if (NavAgent != null && NavAgent.isOnNavMesh)
                {
                    NavAgent.ResetPath();
                    NavAgent.Warp(pos);
                }
                else
                {
                    transform.position = pos;
                }
                transform.rotation = point.transform.rotation;
                _lastPosition = transform.position;
            }

            Fsm.TrySetState(entry.TargetState, $"snap:{entry.ActivityId}");
            CompletedActionsToday = Mathf.Max(CompletedActionsToday, 1);
            SetSleepingVisual(entry.TargetState == NpcState.Sleeping);
            SyncMerchantWorldFlags(entry.TargetState);
        }

        private void BeginScheduleEntry(ScheduleEntry entry)
        {
            CurrentEntry = entry;
            _entryStartedHour = clock.CurrentHour;
            _hasArrivedAtCurrentEntry = false;
            SetSleepingVisual(false);

            if (locationRegistry == null || !locationRegistry.TryGetLocation(entry.LocationId, out var point))
            {
                NavPathFailCount++;
                EnterTargetActivityState();
                return;
            }

            CurrentDestination = point;
            Vector3 targetPos = SampleNavMeshPosition(point.transform.position);
            float dist = Vector3.Distance(transform.position, targetPos);

            // Если уже находимся на месте — сразу переходим к деятельности
            if (dist <= Mathf.Max(arrivalTolerance, point.arrivalRadius))
            {
                NavPathSuccessCount++;
                EnterTargetActivityState();
                return;
            }

            // Выбираем промежуточное состояние перемещения (обычный путь или возврат домой)
            NpcState moveState = entry.TargetState == NpcState.Sleeping
                ? NpcState.ReturningHome
                : NpcState.Traveling;

            Fsm.TrySetState(moveState, $"move_to:{entry.LocationId}");
            SyncMerchantWorldFlags(moveState);

            if (NavAgent != null && NavAgent.isOnNavMesh)
            {
                // Ускоряем шаг пропорционально ускорению игровых часов, чтобы NPC успевал по расписанию
                float speedScale = Mathf.Clamp(clock.timeMultiplier, 1f, 20f);
                NavAgent.speed = 3.4f * speedScale;
                NavAgent.acceleration = 18f * speedScale;

                bool ok = NavAgent.SetDestination(targetPos);
                if (ok) NavPathSuccessCount++;
                else NavPathFailCount++;
            }
        }

        private void CheckArrivalAndEnterActivity()
        {
            if (CurrentDestination == null)
            {
                EnterTargetActivityState();
                return;
            }

            // Адаптивная скорость при переключении ускорения на лету
            if (NavAgent != null && NavAgent.isOnNavMesh && clock != null)
            {
                float speedScale = Mathf.Clamp(clock.timeMultiplier, 1f, 20f);
                NavAgent.speed = 3.4f * speedScale;
                NavAgent.acceleration = 18f * speedScale;
            }

            float radius = Mathf.Max(arrivalTolerance, CurrentDestination.arrivalRadius);
            bool reachedByNav = NavAgent != null
                && NavAgent.isOnNavMesh
                && !NavAgent.pathPending
                && NavAgent.remainingDistance <= radius;

            bool reachedByDist = Vector3.Distance(transform.position, CurrentDestination.transform.position) <= radius + 0.25f;

            if (reachedByNav || reachedByDist)
            {
                if (NavAgent != null && NavAgent.isOnNavMesh)
                    NavAgent.ResetPath();

                EnterTargetActivityState();
            }
        }

        private void EnterTargetActivityState()
        {
            _hasArrivedAtCurrentEntry = true;
            if (CurrentEntry == null) return;

            float elapsedHours = clock.CurrentHour - _entryStartedHour;
            if (elapsedHours < 0f) elapsedHours += 24f;
            LastArrivalDelayGameMinutes = elapsedHours * 60f;

            CompletedActionsToday++;
            TotalCompletedActions++;

            Fsm.TrySetState(CurrentEntry.TargetState, $"arrive:{CurrentEntry.ActivityId}");
            SetSleepingVisual(CurrentEntry.TargetState == NpcState.Sleeping);
            SyncMerchantWorldFlags(CurrentEntry.TargetState);
        }

        private void UpdateBaselineMode()
        {
            if (Fsm.Current != NpcState.IdleStatic)
                Fsm.TrySetState(NpcState.IdleStatic, "baseline_mode");
        }

        private void HandleDayCompleted(int newDay)
        {
            CompletedActionsToday = 0;
        }

        private void HandleFsmTransition(NpcState from, NpcState to, string reason)
        {
            string loc = CurrentEntry != null ? CurrentEntry.LocationId : "Spawn";
            OnStateChanged?.Invoke(this, from, to, reason, loc);
        }

        private void SetSleepingVisual(bool sleeping)
        {
            IsSleepingHidden = sleeping;
            // Во время сна NPC заходит в дом (визуал чуть опускаем/убираем в крыльцо, а над домом идёт дым)
            if (_visualRoot != null)
                _visualRoot.localScale = sleeping ? new Vector3(0.85f, 0.55f, 0.85f) : Vector3.one;
        }

        private void SyncMerchantWorldFlags(NpcState state)
        {
            if (worldLighting == null || schedule == null) return;
            if (schedule.NpcId != "merchant_boris") return;

            bool open = state == NpcState.OpeningShop || state == NpcState.WorkingAtShop;
            worldLighting.SetShopOpen(open);
            worldLighting.SetMerchantAtHome(state == NpcState.Sleeping || state == NpcState.WakingUp);
        }

        private static Vector3 SampleNavMeshPosition(Vector3 desired)
        {
            if (NavMesh.SamplePosition(desired, out var hit, 3.0f, NavMesh.AllAreas))
                return hit.position;
            return desired;
        }
    }
}
