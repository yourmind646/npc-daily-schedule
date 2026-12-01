using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.AI;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;
using UnityEngine.UI;
using Unity.AI.Navigation;
using GameAI.AI;
using GameAI.World;
using GameAI.UI;
using GameAI.Telemetry;
using GameAI.CameraRig;

namespace GameAI.Editor
{
    /// <summary>
    /// Автоматический сборщик 3D-сцены деревни «Солнечный перекрёсток», URP-материалов,
    /// ScriptableObject-расписаний, NavMesh и префабов NPC.
    /// Можно запускать из меню GameAI/Rebuild Village Scene или из CLI (-executeMethod).
    /// </summary>
    public static class VillageSceneBuilder
    {
        private const string MaterialsDir = "Assets/_Project/Materials";
        private const string DataDir      = "Assets/_Project/Data";
        private const string PrefabsDir   = "Assets/_Project/Prefabs";
        private const string ScenesDir    = "Assets/_Project/Scenes";
        private const string ModelsDir    = "Assets/_Project/Models";
        private const string FontsDir     = "Assets/_Project/Fonts";
        private const string ScenePath    = "Assets/_Project/Scenes/VillageDemo.unity";

        private static readonly Dictionary<string, (Color color, float smoothness, float metallic, bool emissive)> MaterialDefs = new()
        {
            ["Mat_GrassMain"]       = (VillagePalette.GrassMain,      0.10f, 0.0f, false),
            ["Mat_GrassSunlit"]     = (VillagePalette.GrassSunlit,    0.10f, 0.0f, false),
            ["Mat_Cobblestone"]     = (VillagePalette.Cobblestone,    0.18f, 0.0f, false),
            ["Mat_CobbleCurb"]      = (VillagePalette.CobbleCurb,     0.15f, 0.0f, false),
            ["Mat_DirtPath"]        = (VillagePalette.DirtPath,       0.12f, 0.0f, false),

            ["Mat_Plaster"]         = (VillagePalette.Plaster,        0.15f, 0.0f, false),
            ["Mat_PlasterWarm"]     = (VillagePalette.PlasterWarm,    0.15f, 0.0f, false),
            ["Mat_Timber"]          = (VillagePalette.Timber,         0.20f, 0.0f, false),
            ["Mat_TimberDark"]      = (VillagePalette.TimberDark,     0.22f, 0.0f, false),
            ["Mat_Stone"]           = (VillagePalette.Stone,          0.18f, 0.0f, false),
            ["Mat_StoneDark"]       = (VillagePalette.StoneDark,      0.20f, 0.0f, false),
            ["Mat_RoofTerracotta"]  = (VillagePalette.RoofTerracotta, 0.22f, 0.0f, false),
            ["Mat_RoofBlue"]        = (VillagePalette.RoofBlue,       0.25f, 0.0f, false),
            ["Mat_RoofOchre"]       = (VillagePalette.RoofOchre,      0.22f, 0.0f, false),
            ["Mat_RoofBrown"]       = (VillagePalette.RoofBrown,      0.20f, 0.0f, false),
            ["Mat_AwningRed"]       = (VillagePalette.AwningRed,      0.15f, 0.0f, false),
            ["Mat_AwningBlue"]      = (VillagePalette.AwningBlue,     0.15f, 0.0f, false),
            ["Mat_AwningOchre"]     = (VillagePalette.AwningOchre,    0.15f, 0.0f, false),
            ["Mat_AwningCream"]     = (VillagePalette.AwningCream,    0.15f, 0.0f, false),
            ["Mat_WindowGlow"]      = (VillagePalette.WindowNight,    0.65f, 0.0f, true),
            ["Mat_LanternGlow"]     = (VillagePalette.LanternNight,   0.70f, 0.0f, true),
            ["Mat_Iron"]            = (VillagePalette.Iron,           0.55f, 0.75f, false),
            ["Mat_Water"]           = (VillagePalette.Water,          0.85f, 0.10f, false),
            ["Mat_FoliageMain"]     = (VillagePalette.FoliageMain,    0.12f, 0.0f, false),
            ["Mat_FoliageLight"]    = (VillagePalette.FoliageLight,   0.14f, 0.0f, false),
            ["Mat_FoliagePine"]     = (VillagePalette.FoliagePine,    0.12f, 0.0f, false),
            ["Mat_GoodsRed"]        = (VillagePalette.GoodsRed,       0.35f, 0.0f, false),
            ["Mat_GoodsGold"]       = (VillagePalette.GoodsGold,      0.40f, 0.15f, false),
            ["Mat_GoodsGreen"]      = (VillagePalette.GoodsGreen,     0.30f, 0.0f, false),
            ["Mat_Bread"]           = (VillagePalette.Bread,          0.20f, 0.0f, false),
            ["Mat_Skin"]            = (VillagePalette.Skin,           0.22f, 0.0f, false),
            ["Mat_HairBrown"]       = (VillagePalette.HairBrown,      0.18f, 0.0f, false),
            ["Mat_HairBlonde"]      = (VillagePalette.HairBlonde,     0.22f, 0.0f, false),
            ["Mat_TunicCream"]      = (VillagePalette.TunicCream,     0.15f, 0.0f, false),
            ["Mat_MerchantApron"]   = (VillagePalette.MerchantApron,  0.18f, 0.0f, false),
            ["Mat_BakerDress"]      = (VillagePalette.BakerDress,     0.18f, 0.0f, false),
            ["Mat_BakerApron"]      = (VillagePalette.BakerApron,     0.15f, 0.0f, false),
            ["Mat_GuardBlue"]       = (VillagePalette.GuardBlue,      0.22f, 0.0f, false),
            ["Mat_Steel"]           = (VillagePalette.Steel,          0.68f, 0.80f, false),
            ["Mat_Boots"]           = (VillagePalette.Boots,          0.25f, 0.0f, false),
            ["Mat_Gold"]            = (VillagePalette.Gold,           0.72f, 0.82f, false),
        };

