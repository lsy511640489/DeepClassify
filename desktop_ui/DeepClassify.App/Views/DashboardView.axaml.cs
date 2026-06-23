using Avalonia;
using Avalonia.Controls;
using Avalonia.Input;
using Avalonia.Interactivity;
using DeepClassify.App.Models;
using DeepClassify.App.Services;
using DeepClassify.App.ViewModels;

namespace DeepClassify.App.Views;

public partial class DashboardView : UserControl
{
    private readonly HashSet<string> _selectedPaths = [];

    public DashboardView() => InitializeComponent();

    private MainViewModel? GetMainVm()
    {
        var tl = TopLevel.GetTopLevel(this);
        return tl is MainWindow mw ? mw.DataContext as MainViewModel : null;
    }

    protected override async void OnLoaded(RoutedEventArgs e)
    {
        base.OnLoaded(e);
        try
        {
            var api = new ApiClient();
            var graph = await api.GetGraph();
            if (graph?.Nodes is { Count: > 0 })
            {
                var vm = new KnowledgeGraphViewModel();
                vm.LoadData(graph.Nodes);
                GraphView.DataContext = vm;
            }
        }
        catch { }
    }

    // Project list click → navigate to detail
    private void OnProjectSelected(object? sender, SelectionChangedEventArgs e)
    {
        if (e.AddedItems is not { Count: > 0 }) return;
        if (e.AddedItems[0] is not ProjectItem item) return;
        GetMainVm()?.NavigateToProject(item.Id);
        if (sender is ListBox lb) lb.SelectedItem = null;
    }

    // File browser item click → navigate into folder/drive
    private void OnBrowseItemClicked(object? sender, RoutedEventArgs e)
    {
        if (sender is Control { DataContext: BrowseItem item }
            && item.Type is "dir" or "drive" or "shortcut")
        {
            if (GetMainVm()?.CurrentView is DashboardViewModel dvm)
                dvm.BrowseFolderCommand.Execute(item.Path);
        }
    }

    // File browser checkbox → track selection
    private void OnBrowseItemChanged(object? sender, RoutedEventArgs e)
    {
        if (sender is CheckBox { DataContext: BrowseItem item, IsChecked: not null } cb)
        {
            if (cb.IsChecked.Value)
                _selectedPaths.Add(item.Path);
            else
                _selectedPaths.Remove(item.Path);
        }
    }

    // Register selected folders
    private async void OnRegisterSelected(object? sender, RoutedEventArgs e)
    {
        var mainVm = GetMainVm();
        if (mainVm?.CurrentView is not DashboardViewModel dvm) return;
        if (_selectedPaths.Count == 0) return;

        var paths = _selectedPaths.ToList();
        _selectedPaths.Clear();
        var total = paths.Count;
        var count = 0;

        for (int i = 0; i < total; i++)
        {
            dvm.StatusMsg = $"注册中... ({i + 1}/{total})";
            try
            {
                var api = new ApiClient();
                await api.RegisterProject(paths[i]);
                count++;
            }
            catch { }
        }

        dvm.StatusMsg = count > 0 ? $"已注册 {count}/{total} 个工程" : "注册失败";
        if (count > 0) await dvm.LoadProjects();
    }
}
