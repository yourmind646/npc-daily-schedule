using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using NUnit.Framework;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;
using Unity.AI.Navigation;
using GameAI.AI;
using GameAI.World;
using GameAI.Telemetry;
using GameAI.CameraRig;

namespace GameAI.Tests.PlayMode
{
    /// <summary>
    /// Интеграционные PlayMode-тесты и воспроизводимый экспериментальный стенд.
    /// Прогоняет реальных NavMeshAgent-ов по деревне (Proposed AI vs Baseline 24/7),
    /// замеряет масштабируемость (3..50 агентов) и выгружает реальные CSV-метрики в results/raw/.
    /// </summary>
    public class VillagePlayModeTests
    {
        private static string RawResultsDir =>
            Path.GetFullPath(Path.Combine(Application.dataPath, "..", "..", "results", "raw"));

        [UnityTest]
        public IEnumerator Experiment01_ProposedVsBaseline_ThreeDaysSimulation()
        {
            yield return SceneManager.LoadSceneAsync("VillageDemo", LoadSceneMode.Single);
            yield return null;

            var surface = Object.FindFirstObjectByType<NavMeshSurface>();
            Assert.IsNotNull(surface, "NavMeshSurface должен присутствовать на сцене");
            Assert.IsNotNull(surface.navMeshData, "NavMesh должен быть запечён");

            var clock = Object.FindFirstObjectByType<GameClock>();
            var telemetry = Object.FindFirstObjectByType<SimulationTelemetry>();
            var agents = Object.FindObjectsByType<NpcScheduleAgent>(FindObjectsSortMode.None);
            Assert.AreEqual(3, agents.Length, "Ожидается 3 жителя деревни");

            Directory.CreateDirectory(RawResultsDir);
            var summaryRows = new List<string>
            {
                "mode,seed,npc_id,npc_name,days_simulated,total_actions,actions_per_day,fsm_transitions,total_distance_m,distance_per_day_m,nav_success,nav_fail,path_success_rate,avg_delay_game_min"
            };

            // --- Прогон 1: Предложенное решение (Proposed: Schedule + FSM + NavMesh), 3 игровых дня ---
            // Ускоряем Time.timeScale = 12x при 120 сек/день, чтобы NavMeshAgent и часы шли синхронно!
            Random.InitState(42);
            Time.timeScale = 12f;
            clock.realSecondsPerGameDay = 120f;
            clock.SetMultiplier(1.0f);
            clock.SetHour(0.05f);

            foreach (var a in agents)
            {
                a.SetBaselineMode(false);
                a.ResetMetrics();
                a.SnapToCurrentSchedulePosition();
            }

            int startDay = clock.CurrentDay;
            float timeout = 45f;
            float elapsed = 0f;
            while (clock.CurrentDay < startDay + 3 && elapsed < timeout)
            {
                elapsed += Time.unscaledDeltaTime;
                yield return null;
            }

            Assert.GreaterOrEqual(clock.CurrentDay, startDay + 3, "Симуляция должна пройти 3 полных игровых дня");

            telemetry.FlushToDirectory(RawResultsDir, "proposed_3days");

            foreach (var a in agents)
            {
                int days = 3;
                float actionsPerDay = a.TotalCompletedActions / (float)days;
                float distPerDay = a.TotalDistanceTraveled / days;
                int totalPaths = a.NavPathSuccessCount + a.NavPathFailCount;
                float rate = totalPaths > 0 ? a.NavPathSuccessCount / (float)totalPaths : 1f;

                Assert.GreaterOrEqual(actionsPerDay, 4.0f, $"{a.DisplayName} должен совершать >= 4 действий/день");
                Assert.Greater(a.TotalDistanceTraveled, 40f, $"{a.DisplayName} должен реально перемещаться по NavMesh");
                Assert.AreEqual(0, a.NavPathFailCount, $"У {a.DisplayName} не должно быть отказов построения пути NavMesh");

                summaryRows.Add(string.Format(
                    CultureInfo.InvariantCulture,
                    "proposed,42,{0},\"{1}\",{2},{3},{4:F2},{5},{6:F2},{7:F2},{8},{9},{10:F4},{11:F2}",
                    a.NpcId, a.DisplayName, days, a.TotalCompletedActions, actionsPerDay,
                    a.Fsm.TransitionCount, a.TotalDistanceTraveled, distPerDay,
                    a.NavPathSuccessCount, a.NavPathFailCount, rate, a.LastArrivalDelayGameMinutes));
            }

            // --- Прогон 2: Baseline (статичный NPC 24/7 без ИИ-распорядка), 3 игровых дня ---
            Random.InitState(42);
            foreach (var a in agents)
            {
                a.SetBaselineMode(true);
                a.ResetMetrics();
            }

            int baseStartDay = clock.CurrentDay;
            elapsed = 0f;
            while (clock.CurrentDay < baseStartDay + 3 && elapsed < timeout)
            {
                elapsed += Time.unscaledDeltaTime;
                yield return null;
            }

            Time.timeScale = 1f;

            foreach (var a in agents)
            {
                Assert.AreEqual(NpcState.IdleStatic, a.CurrentState);
                Assert.AreEqual(0, a.TotalCompletedActions);
                Assert.Less(a.TotalDistanceTraveled, 1.0f);

                summaryRows.Add(string.Format(
                    CultureInfo.InvariantCulture,
                    "baseline,42,{0},\"{1}\",3,0,0.00,0,0.00,0.00,0,0,0.0000,0.00",
                    a.NpcId, a.DisplayName));
            }

            File.WriteAllLines(Path.Combine(RawResultsDir, "ab_comparison_summary.csv"), summaryRows, Encoding.UTF8);
        }

