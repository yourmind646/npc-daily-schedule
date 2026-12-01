using System;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using Unity.AI.Navigation;
using GameAI.AI;
using GameAI.World;
using GameAI.UI;
using GameAI.CameraRig;

namespace GameAI.Editor
{
    /// <summary>
    /// Автоматический валидатор сцены (NavMesh, Art Bible, URP Volume) и генератор
    /// контрольных скриншотов 1920x1080 для визуальной проверки качества и вставки в записку.
    /// </summary>
    public static class VillageVerifierAndExporter
    {
        private const string ScenePath = "Assets/_Project/Scenes/VillageDemo.unity";

        [MenuItem("GameAI/Build, Validate & Capture Screenshots")]
        public static void BuildValidateAndCapture()
        {
            VillageSceneBuilder.BuildAll();
            ValidateScene();
            CaptureShowcaseScreenshots();
        }

        [MenuItem("GameAI/Validate Scene Only")]
        public static void ValidateScene()
        {
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);

            // 1. Проверка NavMeshSurface
            var surface = UnityEngine.Object.FindFirstObjectByType<NavMeshSurface>();
            if (surface == null || surface.navMeshData == null)
                throw new Exception("[Validate] NavMeshSurface missing or navMeshData is null!");

            // 2. Проверка достижимости всех точек интереса и всех маршрутов расписаний
            var registry = UnityEngine.Object.FindFirstObjectByType<LocationRegistry>();
            registry.Refresh();
            var points = registry.AllPoints;
            if (points.Count < 10)
                throw new Exception($"[Validate] Expected >= 10 LocationPoints, found {points.Count}");

            foreach (var kv in points)
            {
                if (!NavMesh.SamplePosition(kv.Value.transform.position, out _, 2.5f, NavMesh.AllAreas))
                    throw new Exception($"[Validate] Location '{kv.Key}' is not reachable on NavMesh!");
            }

            var agents = UnityEngine.Object.FindObjectsByType<NpcScheduleAgent>(FindObjectsSortMode.None);
            int checkedPaths = 0;
            foreach (var a in agents)
            {
                var entries = a.schedule.Entries;
                for (int i = 0; i < entries.Count; i++)
                {
                    var fromId = entries[i].LocationId;
                    var toId = entries[(i + 1) % entries.Count].LocationId;
                    if (fromId == toId) continue;

                    registry.TryGetLocation(fromId, out var fromPt);
                    registry.TryGetLocation(toId, out var toPt);
                    NavMesh.SamplePosition(fromPt.transform.position, out var h1, 2.5f, NavMesh.AllAreas);
                    NavMesh.SamplePosition(toPt.transform.position, out var h2, 2.5f, NavMesh.AllAreas);

                    var path = new NavMeshPath();
                    bool ok = NavMesh.CalculatePath(h1.position, h2.position, NavMesh.AllAreas, path);
                    if (!ok || path.status != NavMeshPathStatus.PathComplete)
                        throw new Exception($"[Validate] Incomplete NavMesh path {fromId} -> {toId} for {a.DisplayName} (status={path.status})");
                    checkedPaths++;
                }
            }

            // 3. Проверка Art Bible: ни одного Default-Material, активный URP Post-Processing
            var renderers = UnityEngine.Object.FindObjectsByType<Renderer>(FindObjectsSortMode.None);
            foreach (var r in renderers)
            {
                foreach (var m in r.sharedMaterials)
                {
                    if (m == null || m.name.Contains("Default-Material"))
                        throw new Exception($"[Validate] Renderer '{r.name}' still uses Default-Material!");
                }
            }

            var cam = Camera.main;
            var urpCam = cam != null ? cam.GetComponent<UniversalAdditionalCameraData>() : null;
            if (urpCam == null || !urpCam.renderPostProcessing)
                throw new Exception("[Validate] Main Camera missing URP renderPostProcessing=true!");

            var vol = UnityEngine.Object.FindFirstObjectByType<Volume>();
            if (vol == null || vol.sharedProfile == null || vol.sharedProfile.components.Count < 4)
                throw new Exception("[Validate] Global URP Volume missing expected 4 overrides!");

            Debug.Log($"[Validate] ALL CHECKS PASSED! Locations={points.Count}, VerifiedNavPaths={checkedPaths}, Renderers={renderers.Length}, Agents={agents.Length}");
        }

        [MenuItem("GameAI/Capture Showcase Screenshots")]
        public static void CaptureShowcaseScreenshots()
        {
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);

            string repoRoot = Path.GetFullPath(Path.Combine(Application.dataPath, "..", ".."));
            string docsImgDir = Path.Combine(repoRoot, "docs", "img");
            string capturesDir = Path.Combine(Application.dataPath, "Captures");
            Directory.CreateDirectory(docsImgDir);
            Directory.CreateDirectory(capturesDir);

            var cam = Camera.main;
            var camCtrl = cam.GetComponent<VillageCameraController>();
            var clock = UnityEngine.Object.FindFirstObjectByType<GameClock>();
            var lighting = UnityEngine.Object.FindFirstObjectByType<DayNightLighting>();
            var registry = UnityEngine.Object.FindFirstObjectByType<LocationRegistry>();
            var hud = UnityEngine.Object.FindFirstObjectByType<VillageHudController>();
            var agents = UnityEngine.Object.FindObjectsByType<NpcScheduleAgent>(FindObjectsSortMode.None);

            clock.EnsureInitialized();
            registry.Refresh();

