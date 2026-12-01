using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem.UI;
using GameAI.AI;
using GameAI.World;
using GameAI.CameraRig;

namespace GameAI.UI
{
    /// <summary>
    /// Игровой интерфейс (HUD) в единой палитре деревни (uGUI на ScreenSpaceCamera, чтобы корректно
    /// рендериться и в живой игре, и при захвате скриншотов/видео).
    /// </summary>
    public sealed class VillageHudController : MonoBehaviour
    {
        public GameClock clock;
        public DayNightLighting lighting;
        public VillageCameraController cameraController;
        public List<NpcScheduleAgent> agents = new();
        public Font regularFont;
        public Font boldFont;

        private Text _clockText;
        private Text _phaseText;
        private Text _shopStatusText;
        private Text _modeButtonText;
        private Image _modeButtonImage;
        private readonly List<Text> _npcRowTexts = new();
        private readonly List<Image> _npcRowDots = new();
        private RectTransform _timelineMarker;
        private bool _baselineActive;
        private bool _badgesVisible = true;
        private bool _built;

        private void Start()
        {
            if (clock == null) clock = FindFirstObjectByType<GameClock>();
            if (lighting == null) lighting = FindFirstObjectByType<DayNightLighting>();
            if (cameraController == null) cameraController = FindFirstObjectByType<VillageCameraController>();
            if (agents.Count == 0) agents.AddRange(FindObjectsByType<NpcScheduleAgent>(FindObjectsSortMode.None));

            // Сортируем так, чтобы Торговец Борис всегда был первым в списке
            agents.Sort((a, b) =>
            {
                if (a.NpcId == "merchant_boris") return -1;
                if (b.NpcId == "merchant_boris") return 1;
                return string.CompareOrdinal(a.NpcId, b.NpcId);
            });

            EnsureBuilt();
            RefreshUi();
        }

        private void Update()
        {
            if (!_built) return;
            RefreshUi();
        }

        public void EnsureBuilt()
        {
            if (_built) return;
            _built = true;

            if (regularFont == null) regularFont = Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            if (boldFont == null) boldFont = regularFont;

            // EventSystem под новый Input System
            if (FindFirstObjectByType<EventSystem>() == null)
            {
                var esGo = new GameObject("EventSystem");
                esGo.AddComponent<EventSystem>();
                esGo.AddComponent<InputSystemUIInputModule>();
            }

            // Canvas в режиме ScreenSpaceCamera (надёжно попадает в Camera.Render и скриншоты!)
            var canvasGo = new GameObject("VillageHUD_Canvas");
            canvasGo.transform.SetParent(transform, false);
            var canvas = canvasGo.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceCamera;
            canvas.worldCamera = Camera.main;
            canvas.planeDistance = 1.0f;

            var scaler = canvasGo.AddComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 1080f);
            scaler.matchWidthOrHeight = 0.5f;
            canvasGo.AddComponent<GraphicRaycaster>();

            BuildTopLeftClockPanel(canvasGo.transform);
            BuildTopRightControlsPanel(canvasGo.transform);
            BuildBottomLeftNpcPanel(canvasGo.transform);
        }

        private void BuildTopLeftClockPanel(Transform root)
        {
            var panel = CreatePanel(root, "ClockPanel", new Vector2(0f, 1f), new Vector2(0f, 1f),
                new Vector2(22f, -22f), new Vector2(460f, 168f));

            _clockText = CreateText(panel.transform, "ClockText", "День 1  ·  08:00", 30, true,
                VillagePalette.UiTextPrimary, new Vector2(18f, -12f), new Vector2(310f, 38f));

            _phaseText = CreateText(panel.transform, "PhaseText", "Утро", 22, true,
                VillagePalette.UiAccentGold, new Vector2(330f, -16f), new Vector2(115f, 32f), TextAnchor.MiddleRight);

            _shopStatusText = CreateText(panel.transform, "ShopStatus", "Лавка Бориса: ОТКРЫТА", 18, false,
                VillagePalette.UiAccentGreen, new Vector2(18f, -52f), new Vector2(420f, 26f));

            // Кнопки скорости времени
            CreateButton(panel.transform, "Пауза", new Vector2(18f, -86f), new Vector2(78f, 32f), () => clock?.SetMultiplier(0f));
            CreateButton(panel.transform, "1×",    new Vector2(102f, -86f), new Vector2(58f, 32f), () => clock?.SetMultiplier(1f));
            CreateButton(panel.transform, "15×",   new Vector2(166f, -86f), new Vector2(64f, 32f), () => clock?.SetMultiplier(15f));
            CreateButton(panel.transform, "60×",   new Vector2(236f, -86f), new Vector2(64f, 32f), () => clock?.SetMultiplier(60f));
            CreateButton(panel.transform, "120×",  new Vector2(306f, -86f), new Vector2(74f, 32f), () => clock?.SetMultiplier(120f));

            // Быстрые переходы по ключевым часам дня
            CreateButton(panel.transform, "06:15", new Vector2(18f, -126f), new Vector2(80f, 30f), () => JumpToHour(6.25f));
            CreateButton(panel.transform, "09:00", new Vector2(104f, -126f), new Vector2(80f, 30f), () => JumpToHour(9.0f));
            CreateButton(panel.transform, "12:45", new Vector2(190f, -126f), new Vector2(80f, 30f), () => JumpToHour(12.75f));
            CreateButton(panel.transform, "19:30", new Vector2(276f, -126f), new Vector2(80f, 30f), () => JumpToHour(19.5f));
            CreateButton(panel.transform, "23:00", new Vector2(362f, -126f), new Vector2(80f, 30f), () => JumpToHour(23.0f));
        }

