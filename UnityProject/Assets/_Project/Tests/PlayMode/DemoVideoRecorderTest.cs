using System.Collections;
using System.IO;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;
using GameAI.AI;
using GameAI.World;
using GameAI.UI;
using GameAI.CameraRig;

namespace GameAI.Tests.PlayMode
{
    /// <summary>
    /// Детерминированная покадровая запись 62-секундного демо-ролика (1280x720, 30 FPS)
    /// полного 24-часового цикла деревни + сравнение с Baseline 24/7.
    /// Помечен [Explicit], чтобы не замедлять обычные прогоны Test Runner.
    /// </summary>
    public class DemoVideoRecorderTest
    {
        [UnityTest]
        [Explicit("Запускается отдельно через -testFilter RecordFullDayDemoVideo")]
        public IEnumerator RecordFullDayDemoVideo()
        {
            const int width = 1280;
            const int height = 720;
            const int fps = 30;
            string framesDir = "/tmp/village_demo_frames";

            if (Directory.Exists(framesDir)) Directory.Delete(framesDir, true);
            Directory.CreateDirectory(framesDir);

            yield return SceneManager.LoadSceneAsync("VillageDemo", LoadSceneMode.Single);
            yield return null;

            var cam = Camera.main;
            var camCtrl = cam.GetComponent<VillageCameraController>();
            var clock = Object.FindFirstObjectByType<GameClock>();
            var lighting = Object.FindFirstObjectByType<DayNightLighting>();
            var hud = Object.FindFirstObjectByType<VillageHudController>();
            var agents = Object.FindObjectsByType<NpcScheduleAgent>(FindObjectsSortMode.None);

            // Детерминированный 30 FPS захват (без лагов и пропусков кадров!)
            Time.captureFramerate = fps;
            Time.timeScale = 1f;

            // 1 игровой день = 48 реальных секунд (1 игровой час = 2 реальные сек; скорость ходьбы адаптируется)
            clock.realSecondsPerGameDay = 48f;
            clock.SetMultiplier(2.2f); // чуть ускоряем шаг NavMesh, но часы двигаем с multiplier=1 ниже:
            clock.timeMultiplier = 1.0f;
            clock.SetHour(5.5f);

            foreach (var a in agents)
            {
                a.SetBaselineMode(false);
                a.ResetMetrics();
                a.SnapToCurrentSchedulePosition();
                // При 48 сек/день (2 сек/час) скорость 5.8 м/с даёт плавный и реалистичный проход по дорогам
                a.NavAgent.speed = 5.8f;
                a.NavAgent.acceleration = 22f;
            }
            hud.SetBaselineVisualState(false);
            camCtrl.SetOverview(immediate: true);

            // Готовим sRGB RenderTexture (как в скриншотах, чтобы цвета и HUD были идеально яркими)
            var desc = new RenderTextureDescriptor(width, height, RenderTextureFormat.ARGB32, 24)
            {
                sRGB = true,
                msaaSamples = 2
            };
            var rt = new RenderTexture(desc);
            rt.Create();
            var tex = new Texture2D(width, height, TextureFormat.RGB24, false, false);

            // Прогревочные кадры
            for (int w = 0; w < 5; w++) yield return null;

            int frameIdx = 0;

            void CaptureFrame()
            {
                var prevTarget = cam.targetTexture;
                var prevActive = RenderTexture.active;
                cam.targetTexture = rt;
                cam.Render();
                RenderTexture.active = rt;
                tex.ReadPixels(new Rect(0, 0, width, height), 0, 0);
                tex.Apply();
                cam.targetTexture = prevTarget;
                RenderTexture.active = prevActive;

                string path = Path.Combine(framesDir, $"frame_{frameIdx:D5}.jpg");
                File.WriteAllBytes(path, tex.EncodeToJPG(92));
                frameIdx++;
            }

            // Часть 1: Полный суточный цикл ИИ-распорядка (05:30 -> 05:30 следующего дня = 48 сек = 1440 кадров)
            int proposedFrames = 48 * fps;
            for (int f = 0; f < proposedFrames; f++)
            {
                // Поддерживаем плавную скорость NPC под 48-секундный день
                foreach (var a in agents)
                {
                    if (a.NavAgent != null) a.NavAgent.speed = 5.8f;
                }

                float h = clock.CurrentHour;
                // Режиссура камеры по сюжету дня
                if (h >= 5.5f && h < 8.2f)       camCtrl.SetOverview();
                else if (h >= 8.2f && h < 11.5f) camCtrl.SetShopView();
                else if (h >= 11.5f && h < 14.5f) camCtrl.SetMarketView();
                else if (h >= 14.5f && h < 18.6f) camCtrl.SetOverview();
                else if (h >= 18.6f && h < 21.4f) camCtrl.SetTavernView();
                else                              camCtrl.SetOverview();

                yield return null;
                CaptureFrame();
            }

            // Часть 2: 10 секунд контраста — Baseline 24/7 (статичные NPC в полдень 12:45)
            clock.SetHour(12.75f);
            clock.SetMultiplier(0f);
            lighting.ApplyForHour(12.75f);
            foreach (var a in agents) a.SetBaselineMode(true);
            hud.SetBaselineVisualState(true);
            camCtrl.SetOverview(immediate: true);

            int baselineFrames = 10 * fps;
            for (int f = 0; f < baselineFrames; f++)
            {
                // Медленный облёт камеры над статичной деревней
                camCtrl.SetPreset(new Vector3(0f, 1.0f, -1.0f), 31f, 34f, 14f + (f / (float)baselineFrames) * 18f);
                yield return null;
                CaptureFrame();
            }

            Time.captureFramerate = 0;
            rt.Release();
            Object.Destroy(rt);
            Object.Destroy(tex);

            Assert.GreaterOrEqual(frameIdx, 1700);
            Debug.Log($"[DemoVideo] Captured {frameIdx} frames to {framesDir}!");
        }
    }
}