            // Сортируем агентов и инициализируем FSM/HUD в EditMode для точного рендера
            foreach (var a in agents)
            {
                // Гарантируем, что FSM создан
                if (a.Fsm == null)
                {
                    var awake = typeof(NpcScheduleAgent).GetMethod("Awake",
                        System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
                    awake?.Invoke(a, null);
                }
            }
            hud.agents = new System.Collections.Generic.List<NpcScheduleAgent>(agents);
            hud.agents.Sort((x, y) => x.NpcId == "merchant_boris" ? -1 : (y.NpcId == "merchant_boris" ? 1 : string.CompareOrdinal(x.NpcId, y.NpcId)));
            hud.EnsureBuilt();

            // Прогревочный рендер (чтобы URP скомпилировал шейдеры перед первым кадром)
            RenderCameraToPng(cam, Path.Combine(capturesDir, "_warmup.png"), 1280, 720);

            // 1. 08:30 — Утро, общий вид деревни, лавка Бориса открыта
            SetMoment(clock, lighting, hud, agents, 8.5f, false);
            camCtrl.SetOverview(immediate: true);
            UpdateBadgesForCamera(cam);
            RenderCameraToPng(cam, Path.Combine(docsImgDir, "scene_01_morning_overview.png"), 1920, 1080);

            // 2. 09:30 — Крупный план Торговца Бориса у открытой лавки
            SetMoment(clock, lighting, hud, agents, 9.5f, false);
            camCtrl.SetShopView(immediate: true);
            UpdateBadgesForCamera(cam);
            RenderCameraToPng(cam, Path.Combine(docsImgDir, "scene_02_shop_closeup.png"), 1920, 1080);

            // 3. 12:45 — Полдень, рыночная площадь (Борис и Анна на рынке, Иван патрулирует)
            SetMoment(clock, lighting, hud, agents, 12.75f, false);
            camCtrl.SetMarketView(immediate: true);
            UpdateBadgesForCamera(cam);
            RenderCameraToPng(cam, Path.Combine(docsImgDir, "scene_03_noon_market.png"), 1920, 1080);

            // 4. 19:30 — Закат у таверны, зажжены уличные фонари и окна, лавка закрыта
            SetMoment(clock, lighting, hud, agents, 19.5f, false);
            camCtrl.SetTavernView(immediate: true);
            UpdateBadgesForCamera(cam);
            RenderCameraToPng(cam, Path.Combine(docsImgDir, "scene_04_sunset_tavern.png"), 1920, 1080);

            // 5. 23:00 — Ночь, общий вид деревни (фонари с Bloom, жители спят, стражник у ворот)
            SetMoment(clock, lighting, hud, agents, 23.0f, false);
            camCtrl.SetOverview(immediate: true);
            UpdateBadgesForCamera(cam);
            RenderCameraToPng(cam, Path.Combine(docsImgDir, "scene_05_night_village.png"), 1920, 1080);

            // 6. 12:45 — Baseline 24/7 (для наглядного сравнения в отчёте)
            SetMoment(clock, lighting, hud, agents, 12.75f, true);
            camCtrl.SetOverview(immediate: true);
            UpdateBadgesForCamera(cam);
            RenderCameraToPng(cam, Path.Combine(docsImgDir, "scene_06_baseline_static.png"), 1920, 1080);

            // Возвращаем сцену в исходное состояние без сохранения временного HUD Canvas
            EditorSceneManager.OpenScene(ScenePath, OpenSceneMode.Single);
            Debug.Log($"[Capture] Saved 6 showcase screenshots to {docsImgDir}");
        }

        private static void SetMoment(
            GameClock clock, DayNightLighting lighting, VillageHudController hud,
            NpcScheduleAgent[] agents, float hour, bool baseline)
        {
            clock.SetHour(hour);
            foreach (var a in agents)
            {
                a.baselineStaticMode = baseline;
                if (baseline)
                {
                    a.SetBaselineMode(true);
                }
                else
                {
                    a.SnapToCurrentSchedulePosition();
                }
            }
            lighting.ApplyForHour(hour);
            hud.SetBaselineVisualState(baseline);
            hud.RefreshUi();
            Canvas.ForceUpdateCanvases();
        }

        private static void UpdateBadgesForCamera(Camera cam)
        {
            var badges = UnityEngine.Object.FindObjectsByType<NpcWorldBadge>(FindObjectsSortMode.None);
            var lateUpdate = typeof(NpcWorldBadge).GetMethod("LateUpdate",
                System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
            foreach (var b in badges)
            {
                lateUpdate?.Invoke(b, null);
                var canvas = b.GetComponentInChildren<Canvas>();
                if (canvas != null)
                {
                    canvas.transform.rotation = Quaternion.LookRotation(
                        canvas.transform.position - cam.transform.position, Vector3.up);
                }
            }
            Canvas.ForceUpdateCanvases();
        }

        public static void RenderCameraToPng(Camera cam, string filePath, int width, int height)
        {
            // Важно: sRGB RenderTexture + корректное линейно-sRGB преобразование при записи в PNG,
            // чтобы цвета в Linear Color Space (URP) не выглядели затемнёнными!
            var desc = new RenderTextureDescriptor(width, height, RenderTextureFormat.ARGB32, 24)
            {
                sRGB = true,
                msaaSamples = 4
            };
            var rt = new RenderTexture(desc);
            rt.Create();

            var prevTarget = cam.targetTexture;
            var prevActive = RenderTexture.active;

            cam.targetTexture = rt;
            cam.Render();

            RenderTexture.active = rt;
            var tex = new Texture2D(width, height, TextureFormat.RGB24, false, false);
            tex.ReadPixels(new Rect(0, 0, width, height), 0, 0);
            tex.Apply();

            File.WriteAllBytes(filePath, tex.EncodeToPNG());

            cam.targetTexture = prevTarget;
            RenderTexture.active = prevActive;
            rt.Release();
            UnityEngine.Object.DestroyImmediate(rt);
            UnityEngine.Object.DestroyImmediate(tex);
        }
    }
}