        private void BuildTopRightControlsPanel(Transform root)
        {
            var panel = CreatePanel(root, "ControlsPanel", new Vector2(1f, 1f), new Vector2(1f, 1f),
                new Vector2(-22f, -22f), new Vector2(410f, 134f));

            CreateText(panel.transform, "CamTitle", "Камера и режим симуляции", 18, true,
                VillagePalette.UiTextMuted, new Vector2(16f, -10f), new Vector2(380f, 26f));

            // Кнопка переключения AI vs Baseline
            var (btnImg, btnTxt) = CreateButton(panel.transform, "Режим: ИИ-распорядок (Proposed)",
                new Vector2(16f, -42f), new Vector2(268f, 36f), ToggleBaselineMode);
            _modeButtonImage = btnImg;
            _modeButtonText = btnTxt;
            _modeButtonImage.color = VillagePalette.UiButtonActive;

            CreateButton(panel.transform, "Бейджи", new Vector2(292f, -42f), new Vector2(102f, 36f), ToggleBadges);

            // Пресеты камеры
            CreateButton(panel.transform, "Обзор",   new Vector2(16f, -88f), new Vector2(88f, 32f), () => cameraController?.SetOverview());
            CreateButton(panel.transform, "Лавка",   new Vector2(110f, -88f), new Vector2(88f, 32f), () => cameraController?.SetShopView());
            CreateButton(panel.transform, "Рынок",   new Vector2(204f, -88f), new Vector2(88f, 32f), () => cameraController?.SetMarketView());
            CreateButton(panel.transform, "Борис",   new Vector2(298f, -88f), new Vector2(96f, 32f), () => cameraController?.SetFollowMerchant());
        }