        [MenuItem("GameAI/Rebuild Village Scene")]
        public static void BuildAll()
        {
            EnsureDirs();
            AssetDatabase.Refresh();

            var materials = CreateOrUpdatePaletteMaterials();
            RemapAllModelMaterials(materials);
            var (borisSchedule, annaSchedule, ivanSchedule) = CreateScheduleAssets();

            var scene = EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            BuildSceneContents(materials, borisSchedule, annaSchedule, ivanSchedule);

            EditorSceneManager.SaveScene(scene, ScenePath);
            EditorBuildSettings.scenes = new[] { new EditorBuildSettingsScene(ScenePath, true) };
            AssetDatabase.SaveAssets();
            AssetDatabase.Refresh();

            Debug.Log($"[VillageSceneBuilder] Scene rebuilt and saved to {ScenePath}!");
        }

        private static void EnsureDirs()
        {
            foreach (var dir in new[] { MaterialsDir, DataDir, PrefabsDir, ScenesDir })
                Directory.CreateDirectory(dir);
        }

        private static Dictionary<string, Material> CreateOrUpdatePaletteMaterials()
        {
            var urpLit = Shader.Find("Universal Render Pipeline/Lit");
            if (urpLit == null)
            {
                var rp = GraphicsSettings.currentRenderPipeline;
                urpLit = rp != null && rp.defaultMaterial != null ? rp.defaultMaterial.shader : Shader.Find("Standard");
            }

            var result = new Dictionary<string, Material>();
            foreach (var kv in MaterialDefs)
            {
                string assetPath = $"{MaterialsDir}/{kv.Key}.mat";
                var mat = AssetDatabase.LoadAssetAtPath<Material>(assetPath);
                if (mat == null)
                {
                    mat = new Material(urpLit) { name = kv.Key };
                    AssetDatabase.CreateAsset(mat, assetPath);
                }
                else
                {
                    mat.shader = urpLit;
                }

                mat.SetColor("_BaseColor", kv.Value.color);
                if (mat.HasProperty("_Smoothness")) mat.SetFloat("_Smoothness", kv.Value.smoothness);
                if (mat.HasProperty("_Metallic"))   mat.SetFloat("_Metallic", kv.Value.metallic);
                if (kv.Value.emissive && mat.HasProperty("_EmissionColor"))
                {
                    mat.EnableKeyword("_EMISSION");
                    mat.SetColor("_EmissionColor", kv.Value.color * 2.2f);
                }
                EditorUtility.SetDirty(mat);
                result[kv.Key] = mat;
            }

            AssetDatabase.SaveAssets();
            return result;
        }

        private static void RemapAllModelMaterials(Dictionary<string, Material> materials)
        {
            string[] guids = AssetDatabase.FindAssets("t:Model", new[] { ModelsDir });
            foreach (var guid in guids)
            {
                string path = AssetDatabase.GUIDToAssetPath(guid);
                var importer = AssetImporter.GetAtPath(path) as ModelImporter;
                if (importer == null) continue;

                importer.materialImportMode = ModelImporterMaterialImportMode.ImportStandard;
                importer.materialLocation = ModelImporterMaterialLocation.InPrefab;

                bool changed = false;
                var subAssets = AssetDatabase.LoadAllAssetsAtPath(path);
                foreach (var obj in subAssets)
                {
                    if (obj is Material embedded && materials.TryGetValue(embedded.name, out var targetMat))
                    {
                        var id = new AssetImporter.SourceAssetIdentifier(typeof(Material), embedded.name);
                        importer.AddRemap(id, targetMat);
                        changed = true;
                    }
                }

                if (changed)
                    importer.SaveAndReimport();
            }
        }

