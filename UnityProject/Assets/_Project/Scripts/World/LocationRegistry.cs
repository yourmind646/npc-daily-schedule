using System.Collections.Generic;
using UnityEngine;

namespace GameAI.World
{
    /// <summary>
    /// Реестр всех точек интереса на сцене. Позволяет агентам находить координаты
    /// по строковому идентификатору из расписания (например, "MerchantShop" или "MarketFruits").
    /// </summary>
    public sealed class LocationRegistry : MonoBehaviour
    {
        private readonly Dictionary<string, LocationPoint> _points = new();

        private void Awake()
        {
            Refresh();
        }

        public void Refresh()
        {
            _points.Clear();
            var found = FindObjectsByType<LocationPoint>(FindObjectsSortMode.None);
            foreach (var p in found)
            {
                if (!string.IsNullOrWhiteSpace(p.locationId))
                    _points[p.locationId] = p;
            }
        }

        public bool TryGetLocation(string locationId, out LocationPoint point)
        {
            if (_points.Count == 0) Refresh();
            return _points.TryGetValue(locationId, out point);
        }

        public IReadOnlyDictionary<string, LocationPoint> AllPoints
        {
            get
            {
                if (_points.Count == 0) Refresh();
                return _points;
            }
        }
    }
}
