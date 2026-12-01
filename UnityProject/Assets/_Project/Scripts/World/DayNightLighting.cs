using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace GameAI.World
{
    /// <summary>
    /// Динамическая смена дня и ночи: вращение солнца, смена цветовой температуры,
    /// градиентного окружающего освещения, тумана, уличных фонарей, светящихся окон и вывески лавки.
    /// </summary>
    public sealed class DayNightLighting : MonoBehaviour
    {
        [Header("Ссылки на сцену")]
        public GameClock clock;
        public Light sunLight;
        public Camera mainCamera;

        [Header("Управляемые светильники и материалы")]
        public List<Light> streetLanternLights = new();
        public Material windowGlowMaterial;
        public Material lanternGlowMaterial;

        [Header("Индикатор состояния лавки торговца")]
        public Light shopCounterLight;
        public GameObject shopOpenBanner;
        public GameObject shopClosedBanner;
        public ParticleSystem houseChimneySmoke;

        private bool _isShopOpen;
        private bool _isMerchantSleeping;

        private void Start()
        {
            if (clock == null) clock = FindFirstObjectByType<GameClock>();
            if (mainCamera == null) mainCamera = Camera.main;
            ApplyForHour(clock != null ? clock.CurrentHour : 9f);
        }

        private void Update()
        {
            if (clock == null) return;
            ApplyForHour(clock.CurrentHour);
        }

        /// <summary>Вызывается агентом-торговцем при открытии или закрытии лавки.</summary>
        public void SetShopOpen(bool open)
        {
            _isShopOpen = open;
            if (shopOpenBanner != null) shopOpenBanner.SetActive(open);
            if (shopClosedBanner != null) shopClosedBanner.SetActive(!open);
            if (shopCounterLight != null) shopCounterLight.enabled = open;
        }

        /// <summary>Включает мягкий дым из трубы дома, пока торговец дома спит.</summary>
        public void SetMerchantAtHome(bool atHome)
        {
            _isMerchantSleeping = atHome;
            if (houseChimneySmoke == null) return;
            if (atHome && !houseChimneySmoke.isPlaying) houseChimneySmoke.Play();
            else if (!atHome && houseChimneySmoke.isPlaying) houseChimneySmoke.Stop();
        }

        public bool IsShopOpen => _isShopOpen;
        public bool IsMerchantAtHome => _isMerchantSleeping;

        /// <summary>Обновляет все параметры света, неба и фонарей для заданного часа (0..24).</summary>
        public void ApplyForHour(float hour)
        {
            // Фактор дневного света: 0 ночью, плавный подъём на рассвете (5:30..8:00), спад на закате (17:30..20:30)
            float dayFactor = ComputeDayFactor(hour);
            float duskGlow = ComputeSunsetGlow(hour);
            bool lampsOn = hour < 6.75f || hour >= 18.25f;

            // 1. Положение и цвет направленного света (солнце днём, мягкая луна ночью)
            if (sunLight != null)
            {
                float sunAngle = ((hour - 6f) / 12f) * 180f; // 0° в 6:00, 90° в 12:00, 180° в 18:00
                float clampedPitch = dayFactor > 0.05f
                    ? Mathf.Lerp(16f, 54f, Mathf.Sin(Mathf.Clamp01((hour - 5.5f) / 14.5f) * Mathf.PI))
                    : 36f;
                float azimuth = Mathf.Lerp(-65f, 65f, Mathf.Clamp01((hour - 5.5f) / 14.5f));
                sunLight.transform.rotation = Quaternion.Euler(clampedPitch, azimuth + 28f, 0f);

                Color warmSun = Color.Lerp(VillagePalette.SunDay, VillagePalette.SunSunset, duskGlow);
                sunLight.color = Color.Lerp(VillagePalette.MoonNight, warmSun, dayFactor);
                sunLight.intensity = Mathf.Lerp(0.55f, 1.38f, dayFactor);
            }

            // 2. Градиентный ambient (по принципу art-direction: тени живые, не серые и не чёрные!)
            RenderSettings.ambientMode = UnityEngine.Rendering.AmbientMode.Trilight;
            Color skyAmb = Color.Lerp(VillagePalette.Hex("#364B7A"), VillagePalette.AmbientDaySky, dayFactor);
            skyAmb = Color.Lerp(skyAmb, VillagePalette.SkySunset, duskGlow * 0.50f);
            RenderSettings.ambientSkyColor = skyAmb;
            RenderSettings.ambientEquatorColor = Color.Lerp(VillagePalette.Hex("#283556"), VillagePalette.AmbientDayEquator, dayFactor);
            RenderSettings.ambientGroundColor = Color.Lerp(VillagePalette.Hex("#1E2436"), VillagePalette.AmbientDayGround, dayFactor);

            // 3. Небо и лёгкий атмосферный туман
            Color skyColor = Color.Lerp(VillagePalette.SkyNight, VillagePalette.SkyDay, dayFactor);
            skyColor = Color.Lerp(skyColor, VillagePalette.SkySunset, duskGlow * 0.72f);
            if (mainCamera != null)
            {
                mainCamera.clearFlags = CameraClearFlags.SolidColor;
                mainCamera.backgroundColor = skyColor;
            }
            RenderSettings.fog = true;
            RenderSettings.fogMode = FogMode.Linear;
            RenderSettings.fogColor = Color.Lerp(skyColor, RenderSettings.ambientEquatorColor, 0.35f);
            RenderSettings.fogStartDistance = 42f;
            RenderSettings.fogEndDistance = 120f;

            // 4. Уличные фонари и светящиеся окна (включаются автоматически в сумерках!)
            for (int i = 0; i < streetLanternLights.Count; i++)
            {
                if (streetLanternLights[i] == null) continue;
                streetLanternLights[i].enabled = lampsOn;
                streetLanternLights[i].intensity = lampsOn ? 14.0f : 0f;
                streetLanternLights[i].range = 13.5f;
                streetLanternLights[i].color = VillagePalette.LanternNight;
            }

            if (lanternGlowMaterial != null)
            {
                lanternGlowMaterial.SetColor("_BaseColor", lampsOn ? VillagePalette.LanternNight : VillagePalette.LanternDay);
                if (lanternGlowMaterial.HasProperty("_EmissionColor"))
                {
                    lanternGlowMaterial.EnableKeyword("_EMISSION");
                    lanternGlowMaterial.SetColor("_EmissionColor", VillagePalette.LanternNight * (lampsOn ? 3.2f : 0.0f));
                }
            }

            if (windowGlowMaterial != null)
            {
                windowGlowMaterial.SetColor("_BaseColor", lampsOn ? VillagePalette.WindowNight : VillagePalette.WindowDay);
                if (windowGlowMaterial.HasProperty("_EmissionColor"))
                {
                    windowGlowMaterial.EnableKeyword("_EMISSION");
                    windowGlowMaterial.SetColor("_EmissionColor", VillagePalette.WindowNight * (lampsOn ? 2.4f : 0.15f));
                }
            }
        }

        private static float ComputeDayFactor(float hour)
        {
            if (hour < 5.5f || hour >= 20.5f) return 0f;
            if (hour < 8.0f) return Mathf.SmoothStep(0f, 1f, (hour - 5.5f) / 2.5f);
            if (hour > 17.5f) return Mathf.SmoothStep(1f, 0f, (hour - 17.5f) / 3.0f);
            return 1f;
        }

        private static float ComputeSunsetGlow(float hour)
        {
            float dawn = Mathf.Exp(-Mathf.Pow((hour - 6.7f) / 1.1f, 2f));
            float dusk = Mathf.Exp(-Mathf.Pow((hour - 18.8f) / 1.25f, 2f));
            return Mathf.Clamp01(Mathf.Max(dawn * 0.75f, dusk));
        }
    }
}