        private static (DailyScheduleAsset, DailyScheduleAsset, DailyScheduleAsset) CreateScheduleAssets()
        {
            // 1. Торговец Борис (главный персонаж курсовой работы)
            var boris = LoadOrCreateSchedule($"{DataDir}/Schedule_MerchantBoris.asset");
            boris.NpcId = "merchant_boris";
            boris.DisplayName = "Торговец Борис";
            boris.RoleTitle = "Владелец торговой лавки";
            boris.HomeLocationId = "MerchantHouse";
            boris.Entries = new List<ScheduleEntry>
            {
                new("sleep_night",   "Сон дома",           22.0f,  6.0f, NpcState.Sleeping,         "MerchantHouse",  1),
                new("wake_morning",  "Утренний подъём",     6.0f,  6.75f, NpcState.WakingUp,        "MerchantHouse",  2),
                new("open_shop",     "Открытие лавки",      6.75f, 8.0f, NpcState.OpeningShop,      "MerchantShop",   2),
                new("trade_morning", "Утренняя торговля",   8.0f, 12.0f, NpcState.WorkingAtShop,    "MerchantShop",   2),
                new("market_trip",   "Закупка на рынке",   12.0f, 14.0f, NpcState.ShoppingAtMarket, "MarketFruits",   3),
                new("trade_day",     "Дневная торговля",   14.0f, 18.0f, NpcState.WorkingAtShop,    "MerchantShop",   2),
                new("close_shop",    "Закрытие лавки",     18.0f, 19.0f, NpcState.ClosingShop,      "MerchantShop",   2),
                new("tavern_rest",   "Вечер в таверне",    19.0f, 21.5f, NpcState.RestingAtTavern,  "TavernPorch",    2),
                new("go_home",       "Возвращение домой",  21.5f, 22.0f, NpcState.Sleeping,         "MerchantHouse",  2),
            };
            EditorUtility.SetDirty(boris);

            // 2. Пекарь Анна (живой компаньон — рано открывает пекарню)
            var anna = LoadOrCreateSchedule($"{DataDir}/Schedule_BakerAnna.asset");
            anna.NpcId = "baker_anna";
            anna.DisplayName = "Пекарь Анна";
            anna.RoleTitle = "Хозяйка пекарни";
            anna.HomeLocationId = "BakerHome";
            anna.Entries = new List<ScheduleEntry>
            {
                new("anna_sleep",     "Сон",                21.0f,  5.0f, NpcState.Sleeping,         "BakerHome",     1),
                new("anna_bake_am",   "Утренняя выпечка",    5.0f, 11.0f, NpcState.BakingBread,      "BakeryFront",   2),
                new("anna_market",    "Покупка продуктов",  11.0f, 13.0f, NpcState.ShoppingAtMarket, "MarketPottery", 3),
                new("anna_bake_pm",   "Дневная продажа",    13.0f, 17.5f, NpcState.BakingBread,      "BakeryFront",   2),
                new("anna_well_rest", "Отдых у колодца",    17.5f, 19.5f, NpcState.RestingAtTavern,  "TownWellSpot",  2),
                new("anna_tavern",    "Ужин в таверне",     19.5f, 21.0f, NpcState.RestingAtTavern,  "TavernBench",   2),
            };
            EditorUtility.SetDirty(anna);

            // 3. Стражник Иван (сменный караул и патрулирование)
            var ivan = LoadOrCreateSchedule($"{DataDir}/Schedule_GuardIvan.asset");
            ivan.NpcId = "guard_ivan";
            ivan.DisplayName = "Стражник Иван";
            ivan.RoleTitle = "Деревенский дозорный";
            ivan.HomeLocationId = "GuardTowerPost";
            ivan.Entries = new List<ScheduleEntry>
            {
                new("ivan_night_gate",   "Ночной пост у ворот", 22.0f,  4.0f, NpcState.Patrolling,      "VillageGatePost", 2),
                new("ivan_rest_dawn",    "Отдых в башне",        4.0f,  8.0f, NpcState.Sleeping,        "GuardTowerPost",  1),
                new("ivan_patrol_shop",  "Обход торговой улицы", 8.0f, 12.0f, NpcState.Patrolling,      "TownWellSpot",    2),
                new("ivan_patrol_mkt",   "Охрана рынка",        12.0f, 16.0f, NpcState.Patrolling,      "MarketCenter",    2),
                new("ivan_gate_day",     "Караул у ворот",      16.0f, 19.5f, NpcState.Patrolling,      "VillageGatePost", 2),
                new("ivan_tavern_watch", "Вечерний обход",      19.5f, 22.0f, NpcState.RestingAtTavern, "TavernWatchSpot", 2),
            };
            EditorUtility.SetDirty(ivan);

            AssetDatabase.SaveAssets();
            return (boris, anna, ivan);
        }

        private static DailyScheduleAsset LoadOrCreateSchedule(string path)
        {
            var asset = AssetDatabase.LoadAssetAtPath<DailyScheduleAsset>(path);
            if (asset == null)
            {
                asset = ScriptableObject.CreateInstance<DailyScheduleAsset>();
                AssetDatabase.CreateAsset(asset, path);
            }
            return asset;
        }

