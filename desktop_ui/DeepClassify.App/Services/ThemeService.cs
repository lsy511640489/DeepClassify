using Avalonia;
using Avalonia.Media;

namespace DeepClassify.App.Services;

public static class ThemeService
{
    public static readonly Color SkyBlue = Color.Parse("#0ea5e9");
    public static readonly Color SkyBlueLight = Color.Parse("#e0f2fe");
    public static readonly Color SkyBlueBg = Color.Parse("#f0f9ff");
    public static readonly Color Pink = Color.Parse("#ec4899");
    public static readonly Color PinkLight = Color.Parse("#fce7f3");
    public static readonly Color PinkBg = Color.Parse("#fdf2f8");

    public static bool IsPinkMode { get; private set; }

    public static Color Accent => IsPinkMode ? Pink : SkyBlue;
    public static Color AccentLight => IsPinkMode ? PinkLight : SkyBlueLight;
    public static Color AccentBg => IsPinkMode ? PinkBg : SkyBlueBg;

    public static event Action? ThemeChanged;

    public static void SetPinkMode(bool pink)
    {
        IsPinkMode = pink;
        if (Application.Current is { } app)
        {
            app.Resources["ThemeAccent"] = new SolidColorBrush(Accent);
            app.Resources["ThemeAccentLight"] = new SolidColorBrush(AccentLight);
            app.Resources["ThemeAccentBg"] = new SolidColorBrush(AccentBg);
        }
        ThemeChanged?.Invoke();
    }

    public static void Init()
    {
        if (Application.Current is { } app)
        {
            app.Resources["ThemeAccent"] = new SolidColorBrush(Accent);
            app.Resources["ThemeAccentLight"] = new SolidColorBrush(AccentLight);
            app.Resources["ThemeAccentBg"] = new SolidColorBrush(AccentBg);
        }
    }
}
