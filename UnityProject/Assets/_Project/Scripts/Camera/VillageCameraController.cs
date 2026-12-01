using UnityEngine;
using UnityEngine.InputSystem;

namespace GameAI.CameraRig
{
    /// <summary>
    /// Удобная камера обзора деревни: поддерживает пресеты (Общий вид, Лавка, Рынок, Слежение за Борисом),
    /// а также свободное управление WASD, вращение ПКМ и зум колёсиком мыши (через Unity Input System).
    /// </summary>
    public sealed class VillageCameraController : MonoBehaviour
    {
        public Transform followTarget;
        public Vector3 focusPoint = new Vector3(0f, 1.2f, 0f);
        public float distance = 28f;
        public float pitchDegrees = 34f;
        public float yawDegrees = 18f;
        public float smoothSpeed = 6f;

        private bool _followMode;
        private Vector3 _targetFocus;
        private float _targetDistance;
        private float _targetPitch;
        private float _targetYaw;

        private void Awake()
        {
            _targetFocus = focusPoint;
            _targetDistance = distance;
            _targetPitch = pitchDegrees;
            _targetYaw = yawDegrees;
            ApplyCameraImmediate();
        }

        private void LateUpdate()
        {
            HandleUserInput();

            if (_followMode && followTarget != null)
                _targetFocus = followTarget.position + Vector3.up * 1.4f;

            focusPoint = Vector3.Lerp(focusPoint, _targetFocus, Time.unscaledDeltaTime * smoothSpeed);
            distance   = Mathf.Lerp(distance, _targetDistance, Time.unscaledDeltaTime * smoothSpeed);
            pitchDegrees = Mathf.Lerp(pitchDegrees, _targetPitch, Time.unscaledDeltaTime * smoothSpeed);
            yawDegrees   = Mathf.Lerp(yawDegrees, _targetYaw, Time.unscaledDeltaTime * smoothSpeed);

            ApplyCameraImmediate();
        }

        private void HandleUserInput()
        {
            var kb = Keyboard.current;
            var mouse = Mouse.current;
            float dt = Time.unscaledDeltaTime;

            if (kb != null)
            {
                Vector3 move = Vector3.zero;
                if (kb.wKey.isPressed || kb.upArrowKey.isPressed)    move += Vector3.forward;
                if (kb.sKey.isPressed || kb.downArrowKey.isPressed)  move += Vector3.back;
                if (kb.dKey.isPressed || kb.rightArrowKey.isPressed) move += Vector3.right;
                if (kb.aKey.isPressed || kb.leftArrowKey.isPressed)  move += Vector3.left;

                if (move.sqrMagnitude > 0.01f)
                {
                    _followMode = false;
                    Quaternion yawRot = Quaternion.Euler(0f, _targetYaw, 0f);
                    _targetFocus += (yawRot * move.normalized) * (14f * dt);
                    _targetFocus.x = Mathf.Clamp(_targetFocus.x, -26f, 26f);
                    _targetFocus.z = Mathf.Clamp(_targetFocus.z, -24f, 24f);
                }

                if (kb.qKey.isPressed) _targetYaw -= 55f * dt;
                if (kb.eKey.isPressed) _targetYaw += 55f * dt;
            }

            if (mouse != null)
            {
                if (mouse.rightButton.isPressed)
                {
                    Vector2 delta = mouse.delta.ReadValue();
                    _targetYaw += delta.x * 0.25f;
                    _targetPitch = Mathf.Clamp(_targetPitch - delta.y * 0.20f, 16f, 68f);
                }

                float scroll = mouse.scroll.ReadValue().y;
                if (Mathf.Abs(scroll) > 0.01f)
                {
                    _targetDistance = Mathf.Clamp(_targetDistance - scroll * 0.03f, 8f, 44f);
                }
            }
        }

        public void SetPreset(Vector3 focus, float dist, float pitch, float yaw, bool follow = false, bool immediate = false)
        {
            _followMode = follow;
            _targetFocus = focus;
            _targetDistance = dist;
            _targetPitch = pitch;
            _targetYaw = yaw;

            if (immediate)
            {
                focusPoint = _targetFocus;
                distance = _targetDistance;
                pitchDegrees = _targetPitch;
                yawDegrees = _targetYaw;
                ApplyCameraImmediate();
            }
        }

        public void SetOverview(bool immediate = false) =>
            SetPreset(new Vector3(0f, 1.0f, -1.0f), 31f, 34f, 14f, false, immediate);

        public void SetShopView(bool immediate = false) =>
            SetPreset(new Vector3(-9.5f, 1.6f, 5.5f), 13.5f, 24f, 26f, false, immediate);

        public void SetMarketView(bool immediate = false) =>
            SetPreset(new Vector3(0f, 1.4f, -3.5f), 16.5f, 28f, -18f, false, immediate);

        public void SetTavernView(bool immediate = false) =>
            SetPreset(new Vector3(11.5f, 2.0f, 5.5f), 15.5f, 24f, -28f, false, immediate);

        public void SetFollowMerchant(bool immediate = false)
        {
            Vector3 f = followTarget != null ? followTarget.position + Vector3.up * 1.4f : Vector3.zero;
            SetPreset(f, 11.5f, 24f, 22f, true, immediate);
        }

        private void ApplyCameraImmediate()
        {
            Quaternion rot = Quaternion.Euler(pitchDegrees, yawDegrees, 0f);
            Vector3 offset = rot * new Vector3(0f, 0f, -distance);
            transform.position = focusPoint + offset;
            transform.LookAt(focusPoint);
        }
    }
}