        private static void BuildSceneContents(
            Dictionary<string, Material> mats,
            DailyScheduleAsset borisSchedule,
            DailyScheduleAsset annaSchedule,
            DailyScheduleAsset ivanSchedule)
        {
            var regularFont = AssetDatabase.LoadAssetAtPath<Font>($"{FontsDir}/LiberationSans-Regular.ttf");
            var boldFont    = AssetDatabase.LoadAssetAtPath<Font>($"{FontsDir}/LiberationSans-Bold.ttf");

            // --- 1. Корневые группы сцены ---
            var systemsRoot  = new GameObject("=== SYSTEMS ===");
            var worldRoot    = new GameObject("=== VILLAGE WORLD ===");
            var walkableRoot = new GameObject("WalkableGround");
            walkableRoot.transform.SetParent(worldRoot.transform);
            var buildingsRoot = new GameObject("BuildingsAndProps");
            buildingsRoot.transform.SetParent(worldRoot.transform);
            var lightsRoot   = new GameObject("StreetLanterns");
            lightsRoot.transform.SetParent(worldRoot.transform);
            var pointsRoot   = new GameObject("LocationPoints");
            pointsRoot.transform.SetParent(worldRoot.transform);
            var npcsRoot     = new GameObject("=== NPCS ===");

            // --- 2. Поверхность земли и мощёные площади/дорожки (проходимые для NavMesh) ---
            CreateWalkableBox(walkableRoot.transform, "MeadowGround", new Vector3(0f, -0.25f, 0f), new Vector3(88f, 0.5f, 80f), mats["Mat_GrassMain"]);
            // Центральная мощёная площадь вокруг колодца и рынка
            CreateWalkableBox(walkableRoot.transform, "CentralPlaza", new Vector3(0f, 0.02f, -2.0f), new Vector3(17f, 0.06f, 13f), mats["Mat_Cobblestone"]);
            CreateWalkableBox(walkableRoot.transform, "PlazaCurb",    new Vector3(0f, 0.01f, -2.0f), new Vector3(17.8f, 0.04f, 13.8f), mats["Mat_CobbleCurb"]);
            // Дорога к лавке торговца (северо-запад)
            CreateWalkableBox(walkableRoot.transform, "RoadToShop",   new Vector3(-8.5f, 0.02f, 2.5f), new Vector3(4.2f, 0.06f, 12.5f), mats["Mat_Cobblestone"]);
            // Дорога к дому торговца (запад)
            CreateWalkableBox(walkableRoot.transform, "RoadToHouse",  new Vector3(-14.5f, 0.02f, -2.0f), new Vector3(11.5f, 0.06f, 3.8f), mats["Mat_Cobblestone"]);
            // Дорога к пекарне (север)
            CreateWalkableBox(walkableRoot.transform, "RoadToBakery", new Vector3(1.5f, 0.02f, 7.5f), new Vector3(4.0f, 0.06f, 9.5f), mats["Mat_Cobblestone"]);
            // Дорога к таверне (северо-восток)
            CreateWalkableBox(walkableRoot.transform, "RoadToTavern", new Vector3(10.5f, 0.02f, 2.5f), new Vector3(4.5f, 0.06f, 11.5f), mats["Mat_Cobblestone"]);
            // Главная дорога к южным воротам
            CreateWalkableBox(walkableRoot.transform, "RoadToGate",   new Vector3(0f, 0.02f, -12.5f), new Vector3(4.8f, 0.06f, 12.0f), mats["Mat_Cobblestone"]);
            // Соединительная верхняя аллея (Лавка — Пекарня — Таверна)
            CreateWalkableBox(walkableRoot.transform, "NorthAlley",   new Vector3(1.0f, 0.02f, 6.2f), new Vector3(23.5f, 0.06f, 3.6f), mats["Mat_Cobblestone"]);
            // Декоративная солнечная полянка вокруг деревни
            CreateWalkableBox(walkableRoot.transform, "SunlitPatch1", new Vector3(-20f, 0.005f, 14f), new Vector3(14f, 0.02f, 12f), mats["Mat_GrassSunlit"]);
            CreateWalkableBox(walkableRoot.transform, "SunlitPatch2", new Vector3(20f, 0.005f, -14f), new Vector3(14f, 0.02f, 12f), mats["Mat_GrassSunlit"]);

            // --- 3. Здания деревни (фасады развёрнуты к площади и дорогам!) ---
            // Примечание: в Blender фасады сделаны по +Y, после экспорта FBX (-Z forward, Y up) фасад смотрит по -Z (на юг) при rotY=0!
            // 3.1 Лавка торговца Бориса (северо-запад, фасад на юг к дороге)
            var shopGo = PlaceModel(buildingsRoot.transform, "MerchantShop", new Vector3(-9.5f, 0f, 10.2f), 10f, Vector3.one, mats, true);

            // 3.2 Дом торговца Бориса (запад, фасад на восток к площади)
            var houseGo = PlaceModel(buildingsRoot.transform, "MerchantHouse", new Vector3(-18.5f, 0f, -1.8f), -90f, Vector3.one, mats, true);

            // 3.3 Пекарня Анны (север-центр, фасад на юг к площади)
            PlaceModel(buildingsRoot.transform, "BakeryBuilding", new Vector3(1.5f, 0f, 12.2f), 0f, Vector3.one, mats, true);

            // 3.4 Таверна «У Золотой Кружки» (северо-восток, фасад на юго-запад)
            PlaceModel(buildingsRoot.transform, "TavernBuilding", new Vector3(13.2f, 0f, 9.8f), -28f, Vector3.one, mats, true);

            // 3.5 Сторожевая башня (юго-запад, у дороги к воротам)
            PlaceModel(buildingsRoot.transform, "GuardTower", new Vector3(-12.5f, 0f, -12.5f), -42f, Vector3.one, mats, true);

            // 3.6 Рыночная площадь: 2 прилавка + Городской колодец
            PlaceModel(buildingsRoot.transform, "MarketStallRed",  new Vector3(-4.2f, 0f, -4.6f), 165f, Vector3.one, mats, true);
            PlaceModel(buildingsRoot.transform, "MarketStallBlue", new Vector3( 4.2f, 0f, -4.6f), -165f, Vector3.one, mats, true);
            PlaceModel(buildingsRoot.transform, "TownWell",        new Vector3( 0.0f, 0f,  1.2f), 15f, Vector3.one, mats, true);

            // 3.7 Каменная арка южного въезда в деревню (проход свободен по центру!)
            var gateGo = PlaceModel(buildingsRoot.transform, "StoneArchGate", new Vector3(0.0f, 0f, -18.5f), 0f, Vector3.one, mats, false);
            // Для ворот делаем коллайдеры только на левой и правой колоннах, чтобы NavMesh проходил насквозь!
            AddPillarObstacle(gateGo.transform, "GateObstacleL", new Vector3(-2.35f, 1.8f, 0f), new Vector3(1.1f, 3.6f, 1.1f));
            AddPillarObstacle(gateGo.transform, "GateObstacleR", new Vector3( 2.35f, 1.8f, 0f), new Vector3(1.1f, 3.6f, 1.1f));

            // 3.8 Уютные пропсы: скамейки, бочки, заборы
            PlaceModel(buildingsRoot.transform, "WoodenBench",   new Vector3( 8.8f, 0f, 5.2f), 152f, Vector3.one, mats, true);
            PlaceModel(buildingsRoot.transform, "WoodenBench",   new Vector3(-3.0f, 0f, 2.2f),  35f, Vector3.one, mats, true);
            PlaceModel(buildingsRoot.transform, "BarrelCluster", new Vector3(-6.0f, 0f, 9.6f),  25f, Vector3.one, mats, true);
            PlaceModel(buildingsRoot.transform, "BarrelCluster", new Vector3(16.8f, 0f, 7.6f), -40f, Vector3.one, mats, true);
            PlaceModel(buildingsRoot.transform, "BarrelCluster", new Vector3( 5.0f, 0f, 11.4f), 10f, Vector3.one, mats, true);

            // Заборы по краю огородов / границ деревни
            PlaceModel(buildingsRoot.transform, "FenceSection", new Vector3(-16.5f, 0f,  5.5f), 90f, Vector3.one, mats, true);
            PlaceModel(buildingsRoot.transform, "FenceSection", new Vector3(-16.5f, 0f,  8.6f), 90f, Vector3.one, mats, true);
            PlaceModel(buildingsRoot.transform, "FenceSection", new Vector3(-7.0f,  0f, -18.5f), 0f, Vector3.one, mats, true);
            PlaceModel(buildingsRoot.transform, "FenceSection", new Vector3( 7.0f,  0f, -18.5f), 0f, Vector3.one, mats, true);
            PlaceModel(buildingsRoot.transform, "FenceSection", new Vector3(10.2f,  0f, -18.5f), 0f, Vector3.one, mats, true);

            // 3.9 Деревья — живое зелёное обрамление по периметру деревни
            var treePlacements = new (string model, Vector3 pos, float rot, float scale)[]
            {
                ("StylizedTree", new Vector3(-16.5f, 0f,  13.5f),  20f, 1.15f),
                ("PineTree",     new Vector3(-21.5f, 0f,   8.5f),  45f, 1.10f),
                ("StylizedTree", new Vector3(-22.0f, 0f,  -8.5f), 110f, 1.05f),
                ("PineTree",     new Vector3(-17.5f, 0f, -16.0f),  15f, 1.20f),
                ("StylizedTree", new Vector3( -5.2f, 0f,  15.5f),  70f, 1.00f),
                ("PineTree",     new Vector3(  8.5f, 0f,  16.2f),  30f, 1.15f),
                ("StylizedTree", new Vector3( 20.5f, 0f,  13.5f), 140f, 1.12f),
                ("PineTree",     new Vector3( 21.5f, 0f,   3.0f),  80f, 1.05f),
                ("StylizedTree", new Vector3( 15.5f, 0f,  -5.5f),  55f, 1.08f),
                ("PineTree",     new Vector3( 17.5f, 0f, -14.0f), 125f, 1.18f),
                ("StylizedTree", new Vector3(  9.2f, 0f, -14.2f), 200f, 0.95f),
                ("PineTree",     new Vector3( -8.5f, 0f, -22.0f),  10f, 1.15f),
                ("StylizedTree", new Vector3( 13.0f, 0f, -21.5f),  90f, 1.05f),
            };
            foreach (var tp in treePlacements)
                PlaceModel(buildingsRoot.transform, tp.model, tp.pos, tp.rot, Vector3.one * tp.scale, mats, true);

            // --- 4. Уличные фонари с тёплыми PointLight (включаются автоматически вечером!) ---
            var lanternLights = new List<Light>();
            var lanternSpots = new (Vector3 pos, float rot)[]
            {
                (new Vector3(-5.8f, 0f,  5.0f),  -20f), // У перекрёстка к лавке
                (new Vector3( 6.8f, 0f,  4.8f),   25f), // У дороги к таверне
                (new Vector3(-7.4f, 0f, -3.5f),  -90f), // Западный край рынка
                (new Vector3( 7.6f, 0f, -3.5f),   90f), // Восточный край рынка
                (new Vector3(-13.8f, 0f, 0.8f),  180f), // У дома торговца
                (new Vector3( 3.6f, 0f, -13.0f),  90f), // У дороги к воротам
                (new Vector3(-3.6f, 0f, -13.0f), -90f), // Напротив у ворот
            };
            for (int i = 0; i < lanternSpots.Length; i++)
            {
                var lp = PlaceModel(lightsRoot.transform, "StreetLantern", lanternSpots[i].pos, lanternSpots[i].rot, Vector3.one, mats, true);
                lp.name = $"StreetLantern_{i + 1}";
                var ptGo = new GameObject("LanternPointLight");
                ptGo.transform.SetParent(lp.transform, false);
                ptGo.transform.localPosition = new Vector3(0f, 2.95f, -0.52f);
                var light = ptGo.AddComponent<Light>();
                light.type = LightType.Point;
                light.color = VillagePalette.LanternNight;
                light.intensity = 9.0f;
                light.range = 10.5f;
                light.shadows = LightShadows.None;
                lanternLights.Add(light);
            }

            // --- 5. Индикатор работы лавки Бориса («ОТКРЫТО» / «ЗАКРЫТО») + дым из трубы дома ---
            var (openBanner, closedBanner, shopLight) = BuildShopStatusProps(shopGo.transform, boldFont, mats);
            var chimneySmoke = BuildChimneySmoke(houseGo.transform);

            // --- 6. Точки интереса (LocationPoint) ---
            CreateLocation(pointsRoot.transform, "MerchantHouse",   "Дом торговца Бориса",  new Vector3(-14.6f, 0f, -2.5f),  90f);
            CreateLocation(pointsRoot.transform, "MerchantShop",    "Лавка торговца",       new Vector3( -8.5f, 0f,  6.2f), 190f);
            CreateLocation(pointsRoot.transform, "MarketFruits",    "Рынок (фрукты)",       new Vector3( -4.0f, 0f, -6.2f),   0f);
            CreateLocation(pointsRoot.transform, "MarketPottery",   "Рынок (посуда/сыр)",   new Vector3(  4.0f, 0f, -6.2f),   0f);
            CreateLocation(pointsRoot.transform, "MarketCenter",    "Рыночная площадь",     new Vector3(  0.0f, 0f, -4.2f), 180f);
            CreateLocation(pointsRoot.transform, "TownWellSpot",    "Площадь у колодца",    new Vector3(  2.4f, 0f,  0.6f), -65f);
            CreateLocation(pointsRoot.transform, "BakeryFront",     "Пекарня Анны",         new Vector3(  1.2f, 0f,  8.6f), 180f);
            CreateLocation(pointsRoot.transform, "BakerHome",       "Дом пекаря",           new Vector3(  4.6f, 0f,  9.5f), 180f);
            CreateLocation(pointsRoot.transform, "TavernPorch",     "Крыльцо таверны",      new Vector3( 11.6f, 0f,  6.1f), 152f);
            CreateLocation(pointsRoot.transform, "TavernBench",     "Скамейка у таверны",   new Vector3(  9.2f, 0f,  4.0f), 140f);
            CreateLocation(pointsRoot.transform, "TavernWatchSpot", "Дозор у таверны",      new Vector3(  6.8f, 0f,  5.6f), 120f);
            CreateLocation(pointsRoot.transform, "GuardTowerPost",  "Сторожевая башня",     new Vector3(-10.2f, 0f, -10.5f), 45f);
            CreateLocation(pointsRoot.transform, "VillageGatePost", "Южные ворота деревни", new Vector3(  0.0f, 0f, -15.5f),  0f);

            // --- 7. Запекаем Unity NavMesh (AI Navigation 2.0 NavMeshSurface!) ---
            var navSurface = worldRoot.AddComponent<NavMeshSurface>();
            navSurface.collectObjects = CollectObjects.Children;
            navSurface.useGeometry = NavMeshCollectGeometry.PhysicsColliders;
            navSurface.layerMask = ~0;
            navSurface.BuildNavMesh();

            if (navSurface.navMeshData != null)
            {
                string navAssetPath = $"{DataDir}/VillageNavMesh.asset";
                AssetDatabase.DeleteAsset(navAssetPath);
                AssetDatabase.CreateAsset(navSurface.navMeshData, navAssetPath);
                EditorUtility.SetDirty(navSurface);
            }

            // --- 8. Основная камера + URP Post-Processing (ACES, Bloom, Vignette, ColorAdjustments) ---
            var camGo = new GameObject("Main Camera") { tag = "MainCamera" };
            var cam = camGo.AddComponent<Camera>();
            cam.fieldOfView = 42f;
            cam.nearClipPlane = 0.2f;
            cam.farClipPlane = 220f;
            cam.allowHDR = true;
            var urpCamData = camGo.AddComponent<UniversalAdditionalCameraData>();
            urpCamData.renderPostProcessing = true;
            urpCamData.antialiasing = AntialiasingMode.FastApproximateAntialiasing;

            var camCtrl = camGo.AddComponent<VillageCameraController>();

            // Global URP Volume
            var volumeGo = new GameObject("GlobalPostProcessVolume");
            volumeGo.transform.SetParent(systemsRoot.transform);
            var volume = volumeGo.AddComponent<Volume>();
            volume.isGlobal = true;
            var profile = CreatePostProcessProfile($"{DataDir}/VillagePostProcess.asset");
            volume.sharedProfile = profile;

            // --- 9. Солнце + Системы времени, освещения, реестра локаций и телеметрии ---
            var sunGo = new GameObject("SunLight");
            sunGo.transform.SetParent(systemsRoot.transform);
            var sun = sunGo.AddComponent<Light>();
            sun.type = LightType.Directional;
            sun.shadows = LightShadows.Soft;
            sun.shadowStrength = 0.72f;
            sun.color = VillagePalette.SunDay;
            sun.intensity = 1.25f;
            sunGo.transform.rotation = Quaternion.Euler(42f, 28f, 0f);

            var clock = systemsRoot.AddComponent<GameClock>();
            clock.startHour = 8.25f;
            clock.realSecondsPerGameDay = 120f;
            clock.timeMultiplier = 1f;

            var registry = systemsRoot.AddComponent<LocationRegistry>();

            var lighting = systemsRoot.AddComponent<DayNightLighting>();
            lighting.clock = clock;
            lighting.sunLight = sun;
            lighting.mainCamera = cam;
            lighting.streetLanternLights = lanternLights;
            lighting.windowGlowMaterial = mats["Mat_WindowGlow"];
            lighting.lanternGlowMaterial = mats["Mat_LanternGlow"];
            lighting.shopCounterLight = shopLight;
            lighting.shopOpenBanner = openBanner;
            lighting.shopClosedBanner = closedBanner;
            lighting.houseChimneySmoke = chimneySmoke;

            var telemetry = systemsRoot.AddComponent<SimulationTelemetry>();
            telemetry.clock = clock;

            // --- 10. Создаём 3 живых NPC и подключаем их к NavMesh + расписаниям + бейджам ---
            var borisAgent = CreateNpc(npcsRoot.transform, "MerchantBoris", "NpcMerchant", borisSchedule,
                new Vector3(-8.6f, 0f, 6.7f), clock, registry, lighting, mats, boldFont);
            var annaAgent = CreateNpc(npcsRoot.transform, "BakerAnna", "NpcBaker", annaSchedule,
                new Vector3(1.2f, 0f, 9.2f), clock, registry, lighting, mats, boldFont);
            var ivanAgent = CreateNpc(npcsRoot.transform, "GuardIvan", "NpcGuard", ivanSchedule,
                new Vector3(1.8f, 0f, 1.0f), clock, registry, lighting, mats, boldFont);

            camCtrl.followTarget = borisAgent.transform;
            camCtrl.SetOverview(immediate: true);

            telemetry.agents = new List<NpcScheduleAgent> { borisAgent, annaAgent, ivanAgent };

            // --- 11. HUD-контроллер ---
            var hud = systemsRoot.AddComponent<VillageHudController>();
            hud.clock = clock;
            hud.lighting = lighting;
            hud.cameraController = camCtrl;
            hud.agents = new List<NpcScheduleAgent> { borisAgent, annaAgent, ivanAgent };
            hud.regularFont = regularFont;
            hud.boldFont = boldFont;

            // Применяем начальное освещение (08:15 — тёплое солнечное утро!)
            lighting.SetShopOpen(true);
            lighting.ApplyForHour(clock.startHour);
        }

