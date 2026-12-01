using UnityEngine;
using UnityEngine.AI;

namespace GameAI.AI
{
    /// <summary>
    /// Лёгкий процедурный аниматор для стилизованных моделей из Blender.
    /// Управляет дочерними суставами (Torso, Head, ArmL, ArmR, LegL, LegR):
    /// ходьба, дыхание на месте, рабочие жесты в лавке/пекарне и осмотр рынка.
    /// </summary>
    public sealed class NpcProceduralAnimator : MonoBehaviour
    {
        public NpcScheduleAgent scheduleAgent;
        public NavMeshAgent navAgent;

        private Transform _visualRoot;
        private Transform _head;
        private Transform _armL;
        private Transform _armR;
        private Transform _legL;
        private Transform _legR;

        private Vector3 _visualBasePos;
        private float _phase;

        private void Start()
        {
            if (scheduleAgent == null) scheduleAgent = GetComponent<NpcScheduleAgent>();
            if (navAgent == null) navAgent = GetComponent<NavMeshAgent>();

            // Ищем иерархию суставов внутри FBX-модели
            _visualRoot = transform.Find("Visual");
            _head  = FindDeepChild(transform, "Head");
            _armL  = FindDeepChild(transform, "ArmL");
            _armR  = FindDeepChild(transform, "ArmR");
            _legL  = FindDeepChild(transform, "LegL");
            _legR  = FindDeepChild(transform, "LegR");

            if (_visualRoot != null) _visualBasePos = _visualRoot.localPosition;
            _phase = Random.Range(0f, Mathf.PI * 2f);
        }

        private void Update()
        {
            if (_visualRoot == null) return;

            float speed = navAgent != null ? navAgent.velocity.magnitude : 0f;
            NpcState state = scheduleAgent != null ? scheduleAgent.CurrentState : NpcState.IdleStatic;

            if (speed > 0.15f)
            {
                // Живой шаг: размах рук и ног в противофазе + лёгкий вертикальный пружинящий ход
                _phase += Time.deltaTime * Mathf.Clamp(speed * 3.1f, 5f, 16f);
                float swing = Mathf.Sin(_phase) * 32f;
                float bounce = Mathf.Abs(Mathf.Sin(_phase)) * 0.055f;

                SetLocalRotX(_legL, swing);
                SetLocalRotX(_legR, -swing);
                SetLocalRotX(_armL, -swing * 0.75f);
                SetLocalRotX(_armR, swing * 0.75f);
                _visualRoot.localPosition = _visualBasePos + Vector3.up * bounce;
                SetLocalRotZ(_head, Mathf.Sin(_phase * 0.5f) * 6f);
            }
            else if (state == NpcState.WorkingAtShop || state == NpcState.BakingBread || state == NpcState.OpeningShop)
            {
                // Работа за прилавком / печью: аккуратные движения рук и повороты головы
                _phase += Time.deltaTime * 3.6f;
                SetLocalRotX(_legL, 0f);
                SetLocalRotX(_legR, 0f);
                SetLocalRotX(_armL, -22f + Mathf.Sin(_phase) * 14f);
                SetLocalRotX(_armR, -22f + Mathf.Cos(_phase * 1.15f) * 14f);
                _visualRoot.localPosition = _visualBasePos + Vector3.up * (Mathf.Sin(_phase * 0.8f) * 0.015f);
                SetLocalRotZ(_head, Mathf.Sin(_phase * 0.45f) * 14f);
            }
            else if (state == NpcState.ShoppingAtMarket || state == NpcState.RestingAtTavern)
            {
                // Осмотр товаров на рынке / общение в таверне
                _phase += Time.deltaTime * 2.2f;
                SetLocalRotX(_legL, 0f);
                SetLocalRotX(_legR, 0f);
                SetLocalRotX(_armL, -10f + Mathf.Sin(_phase) * 8f);
                SetLocalRotX(_armR, -10f - Mathf.Sin(_phase) * 8f);
                _visualRoot.localPosition = _visualBasePos + Vector3.up * (Mathf.Sin(_phase) * 0.014f);
                SetLocalRotZ(_head, Mathf.Sin(_phase * 0.65f) * 20f);
            }
            else
            {
                // Спокойное дыхание (чтобы персонаж не казался каменной статуей)
                _phase += Time.deltaTime * 1.8f;
                SetLocalRotX(_legL, 0f);
                SetLocalRotX(_legR, 0f);
                SetLocalRotX(_armL, Mathf.Sin(_phase) * 3f);
                SetLocalRotX(_armR, -Mathf.Sin(_phase) * 3f);
                _visualRoot.localPosition = _visualBasePos + Vector3.up * (Mathf.Sin(_phase) * 0.012f);
                SetLocalRotZ(_head, Mathf.Sin(_phase * 0.4f) * 5f);
            }
        }

        private static void SetLocalRotX(Transform t, float deg)
        {
            if (t == null) return;
            var e = t.localEulerAngles;
            t.localEulerAngles = new Vector3(deg, e.y, e.z);
        }

        private static void SetLocalRotZ(Transform t, float deg)
        {
            if (t == null) return;
            var e = t.localEulerAngles;
            t.localEulerAngles = new Vector3(e.x, e.y, deg);
        }

        private static Transform FindDeepChild(Transform parent, string targetName)
        {
            foreach (Transform child in parent)
            {
                if (child.name == targetName) return child;
                var found = FindDeepChild(child, targetName);
                if (found != null) return found;
            }
            return null;
        }
    }
}
