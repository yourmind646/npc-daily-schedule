using UnityEngine;
using UnityEngine.UI;
using GameAI.AI;
using GameAI.World;

namespace GameAI.UI
{
    /// <summary>
    /// Компактный мировой бейдж над головой NPC: имя, текущее состояние FSM и цветовой маркер.
    /// Всегда повёрнут к камере (billboard), чтобы игрок и преподаватель сразу видели распорядок.
    /// </summary>
    public sealed class NpcWorldBadge : MonoBehaviour
    {
        public NpcScheduleAgent targetAgent;
        public Vector3 worldOffset = new Vector3(0f, 2.72f, 0f);
        public Font uiFont;

        [SerializeField] private Canvas _canvas;
        [SerializeField] private Image _dotImage;
        [SerializeField] private Text _nameText;
        [SerializeField] private Text _stateText;
        private Camera _cam;

        public void Build(NpcScheduleAgent agent, Font font)
        {
            targetAgent = agent;
            uiFont = font;

            var canvasGo = new GameObject("BadgeCanvas");
            canvasGo.transform.SetParent(transform, false);
            canvasGo.transform.localPosition = worldOffset;
            canvasGo.transform.localScale = Vector3.one * 0.0076f;

            _canvas = canvasGo.AddComponent<Canvas>();
            _canvas.renderMode = RenderMode.WorldSpace;
            var rect = _canvas.GetComponent<RectTransform>();
            rect.sizeDelta = new Vector2(300f, 82f);

            // Тёмная подложка в цветах палитры
            var bgGo = new GameObject("Bg");
            bgGo.transform.SetParent(canvasGo.transform, false);
            var bgImg = bgGo.AddComponent<Image>();
            bgImg.color = VillagePalette.UiPanelBg;
            var outline = bgGo.AddComponent<Outline>();
            outline.effectColor = VillagePalette.UiPanelBorder;
            outline.effectDistance = new Vector2(2f, -2f);
            var bgRect = bgGo.GetComponent<RectTransform>();
            bgRect.anchorMin = Vector2.zero;
            bgRect.anchorMax = Vector2.one;
            bgRect.offsetMin = Vector2.zero;
            bgRect.offsetMax = Vector2.zero;

            // Цветная вертикальная полоска слева (цвет текущего состояния)
            var dotGo = new GameObject("AccentBar");
            dotGo.transform.SetParent(bgGo.transform, false);
            _dotImage = dotGo.AddComponent<Image>();
            _dotImage.color = VillagePalette.UiAccentGold;
            var dotRect = dotGo.GetComponent<RectTransform>();
            dotRect.anchorMin = new Vector2(0f, 0f);
            dotRect.anchorMax = new Vector2(0f, 1f);
            dotRect.pivot = new Vector2(0f, 0.5f);
            dotRect.sizeDelta = new Vector2(12f, 0f);

            // Имя персонажа
            _nameText = CreateLabel(bgGo.transform, "Name", 24, FontStyle.Bold, VillagePalette.UiTextPrimary,
                new Vector2(22f, -6f), new Vector2(268f, 34f));

            // Текущее состояние
            _stateText = CreateLabel(bgGo.transform, "State", 20, FontStyle.Bold, VillagePalette.UiAccentGold,
                new Vector2(22f, -42f), new Vector2(268f, 32f));
        }

        private void EnsureRefs()
        {
            if (targetAgent == null) targetAgent = GetComponent<NpcScheduleAgent>();
            if (_canvas == null) _canvas = GetComponentInChildren<Canvas>(true);
            if (_canvas != null && _nameText == null)
            {
                var texts = _canvas.GetComponentsInChildren<Text>(true);
                foreach (var t in texts)
                {
                    if (t.name == "Name") _nameText = t;
                    else if (t.name == "State") _stateText = t;
                }
                var imgs = _canvas.GetComponentsInChildren<Image>(true);
                foreach (var im in imgs)
                {
                    if (im.name == "AccentBar") _dotImage = im;
                }
            }
        }

        private Text CreateLabel(Transform parent, string objName, int size, FontStyle style, Color color, Vector2 pos, Vector2 sizeDelta)
        {
            var go = new GameObject(objName);
            go.transform.SetParent(parent, false);
            var txt = go.AddComponent<Text>();
            txt.font = uiFont != null ? uiFont : Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            txt.fontSize = size;
            txt.fontStyle = style;
            txt.color = color;
            txt.alignment = TextAnchor.MiddleLeft;
            txt.horizontalOverflow = HorizontalWrapMode.Overflow;

            var r = txt.GetComponent<RectTransform>();
            r.anchorMin = new Vector2(0f, 1f);
            r.anchorMax = new Vector2(0f, 1f);
            r.pivot = new Vector2(0f, 1f);
            r.anchoredPosition = pos;
            r.sizeDelta = sizeDelta;
            return txt;
        }

        private void LateUpdate()
        {
            EnsureRefs();
            if (targetAgent == null || _canvas == null) return;
            if (_cam == null) _cam = Camera.main;

            if (_cam != null)
            {
                _canvas.worldCamera = _cam;
                _canvas.transform.rotation = Quaternion.LookRotation(
                    _canvas.transform.position - _cam.transform.position,
                    Vector3.up);
            }

            NpcState st = targetAgent.CurrentState;
            Color accent = VillagePalette.GetStateAccent(st);
            if (_dotImage != null) _dotImage.color = accent;
            if (_nameText != null) _nameText.text = targetAgent.DisplayName;
            if (_stateText != null)
            {
                string extra = targetAgent.IsSleepingHidden ? " (Zzz)" : "";
                _stateText.text = NpcStateLabels.ToRussian(st) + extra;
                _stateText.color = accent;
            }
        }

        public void SetVisible(bool visible)
        {
            if (_canvas != null) _canvas.gameObject.SetActive(visible);
        }
    }
}
