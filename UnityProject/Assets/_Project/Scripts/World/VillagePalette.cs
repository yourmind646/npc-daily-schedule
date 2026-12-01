using UnityEngine;
using GameAI.AI;

namespace GameAI.World
{
    /// <summary>
    /// Единый источник цветовой палитры сцены и интерфейса (Art Bible «Солнечный перекрёсток»).
    /// Все материалы, освещение, туман, бейджи и HUD берут цвета исключительно отсюда.
    /// </summary>
    public static class VillagePalette
    {
        // Окружение и архитектура (синхронизировано с Blender-моделями)
        public static readonly Color GrassMain      = Hex("#5B8752");
        public static readonly Color GrassSunlit    = Hex("#6F9B5E");
        public static readonly Color Cobblestone    = Hex("#B5A792");
        public static readonly Color CobbleCurb     = Hex("#8F826F");
        public static readonly Color DirtPath       = Hex("#9E8361");

        // Архитектурные материалы
        public static readonly Color Plaster        = Hex("#EFE2C9");
        public static readonly Color PlasterWarm    = Hex("#E3CFB0");
        public static readonly Color Timber         = Hex("#6E4B32");
        public static readonly Color TimberDark     = Hex("#472E1E");
        public static readonly Color Stone          = Hex("#9C9488");
        public static readonly Color StoneDark      = Hex("#6F6A63");
        public static readonly Color RoofTerracotta = Hex("#B84E35");
        public static readonly Color RoofBlue       = Hex("#3B6480");
        public static readonly Color RoofOchre      = Hex("#C98A2B");
        public static readonly Color RoofBrown      = Hex("#7C4D34");
        public static readonly Color AwningRed      = Hex("#C85A3A");
        public static readonly Color AwningBlue     = Hex("#3B6E8C");
        public static readonly Color AwningOchre    = Hex("#D99B2B");
        public static readonly Color AwningCream    = Hex("#F5EBDC");
        public static readonly Color WindowDay      = Hex("#4B5B6E");
        public static readonly Color WindowNight    = Hex("#FFBE55");
        public static readonly Color LanternDay     = Hex("#D8C9A8");
        public static readonly Color LanternNight   = Hex("#FFD166");
        public static readonly Color Iron           = Hex("#3A3D45");
        public static readonly Color Water          = Hex("#4A90A4");
        public static readonly Color FoliageMain    = Hex("#58874E");
        public static readonly Color FoliageLight   = Hex("#74A35D");
        public static readonly Color FoliagePine    = Hex("#3D6B48");
        public static readonly Color GoodsRed       = Hex("#C94438");
        public static readonly Color GoodsGold      = Hex("#E5A93C");
        public static readonly Color GoodsGreen     = Hex("#6A994E");
        public static readonly Color Bread          = Hex("#D49448");

        // Персонажи
        public static readonly Color Skin           = Hex("#F0C3A0");
        public static readonly Color HairBrown      = Hex("#5A3A28");
        public static readonly Color HairBlonde     = Hex("#D6A44B");
        public static readonly Color TunicCream     = Hex("#F3E8D4");
        public static readonly Color MerchantApron  = Hex("#C85A3A");
        public static readonly Color BakerDress     = Hex("#D99B2B");
        public static readonly Color BakerApron     = Hex("#FAF4E8");
        public static readonly Color GuardBlue      = Hex("#3B6E8C");
        public static readonly Color Steel          = Hex("#9AA5B1");
        public static readonly Color Boots          = Hex("#3E2A1E");
        public static readonly Color Gold           = Hex("#E6B33E");

        // Освещение и небо по времени суток
        public static readonly Color SunDawn        = Hex("#FFBA82");
        public static readonly Color SunDay         = Hex("#FFF1D6");
        public static readonly Color SunSunset      = Hex("#FF8E53");
        public static readonly Color MoonNight      = Hex("#7B95C4");

        public static readonly Color SkyDawn        = Hex("#E8A88A");
        public static readonly Color SkyDay         = Hex("#7EB6E0");
        public static readonly Color SkySunset      = Hex("#C96F63");
        public static readonly Color SkyNight       = Hex("#1A233A");

        public static readonly Color AmbientNightSky    = Hex("#243356");
        public static readonly Color AmbientDaySky      = Hex("#9EC6E8");
        public static readonly Color AmbientDayEquator  = Hex("#D9CFC0");
        public static readonly Color AmbientNightGround = Hex("#151A28");
        public static readonly Color AmbientDayGround   = Hex("#5D5040");

        // UI-палитра (тёплый пергамент + тёмный сланец + янтарный акцент)
        public static readonly Color UiPanelBg      = Hex("#1D2330", 0.88f);
        public static readonly Color UiPanelBorder  = Hex("#D4A857", 0.65f);
        public static readonly Color UiButtonBg     = Hex("#2C3547", 0.95f);
        public static readonly Color UiButtonActive = Hex("#C85A3A", 1.00f);
        public static readonly Color UiTextPrimary  = Hex("#F7EFE1");
        public static readonly Color UiTextMuted    = Hex("#C5BCB0");
        public static readonly Color UiAccentGold   = Hex("#F2B84B");
        public static readonly Color UiAccentGreen  = Hex("#6BBF72");
        public static readonly Color UiAccentBlue   = Hex("#68A8D8");
        public static readonly Color UiAccentRed    = Hex("#E06A54");

        public static Color GetStateAccent(NpcState state)
        {
            return state switch
            {
                NpcState.Sleeping         => Hex("#7C93C4"),
                NpcState.WakingUp         => Hex("#F2C97D"),
                NpcState.Traveling        => Hex("#68A8D8"),
                NpcState.OpeningShop      => Hex("#8FD175"),
                NpcState.WorkingAtShop    => Hex("#6BBF72"),
                NpcState.ShoppingAtMarket => Hex("#F2B84B"),
                NpcState.BakingBread      => Hex("#E89B48"),
                NpcState.Patrolling       => Hex("#5B8FB9"),
                NpcState.ClosingShop      => Hex("#D98659"),
                NpcState.RestingAtTavern  => Hex("#D46A6A"),
                NpcState.ReturningHome    => Hex("#9E8DC9"),
                _                         => Hex("#9AA5B1")
            };
        }

        public static Color Hex(string hex, float alpha = 1f)
        {
            ColorUtility.TryParseHtmlString(hex, out var c);
            c.a = alpha;
            return c;
        }
    }
}