        private static VolumeProfile CreatePostProcessProfile(string assetPath)
        {
            var profile = AssetDatabase.LoadAssetAtPath<VolumeProfile>(assetPath);
            if (profile == null)
            {
                profile = ScriptableObject.CreateInstance<VolumeProfile>();
                AssetDatabase.CreateAsset(profile, assetPath);
            }
            profile.components.Clear();

            var tone = profile.Add<Tonemapping>(true);
            tone.mode.overrideState = true;
            tone.mode.value = TonemappingMode.ACES;

            var bloom = profile.Add<Bloom>(true);
            bloom.threshold.overrideState = true;
            bloom.threshold.value = 1.05f;
            bloom.intensity.overrideState = true;
            bloom.intensity.value = 0.35f;
            bloom.scatter.overrideState = true;
            bloom.scatter.value = 0.65f;

            var vignette = profile.Add<Vignette>(true);
            vignette.intensity.overrideState = true;
            vignette.intensity.value = 0.22f;
            vignette.smoothness.overrideState = true;
            vignette.smoothness.value = 0.45f;

            var colorAdj = profile.Add<ColorAdjustments>(true);
            colorAdj.saturation.overrideState = true;
            colorAdj.saturation.value = 8f;
            colorAdj.contrast.overrideState = true;
            colorAdj.contrast.value = 6f;

            EditorUtility.SetDirty(profile);
            AssetDatabase.SaveAssets();
            return profile;
        }

