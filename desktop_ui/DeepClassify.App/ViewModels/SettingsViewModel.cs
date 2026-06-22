using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using DeepClassify.App.Services;

namespace DeepClassify.App.ViewModels;

public partial class SettingsViewModel : ViewModelBase
{
    private readonly ApiClient _api;
    [ObservableProperty] private string _reindexStatus = "";
    [ObservableProperty] private bool _darkMode = true;

    public SettingsViewModel(ApiClient api) => _api = api;

    [RelayCommand]
    private async Task ReindexAsync()
    {
        ReindexStatus = "重建中...";
        try { await _api.Reindex(); ReindexStatus = "完成"; }
        catch { ReindexStatus = "失败"; }
    }
}
