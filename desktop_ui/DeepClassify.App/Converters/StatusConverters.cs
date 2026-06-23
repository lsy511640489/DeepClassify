using System.Globalization;
using Avalonia.Data.Converters;
using Avalonia.Media;
using DeepClassify.App.Services;

namespace DeepClassify.App.Converters;

public class StatusColorConverter : IValueConverter
{
    public object? Convert(object? value, Type targetType, object? parameter, CultureInfo culture)
    {
        var status = value as string;
        var c = status switch
        {
            "ready" => ThemeService.Accent,
            "processing" => Color.Parse("#2563eb"),
            "detected" => Color.Parse("#f59e0b"),
            "error" => Color.Parse("#dc2626"),
            _ => Color.Parse("#94a3b8"),
        };
        return new SolidColorBrush(c);
    }

    public object? ConvertBack(object? value, Type targetType, object? parameter, CultureInfo culture) => null;
}

public class StatusBgConverter : IValueConverter
{
    public object? Convert(object? value, Type targetType, object? parameter, CultureInfo culture)
    {
        var status = value as string;
        var c = status switch
        {
            "ready" => Color.Parse("#f0fdf4"),
            "processing" => Color.Parse("#eff6ff"),
            "detected" => Color.Parse("#fffbeb"),
            "error" => Color.Parse("#fef2f2"),
            _ => Color.Parse("#f8fafc"),
        };
        return new SolidColorBrush(c);
    }

    public object? ConvertBack(object? value, Type targetType, object? parameter, CultureInfo culture) => null;
}

public class StatusLabelConverter : IValueConverter
{
    public object? Convert(object? value, Type targetType, object? parameter, CultureInfo culture)
    {
        var status = value as string;
        return status switch
        {
            "ready" => "✅ 已完成",
            "processing" => "⏳ 处理中",
            "detected" => "🔍 待分类",
            "error" => "❌ 失败",
            _ => status ?? "未知",
        };
    }

    public object? ConvertBack(object? value, Type targetType, object? parameter, CultureInfo culture) => null;
}