        private static GameObject CreateWalkableBox(Transform parent, string name, Vector3 pos, Vector3 scale, Material mat)
        {
            var go = GameObject.CreatePrimitive(PrimitiveType.Cube);
            go.name = name;
            go.transform.SetParent(parent, false);
            go.transform.position = pos;
            go.transform.localScale = scale;
            go.isStatic = true;
            go.GetComponent<Renderer>().sharedMaterial = mat;
            return go;
        }

        private static GameObject PlaceModel(
            Transform parent, string modelName, Vector3 pos, float rotY, Vector3 scale,
            Dictionary<string, Material> mats, bool addBlockingCollider)
        {
            string path = $"{ModelsDir}/{modelName}.fbx";
            var prefab = AssetDatabase.LoadAssetAtPath<GameObject>(path);
            GameObject instance;
            if (prefab != null)
            {
                instance = (GameObject)PrefabUtility.InstantiatePrefab(prefab, parent);
            }
            else
            {
                Debug.LogWarning($"[VillageSceneBuilder] Model not found: {path}, using placeholder.");
                instance = GameObject.CreatePrimitive(PrimitiveType.Cube);
                instance.transform.SetParent(parent, false);
            }

            instance.name = modelName;
            instance.transform.position = pos;
            instance.transform.rotation = Quaternion.Euler(0f, rotY, 0f);
            instance.transform.localScale = scale;
            instance.isStatic = true;

            // Гарантируем, что нигде нет Default-Material
            ApplyPaletteMaterialsRecursively(instance, mats);

            if (addBlockingCollider)
            {
                var bounds = CalculateWorldBounds(instance);
                var colGo = new GameObject("NavObstacleBox");
                colGo.transform.SetParent(instance.transform, false);
                colGo.transform.position = bounds.center;
                colGo.transform.rotation = Quaternion.identity;
                var box = colGo.AddComponent<BoxCollider>();
                // Делаем коллайдер чуть компактнее крыши/навеса, чтобы NPC могли подходить близко к прилавкам
                box.size = new Vector3(bounds.size.x * 0.84f, bounds.size.y, bounds.size.z * 0.84f);
                var mod = colGo.AddComponent<NavMeshModifier>();
                mod.overrideArea = true;
                mod.area = 1; // Not Walkable
            }

            return instance;
        }

