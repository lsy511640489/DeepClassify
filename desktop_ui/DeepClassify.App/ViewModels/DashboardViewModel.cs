using System.Collections.ObjectModel;
using System.Net.Http.Json;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using DeepClassify.App.Models;
using DeepClassify.App.Services;

namespace DeepClassify.App.ViewModels;

public partial class DashboardViewModel : ViewModelBase
{
    private readonly ApiClient _api;
    [ObservableProperty] private Stats? _stats;
    [ObservableProperty] private ObservableCollection<ProjectItem> _projects = [];
    [ObservableProperty] private List<GraphNode> _graphNodes = [];
    [ObservableProperty] private bool _isLoading = true;
    [ObservableProperty] private string _registerPath = "";
    [ObservableProperty] private string _statusMsg = "";

    public DashboardViewModel(ApiClient api)
    {
        _api = api;
        _ = LoadAsync();
    }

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
}
