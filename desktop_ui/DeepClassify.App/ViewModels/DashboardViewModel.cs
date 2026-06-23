using System.Collections.ObjectModel;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using DeepClassify.App.Models;
using DeepClassify.App.Services;

namespace DeepClassify.App.ViewModels;

public partial class DashboardViewModel : ViewModelBase
{
    private readonly ApiClient _api;
    private System.Timers.Timer? _refreshTimer;
    [ObservableProperty] private Stats? _stats;
    [ObservableProperty] private ObservableCollection<ProjectItem> _projects = [];
    [ObservableProperty] private List<GraphNode> _graphNodes = [];
    [ObservableProperty] private bool _isLoading = true;
    [ObservableProperty] private string _registerPath = "";
    [ObservableProperty] private string _statusMsg = "";

    // File browser state
    [ObservableProperty] private bool _isBrowsing;
    [ObservableProperty] private string _currentBrowsePath = "";
    [ObservableProperty] private string _browseParentPath = "";
    [ObservableProperty] private ObservableCollection<BrowseItem> _browseItems = [];

    public DashboardViewModel(ApiClient api)
    {
        _api = api;
        _ = LoadAsync();
        _refreshTimer = new System.Timers.Timer(5000) { AutoReset = true };
        _refreshTimer.Elapsed += async (_, _) => await RefreshStats();
        _refreshTimer.Start();
    }

    private async Task RefreshStats()
    {
        try
        {
            var stats = await _api.GetStats();
            Avalonia.Threading.Dispatcher.UIThread.Post(() => Stats = stats);
        }
        catch { }
    }

    public void StopRefresh() => _refreshTimer?.Stop();

    [RelayCommand]
    private async Task ToggleBrowse()
    {
        IsBrowsing = !IsBrowsing;
        if (IsBrowsing)
            await LoadBrowseFolder(null);
    }

    [RelayCommand]
    private async Task BrowseFolder(string? path)
    {
        await LoadBrowseFolder(path);
    }

    [RelayCommand]
    private async Task BrowseParent()
    {
        await LoadBrowseFolder(
            string.IsNullOrEmpty(BrowseParentPath) ? null : BrowseParentPath);
    }

    private async Task LoadBrowseFolder(string? path)
    {
        var r = await _api.BrowseFolder(path);
        if (r == null) return;
        CurrentBrowsePath = r.Current;
        BrowseParentPath = r.Parent ?? "";
        BrowseItems = new ObservableCollection<BrowseItem>(
            r.Items.Where(i => i.Type != "file")
                   .OrderBy(i => i.Type != "dir" && i.Type != "drive")
                   .ThenBy(i => i.Name, StringComparer.OrdinalIgnoreCase));
    }

    [RelayCommand]
    private async Task RegisterAsync()
    {
        if (string.IsNullOrWhiteSpace(RegisterPath)) return;
        StatusMsg = "注册中...";
        try
        {
            await _api.RegisterProject(RegisterPath);
            StatusMsg = "已注册";
            RegisterPath = "";
            await LoadAsync();
        }
        catch (Exception e) { StatusMsg = $"失败: {e.Message}"; }
    }

    public async Task LoadProjects() => await LoadAsync();

    private async Task LoadAsync()
    {
        IsLoading = true;
        try
        {
            Stats = await _api.GetStats();
            var items = await _api.GetProjects();
            Projects = new ObservableCollection<ProjectItem>(items);
            var graph = await _api.GetGraph();
            if (graph != null) GraphNodes = graph.Nodes;
        }
        catch { }
        finally { IsLoading = false; }
    }
}