        private static void AddPillarObstacle(Transform parent, string name, Vector3 localPos, Vector3 size)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            var box = go.AddComponent<BoxCollider>();
            box.size = size;
            var mod = go.AddComponent<NavMeshModifier>();
            mod.overrideArea = true;
            mod.area = 1; // Not Walkable
        }

        private static (GameObject openBanner, GameObject closedBanner, Light shopLight) BuildShopStatusProps(
            Transform shopTransform, Font boldFont, Dictionary<string, Material> mats)
        {
            // Локальная точка перед витриной лавки (фасад по -Z после FBX-экспорта)
            var lightGo = new GameObject("ShopCounterLight");
            lightGo.transform.SetParent(shopTransform, false);
            lightGo.transform.localPosition = new Vector3(0.9f, 2.35f, -2.85f);
            var pt = lightGo.AddComponent<Light>();
            pt.type = LightType.Point;
            pt.color = VillagePalette.LanternNight;
            pt.intensity = 5.5f;
            pt.range = 6.5f;

            // Табличка «ОТКРЫТО» / «ЗАКРЫТО» над козырьком лавки (фасад лавки смотрит по -Z)
            var openGo = CreateWorldSign(shopTransform, "Sign_OPEN", "ЛАВКА ОТКРЫТА",
                VillagePalette.UiAccentGreen, new Vector3(0.95f, 3.65f, -2.55f), boldFont);
            var closedGo = CreateWorldSign(shopTransform, "Sign_CLOSED", "ЛАВКА ЗАКРЫТА",
                VillagePalette.UiAccentRed, new Vector3(0.95f, 3.65f, -2.55f), boldFont);
            closedGo.SetActive(false);

            return (openGo, closedGo, pt);
        }

        private static GameObject CreateWorldSign(
            Transform parent, string name, string label, Color accent, Vector3 localPos, Font font)
        {
            var go = new GameObject(name);
            go.transform.SetParent(parent, false);
            go.transform.localPosition = localPos;
            // Canvas по умолчанию читается со стороны -Z (лицом к наблюдателю перед лавкой!)
            go.transform.localRotation = Quaternion.identity;
            go.transform.localScale = Vector3.one * 0.011f;

            var canvas = go.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.WorldSpace;
            var r = canvas.GetComponent<RectTransform>();
            r.sizeDelta = new Vector2(220f, 48f);

            var bg = new GameObject("Bg");
            bg.transform.SetParent(go.transform, false);
            var img = bg.AddComponent<Image>();
            img.color = VillagePalette.UiPanelBg;
            var br = bg.GetComponent<RectTransform>();
            br.anchorMin = Vector2.zero;
            br.anchorMax = Vector2.one;
            br.offsetMin = Vector2.zero;
            br.offsetMax = Vector2.zero;

            var outline = bg.AddComponent<Outline>();
            outline.effectColor = accent;
            outline.effectDistance = new Vector2(3f, -3f);

            var txtGo = new GameObject("Txt");
            txtGo.transform.SetParent(bg.transform, false);
            var txt = txtGo.AddComponent<Text>();
            txt.font = font != null ? font : Resources.GetBuiltinResource<Font>("LegacyRuntime.ttf");
            txt.text = label;
            txt.fontSize = 20;
            txt.fontStyle = FontStyle.Bold;
            txt.color = accent;
            txt.alignment = TextAnchor.MiddleCenter;
            var tr = txt.GetComponent<RectTransform>();
            tr.anchorMin = Vector2.zero;
            tr.anchorMax = Vector2.one;
            tr.offsetMin = Vector2.zero;
            tr.offsetMax = Vector2.zero;

            return go;
        }