        private void BuildBottomLeftNpcPanel(Transform root)
        {
            int count = Mathf.Max(1, agents.Count);
            float height = 98f + count * 38f;
            var panel = CreatePanel(root, "NpcStatusPanel", new Vector2(0f, 0f), new Vector2(0f, 0f),
                new Vector2(22f, 22f), new Vector2(560f, height));

            CreateText(panel.transform, "Title", "Жители деревни — распорядок дня (FSM + NavMesh)", 19, true,
                VillagePalette.UiAccentGold, new Vector2(16f, -10f), new Vector2(528f, 28f));

            // Полоса суточной шкалы 00:00 — 24:00
            var barGo = new GameObject("TimelineBar");
            barGo.transform.SetParent(panel.transform, false);
            var barImg = barGo.AddComponent<Image>();
            barImg.color = VillagePalette.UiButtonBg;
            var barRect = barGo.GetComponent<RectTransform>();
            barRect.anchorMin = new Vector2(0f, 1f);
            barRect.anchorMax = new Vector2(0f, 1f);
            barRect.pivot = new Vector2(0f, 1f);
            barRect.anchoredPosition = new Vector2(16f, -44f);
            barRect.sizeDelta = new Vector2(528f, 14f);

            // Цветные сегменты расписания Бориса на шкале
            AddTimelineSegment(barGo.transform, 0f, 6f, VillagePalette.GetStateAccent(NpcState.Sleeping));
            AddTimelineSegment(barGo.transform, 6f, 8f, VillagePalette.GetStateAccent(NpcState.OpeningShop));
            AddTimelineSegment(barGo.transform, 8f, 12f, VillagePalette.GetStateAccent(NpcState.WorkingAtShop));
            AddTimelineSegment(barGo.transform, 12f, 14f, VillagePalette.GetStateAccent(NpcState.ShoppingAtMarket));
            AddTimelineSegment(barGo.transform, 14f, 18f, VillagePalette.GetStateAccent(NpcState.WorkingAtShop));
            AddTimelineSegment(barGo.transform, 18f, 19f, VillagePalette.GetStateAccent(NpcState.ClosingShop));
            AddTimelineSegment(barGo.transform, 19f, 21.5f, VillagePalette.GetStateAccent(NpcState.RestingAtTavern));
            AddTimelineSegment(barGo.transform, 21.5f, 24f, VillagePalette.GetStateAccent(NpcState.Sleeping));

            // Бегунок текущего часа
            var markerGo = new GameObject("TimeMarker");
            markerGo.transform.SetParent(barGo.transform, false);
            var markerImg = markerGo.AddComponent<Image>();
            markerImg.color = VillagePalette.UiTextPrimary;
            _timelineMarker = markerGo.GetComponent<RectTransform>();
            _timelineMarker.anchorMin = new Vector2(0f, 0.5f);
            _timelineMarker.anchorMax = new Vector2(0f, 0.5f);
            _timelineMarker.sizeDelta = new Vector2(5f, 22f);

            CreateText(panel.transform, "ScaleTicks", "00:00      06:00       12:00       18:00      24:00", 14, false,
                VillagePalette.UiTextMuted, new Vector2(16f, -62f), new Vector2(528f, 20f));

            _npcRowTexts.Clear();
            _npcRowDots.Clear();
            for (int i = 0; i < agents.Count; i++)
            {
                float y = -88f - i * 38f;
                var dotGo = new GameObject($"Dot_{i}");
                dotGo.transform.SetParent(panel.transform, false);
                var dotImg = dotGo.AddComponent<Image>();
                dotImg.color = VillagePalette.UiAccentGold;
                var dr = dotGo.GetComponent<RectTransform>();
                dr.anchorMin = new Vector2(0f, 1f);
                dr.anchorMax = new Vector2(0f, 1f);
                dr.pivot = new Vector2(0f, 1f);
                dr.anchoredPosition = new Vector2(18f, y - 6f);
                dr.sizeDelta = new Vector2(14f, 14f);
                _npcRowDots.Add(dotImg);

                var rowTxt = CreateText(panel.transform, $"Row_{i}", "", 18, false,
                    VillagePalette.UiTextPrimary, new Vector2(40f, y), new Vector2(506f, 28f));
                _npcRowTexts.Add(rowTxt);
            }
        }

        private void AddTimelineSegment(Transform bar, float startHour, float endHour, Color col)
        {
            var seg = new GameObject($"Seg_{startHour}_{endHour}");
            seg.transform.SetParent(bar, false);
            var img = seg.AddComponent<Image>();
            img.color = col;
            var r = seg.GetComponent<RectTransform>();
            r.anchorMin = new Vector2(startHour / 24f, 0f);
            r.anchorMax = new Vector2(endHour / 24f, 1f);
            r.offsetMin = Vector2.zero;
            r.offsetMax = Vector2.zero;
        }

        private GameObject CreatePanel(Transform parent, string objName, Vector2 anchor, Vector2 pivot, Vector2 pos, Vector2 size)
        {
            var go = new GameObject(objName);
            go.transform.SetParent(parent, false);
            var img = go.AddComponent<Image>();
            img.color = VillagePalette.UiPanelBg;

            var outline = go.AddComponent<Outline>();
            outline.effectColor = VillagePalette.UiPanelBorder;
            outline.effectDistance = new Vector2(2f, -2f);

            var r = go.GetComponent<RectTransform>();
            r.anchorMin = anchor;
            r.anchorMax = anchor;
            r.pivot = pivot;
            r.anchoredPosition = pos;
            r.sizeDelta = size;
            return go;
        }

        private Text CreateText(
            Transform parent, string objName, string content, int fontSize, bool bold, Color color,
            Vector2 pos, Vector2 size, TextAnchor align = TextAnchor.MiddleLeft)
        {
            var go = new GameObject(objName);
            go.transform.SetParent(parent, false);
            var t = go.AddComponent<Text>();
            t.font = bold ? boldFont : regularFont;
            t.text = content;
            t.fontSize = fontSize;
            t.fontStyle = bold ? FontStyle.Bold : FontStyle.Normal;
            t.color = color;
            t.alignment = align;
            t.horizontalOverflow = HorizontalWrapMode.Overflow;

            var r = t.GetComponent<RectTransform>();
            r.anchorMin = new Vector2(0f, 1f);
            r.anchorMax = new Vector2(0f, 1f);
            r.pivot = new Vector2(0f, 1f);
            r.anchoredPosition = pos;
            r.sizeDelta = size;
            return t;
        }

