using UnityEngine;

namespace GameAI.World
{
    /// <summary>
    /// Семантическая точка интереса в деревне (Дом, Лавка, Рынок, Таверна, Пекарня и т.д.).
    /// Направление оси +Z (forward) определяет, куда повернётся NPC, когда придёт на точку.
    /// </summary>
    public sealed class LocationPoint : MonoBehaviour
    {
        public string locationId = "MerchantShop";
        public string displayName = "Лавка торговца";
        public float arrivalRadius = 0.65f;

        private void OnDrawGizmos()
        {
            Gizmos.color = VillagePalette.UiAccentGold;
            Gizmos.DrawWireSphere(transform.position + Vector3.up * 0.25f, 0.45f);
            Gizmos.DrawRay(transform.position + Vector3.up * 0.25f, transform.forward * 1.1f);
        }
    }
}