        private static ParticleSystem BuildChimneySmoke(Transform houseTransform)
        {
            var smokeGo = new GameObject("ChimneySmoke");
            smokeGo.transform.SetParent(houseTransform, false);
            smokeGo.transform.localPosition = new Vector3(-1.55f, 5.75f, 0.75f);

            var ps = smokeGo.AddComponent<ParticleSystem>();
            var main = ps.main;
            main.startLifetime = 3.2f;
            main.startSpeed = 0.85f;
            main.startSize = 0.45f;
            main.startColor = new Color(VillagePalette.Plaster.r, VillagePalette.Plaster.g, VillagePalette.Plaster.b, 0.55f);
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.playOnAwake = false;

            var emission = ps.emission;
            emission.rateOverTime = 4.5f;

            var shape = ps.shape;
            shape.shapeType = ParticleSystemShapeType.Cone;
            shape.angle = 12f;
            shape.radius = 0.22f;

            var rend = smokeGo.GetComponent<ParticleSystemRenderer>();
            var mat = AssetDatabase.LoadAssetAtPath<Material>($"{MaterialsDir}/Mat_Plaster.mat");
            if (mat != null) rend.sharedMaterial = mat;

            ps.Stop();
            return ps;
        }

        private static void CreateLocation(Transform parent, string id, string displayName, Vector3 pos, float rotY)
        {
            var go = new GameObject($"Loc_{id}");
            go.transform.SetParent(parent, false);
            go.transform.position = pos;
            go.transform.rotation = Quaternion.Euler(0f, rotY, 0f);
            var lp = go.AddComponent<LocationPoint>();
            lp.locationId = id;
            lp.displayName = displayName;
            lp.arrivalRadius = 0.75f;
        }

        private static NpcScheduleAgent CreateNpc(
            Transform parent, string name, string modelName, DailyScheduleAsset schedule,
            Vector3 startPos, GameClock clock, LocationRegistry registry, DayNightLighting lighting,
            Dictionary<string, Material> mats, Font badgeFont)
        {
            var root = new GameObject(name);
            root.transform.SetParent(parent, false);
            root.transform.position = startPos;

            // NavMeshAgent с аккуратным радиусом обхода
            var nav = root.AddComponent<NavMeshAgent>();
            nav.speed = 3.2f;
            nav.angularSpeed = 360f;
            nav.acceleration = 14f;
            nav.stoppingDistance = 0.45f;
            nav.radius = 0.42f;
            nav.height = 1.85f;
            nav.obstacleAvoidanceType = ObstacleAvoidanceType.HighQualityObstacleAvoidance;

            // Визуальная 3D-модель из Blender (сохраняем нативный поворот FBX из Blender Z-up -> Unity Y-up!)
            var visualHolder = new GameObject("Visual");
            visualHolder.transform.SetParent(root.transform, false);
            var modelAsset = AssetDatabase.LoadAssetAtPath<GameObject>($"{ModelsDir}/{modelName}.fbx");
            if (modelAsset != null)
            {
                var inst = (GameObject)PrefabUtility.InstantiatePrefab(modelAsset, visualHolder.transform);
                inst.transform.localPosition = Vector3.zero;
                ApplyPaletteMaterialsRecursively(inst, mats);
            }

            // Главный скрипт расписания и FSM
            var agent = root.AddComponent<NpcScheduleAgent>();
            agent.schedule = schedule;
            agent.clock = clock;
            agent.locationRegistry = registry;
            agent.worldLighting = lighting;

            // Процедурный аниматор
            var anim = root.AddComponent<NpcProceduralAnimator>();
            anim.scheduleAgent = agent;
            anim.navAgent = nav;

            // Плавающий бейдж состояния над головой
            var badge = root.AddComponent<NpcWorldBadge>();
            badge.Build(agent, badgeFont);

            // Сохраняем как префаб в Assets/_Project/Prefabs/
            PrefabUtility.SaveAsPrefabAsset(root, $"{PrefabsDir}/{name}.prefab");

            return agent;
        }

        private static void ApplyPaletteMaterialsRecursively(GameObject go, Dictionary<string, Material> mats)
        {
            var renderers = go.GetComponentsInChildren<Renderer>(true);
            foreach (var r in renderers)
            {
                var shared = r.sharedMaterials;
                bool modified = false;
                for (int i = 0; i < shared.Length; i++)
                {
                    if (shared[i] != null && mats.TryGetValue(shared[i].name, out var mapped))
                    {
                        shared[i] = mapped;
                        modified = true;
                    }
                    else if (shared[i] == null || shared[i].name.Contains("Default"))
                    {
                        shared[i] = mats["Mat_Plaster"];
                        modified = true;
                    }
                }
                if (modified) r.sharedMaterials = shared;
            }
        }

        private static Bounds CalculateWorldBounds(GameObject go)
        {
            var renderers = go.GetComponentsInChildren<Renderer>(true);
            if (renderers.Length == 0) return new Bounds(go.transform.position, Vector3.one);
            var b = renderers[0].bounds;
            for (int i = 1; i < renderers.Length; i++) b.Encapsulate(renderers[i].bounds);
            return b;
        }
    }
}