        private (Image, Text) CreateButton(Transform parent, string label, Vector2 pos, Vector2 size, UnityEngine.Events.UnityAction onClick)
        {
            var go = new GameObject("Btn_" + label);
            go.transform.SetParent(parent, false);
            var img = go.AddComponent<Image>();
            img.color = VillagePalette.UiButtonBg;
            var btn = go.AddComponent<Button>();
            btn.targetGraphic = img;
            btn.onClick.AddListener(onClick);

            var r = go.GetComponent<RectTransform>();
            r.anchorMin = new Vector2(0f, 1f);
            r.anchorMax = new Vector2(0f, 1f);
            r.pivot = new Vector2(0f, 1f);
            r.anchoredPosition = pos;
            r.sizeDelta = size;

            var txtGo = new GameObject("Label");
            txtGo.transform.SetParent(go.transform, false);
            var t = txtGo.AddComponent<Text>();
            t.font = boldFont;
            t.text = label;
            t.fontSize = 15;
            t.color = VillagePalette.UiTextPrimary;
            t.alignment = TextAnchor.MiddleCenter;
            var tr = t.GetComponent<RectTransform>();
            tr.anchorMin = Vector2.zero;
            tr.anchorMax = Vector2.one;
            tr.offsetMin = Vector2.zero;
            tr.offsetMax = Vector2.zero;

            return (img, t);
        }

        private void JumpToHour(float hour)
        {
            if (clock == null) return;
            clock.SetHour(hour);
            foreach (var a in agents)
                a?.SnapToCurrentSchedulePosition();
            lighting?.ApplyForHour(hour);
            RefreshUi();
        }

        public void ToggleBaselineMode()
        {
            SetBaselineVisualState(!_baselineActive);
            foreach (var a in agents)
                a?.SetBaselineMode(_baselineActive);
        }

        public void SetBaselineVisualState(bool baseline)
        {
            _baselineActive = baseline;
            if (_modeButtonText != null)
                _modeButtonText.text = _baselineActive
                    ? "Режим: Baseline 24/7 (Статичный)"
                    : "Режим: ИИ-распорядок (Proposed)";

            if (_modeButtonImage != null)
                _modeButtonImage.color = _baselineActive ? VillagePalette.StoneDark : VillagePalette.UiButtonActive;
        }

        private void ToggleBadges()
        {
            _badgesVisible = !_badgesVisible;
            var badges = FindObjectsByType<NpcWorldBadge>(FindObjectsSortMode.None);
            foreach (var b in badges)
                b.SetVisible(_badgesVisible);
        }

        public void RefreshUi()
        {
            if (clock == null || clock.Model == null) return;

            if (_clockText != null)
                _clockText.text = $"День {clock.CurrentDay}  ·  {clock.Model.GetFormattedTime()}";

            if (_phaseText != null)
                _phaseText.text = clock.Model.GetTimeOfDayLabel();

            if (_shopStatusText != null && lighting != null)
            {
                bool open = lighting.IsShopOpen;
                _shopStatusText.text = open
                    ? "Лавка Бориса: ОТКРЫТА  ·  Торговля идёт"
                    : "Лавка Бориса: ЗАКРЫТА";
                _shopStatusText.color = open ? VillagePalette.UiAccentGreen : VillagePalette.UiTextMuted;
            }

            if (_timelineMarker != null)
            {
                float x = (clock.CurrentHour / 24f) * 528f;
                _timelineMarker.anchoredPosition = new Vector2(x, 0f);
            }

            for (int i = 0; i < agents.Count && i < _npcRowTexts.Count; i++)
            {
                var a = agents[i];
                if (a == null) continue;
                var st = a.CurrentState;
                _npcRowDots[i].color = VillagePalette.GetStateAccent(st);
                string slot = a.CurrentEntry != null ? a.CurrentEntry.FormatRange() : "—";
                _npcRowTexts[i].text = $"{a.DisplayName}: {NpcStateLabels.ToRussian(st)}  ({slot}, действий: {a.CompletedActionsToday})";
            }
        }
    }
}
