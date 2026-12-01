using System;
using System.Collections.Generic;

namespace GameAI.AI
{
    /// <summary>
    /// Конечный автомат (FSM) без зависимости от UnityEngine — легко тестируется в EditMode.
    /// Поддерживает как переходы по строковым триггерам (из шаблона курса),
    /// так и прямые проверенные переходы с указанием причины для телеметрии.
    /// </summary>
    public sealed class StateMachine<TState> where TState : Enum
    {
        private readonly Dictionary<(TState, string), TState> _transitions = new();

        public TState Current { get; private set; }
        public string LastTransitionReason { get; private set; } = "init";
        public int TransitionCount { get; private set; }

        /// <summary>Событие перехода: (предыдущее состояние, новое состояние).</summary>
        public event Action<TState, TState> OnTransition;

        /// <summary>Расширенное событие перехода с причиной для логов и UI.</summary>
        public event Action<TState, TState, string> OnTransitionDetailed;

        public StateMachine(TState initial)
        {
            Current = initial;
        }

        /// <summary>Регистрирует переход из состояния from в состояние to по триггеру.</summary>
        public void AddTransition(TState from, string trigger, TState to)
        {
            _transitions[(from, trigger)] = to;
        }

        /// <summary>Выполняет переход по триггеру, если он разрешён для текущего состояния.</summary>
        public bool Fire(string trigger)
        {
            if (!_transitions.TryGetValue((Current, trigger), out var next))
                return false;

            return ApplyTransition(next, trigger);
        }

        /// <summary>
        /// Переводит автомат в состояние next, если оно отличается от текущего.
        /// Используется планировщиком распорядка дня при смене временного слота.
        /// </summary>
        public bool TrySetState(TState next, string reason)
        {
            if (EqualityComparer<TState>.Default.Equals(Current, next))
                return false;

            return ApplyTransition(next, string.IsNullOrWhiteSpace(reason) ? "schedule" : reason);
        }

        private bool ApplyTransition(TState next, string reason)
        {
            var prev = Current;
            Current = next;
            LastTransitionReason = reason;
            TransitionCount++;
            OnTransition?.Invoke(prev, next);
            OnTransitionDetailed?.Invoke(prev, next, reason);
            return true;
        }
    }
}