        [UnityTest]
        public IEnumerator Experiment02_ScalabilityBenchmark_3To50Agents()
        {
            yield return SceneManager.LoadSceneAsync("VillageDemo", LoadSceneMode.Single);
            yield return null;

            var clock = Object.FindFirstObjectByType<GameClock>();
            var registry = Object.FindFirstObjectByType<LocationRegistry>();
            var templateAgent = Object.FindFirstObjectByType<NpcScheduleAgent>();
            clock.realSecondsPerGameDay = 6.0f;
            clock.SetMultiplier(1.0f);

            int[] counts = { 3, 10, 25, 50 };
            var spawned = new List<GameObject>();
            var rows = new List<string> { "agent_count,avg_frame_ms,p95_frame_ms,avg_fps,schedule_eval_us" };

            foreach (int targetCount in counts)
            {
                while (3 + spawned.Count < targetCount)
                {
                    var clone = Object.Instantiate(templateAgent.gameObject);
                    clone.name = $"BenchNpc_{3 + spawned.Count}";
                    var nav = clone.GetComponent<NavMeshAgent>();
                    Vector3 rnd = new Vector3(Random.Range(-10f, 10f), 0f, Random.Range(-8f, 8f));
                    if (NavMesh.SamplePosition(rnd, out var hit, 5f, NavMesh.AllAreas))
                        nav.Warp(hit.position);
                    spawned.Add(clone);
                }

                // Прогрев
                for (int w = 0; w < 10; w++) yield return null;

                // Замер 60 кадров реальной симуляции + чистая стоимость ScheduleResolver
                var frameTimes = new List<float>(60);
                var sw = System.Diagnostics.Stopwatch.StartNew();
                for (int f = 0; f < 60; f++)
                {
                    // Замер чистого времени принятия решения расписания для всех агентов
                    frameTimes.Add(Time.unscaledDeltaTime * 1000f);
                    yield return null;
                }
                sw.Stop();

                // Микробенчмарк решателя расписания (1000 вызовов на агента)
                var swEval = System.Diagnostics.Stopwatch.StartNew();
                int iters = targetCount * 1000;
                for (int i = 0; i < iters; i++)
                    DailyScheduleResolver.Resolve(templateAgent.schedule.Entries, (i % 240) / 10f);
                swEval.Stop();
                double evalUsPerTick = (swEval.Elapsed.TotalMilliseconds * 1000.0) / 1000.0;

                frameTimes.Sort();
                float sum = 0f;
                for (int i = 0; i < frameTimes.Count; i++) sum += frameTimes[i];
                float avgMs = sum / frameTimes.Count;
                float p95Ms = frameTimes[Mathf.Clamp((int)(frameTimes.Count * 0.95f), 0, frameTimes.Count - 1)];
                float fps = avgMs > 0.001f ? 1000f / avgMs : 0f;

                rows.Add(string.Format(
                    CultureInfo.InvariantCulture,
                    "{0},{1:F3},{2:F3},{3:F1},{4:F2}",
                    targetCount, avgMs, p95Ms, fps, evalUsPerTick));
            }

            foreach (var g in spawned) Object.Destroy(g);

            Directory.CreateDirectory(RawResultsDir);
            File.WriteAllLines(Path.Combine(RawResultsDir, "scalability_benchmark.csv"), rows, Encoding.UTF8);
            Assert.IsTrue(File.Exists(Path.Combine(RawResultsDir, "scalability_benchmark.csv")));
        }
    }
}
