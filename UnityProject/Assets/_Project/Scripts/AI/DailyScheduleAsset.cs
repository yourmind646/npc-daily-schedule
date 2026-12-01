using System.Collections.Generic;
using UnityEngine;

namespace GameAI.AI
{
    /// <summary>
    /// Ассет-расписание (ScriptableObject), позволяющий дизайнеру уровня
    /// настраивать суточный распорядок любого NPC прямо в инспекторе Unity без кода.
    /// </summary>
    [CreateAssetMenu(fileName = "NewDailySchedule", menuName = "GameAI/Daily Schedule Asset")]
    public sealed class DailyScheduleAsset : ScriptableObject
    {
        [Header("Профиль персонажа")]
        public string NpcId = "merchant_boris";
        public string DisplayName = "Торговец Борис";
        public string RoleTitle = "Владелец лавки";
        public string HomeLocationId = "MerchantHouse";

        [Header("Суточный распорядок (0..24 ч)")]
        public List<ScheduleEntry> Entries = new();

        public ScheduleEntry ResolveAt(float currentHour)
        {
            return DailyScheduleResolver.Resolve(Entries, currentHour);
        }
    }
}
