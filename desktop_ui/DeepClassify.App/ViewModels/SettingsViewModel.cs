using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using DeepClassify.App.Models;
using DeepClassify.App.Services;

namespace DeepClassify.App.ViewModels;

public partial class SettingsViewModel : ViewModelBase
{
    private readonly ApiClient _api;
    [ObservableProperty] private string _reindexStatus = "";
    [ObservableProperty] private bool _pinkMode;
    [ObservableProperty] private string _apiKey = "";
    [ObservableProperty] private string _model = "deepseek-chat";
    [ObservableProperty] private string _baseUrl = "https://api.deepseek.com";

    public SettingsViewModel(ApiClient api)
    {
        _api = api;
        _pinkMode = ThemeService.IsPinkMode;
        _ = LoadConfig();
    }

    private async Task LoadConfig()
    {
        try
        {
            var cfg = await _api.GetLlmConfig();
            if (cfg != null)
            {
                ApiKey = cfg.ApiKey;
                Model = cfg.Model;
                BaseUrl = cfg.BaseUrl;
            }
        }
        catch { }
    }

    partial void OnPinkModeChanged(bool value) => ThemeService.SetPinkMode(value);

    [RelayCommand]
    private async Task SaveConfig()
    {
        try
        {
            await _api.SaveLlmConfig(new LlmConfig("deepseek", ApiKey, Model, BaseUrl));
            ReindexStatus = "LLM配置已保存";
        }
        catch { ReindexStatus = "保存失败"; }
    }

    [RelayCommand]
    private async Task ReindexAsync()
    {
        ReindexStatus = "重建中...";
        try { await _api.Reindex(); ReindexStatus = "完成"; }
        catch { ReindexStatus = "失败"; }
    }

    [RelayCommand]
    private async Task ResetVectors()
    {
        ReindexStatus = "清空向量并重建中...";
        try { await _api.ResetVectors(); ReindexStatus = "完成"; }
        catch { ReindexStatus = "失败"; }
    }
}
