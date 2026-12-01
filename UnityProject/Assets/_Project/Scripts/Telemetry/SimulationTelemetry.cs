using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Text;
using UnityEngine;
using GameAI.AI;
using GameAI.World;

namespace GameAI.Telemetry
{
    /// <summary>
    /// Сборщик телеметрии симуляции.
    /// Записывает все переходы состояний NPC, суточные сводки и время кадра в CSV-файлы
    /// в папку results/raw/ для последующего анализа и построения графиков в Python.
    /// </summary>
    public sealed class SimulationTelemetry : MonoBehaviour
    {
        public GameClock clock;
        public List<NpcScheduleAgent> agents = new();
        public bool recordToDisk = true;

        private readonly List<string> _transitionRows = new();
        private readonly List<string> _frameRows = new();
        private float _frameSampleTimer;

        private void Start()
        {
            if (clock == null) clock = FindFirstObjectByType<GameClock>();
            if (agents.Count == 0)
                agents.AddRange(FindObjectsByType<NpcScheduleAgent>(FindObjectsSortMode.None));

            _transitionRows.Add("day,game_hour,npc_id,npc_name,mode,from_state,to_state,reason,location_id,delay_game_min,total_distance_m");
            _frameRows.Add("day,game_hour,delta_ms,fps,active_agents");

            foreach (var agent in agents)
            {
                if (agent != null)
                    agent.OnStateChanged += HandleAgentStateChanged;
            }
        }

        private void Update()
        {
            if (!recordToDisk || clock == null) return;

            _frameSampleTimer += Time.unscaledDeltaTime;
            if (_frameSampleTimer >= 0.5f)
            {
                _frameSampleTimer = 0f;
                float dtMs = Time.unscaledDeltaTime * 1000f;
                float fps = dtMs > 0.001f ? 1000f / dtMs : 0f;
                _frameRows.Add(string.Format(
                    CultureInfo.InvariantCulture,
                    "{0},{1:F2},{2:F3},{3:F1},{4}",
                    clock.CurrentDay,
                    clock.CurrentHour,
                    dtMs,
                    fps,
                    agents.Count));
            }
        }

        private void OnDisable()
        {
            foreach (var agent in agents)
            {
                if (agent != null)
                    agent.OnStateChanged -= HandleAgentStateChanged;
            }
        }

        private void HandleAgentStateChanged(
            NpcScheduleAgent agent,
            NpcState from,
            NpcState to,
            string reason,
            string locationId)
        {
            if (clock == null) return;
            string mode = agent.baselineStaticMode ? "baseline" : "proposed";
            _transitionRows.Add(string.Format(
                CultureInfo.InvariantCulture,
                "{0},{1:F2},{2},\"{3}\",{4},{5},{6},\"{7}\",{8},{9:F2},{10:F2}",
                clock.CurrentDay,
                clock.CurrentHour,
                agent.NpcId,
                agent.DisplayName,
                mode,
                from,
                to,
                reason,
                locationId,
                agent.LastArrivalDelayGameMinutes,
                agent.TotalDistanceTraveled));
        }

        /// <summary>Сохраняет собранные CSV-логи в заданную директорию (обычно results/raw).</summary>
        public void FlushToDirectory(string outputDir, string prefix = "run")
        {
            Directory.CreateDirectory(outputDir);
            File.WriteAllLines(Path.Combine(outputDir, $"{prefix}_transitions.csv"), _transitionRows, Encoding.UTF8);
            File.WriteAllLines(Path.Combine(outputDir, $"{prefix}_frames.csv"), _frameRows, Encoding.UTF8);
        }
    }
}
