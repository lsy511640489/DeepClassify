using Avalonia;
using Avalonia.Controls;
using Avalonia.Input;
using Avalonia.Interactivity;
using Avalonia.VisualTree;
using DeepClassify.App.Models;
using DeepClassify.App.Services;
using DeepClassify.App.ViewModels;

namespace DeepClassify.App.Views;

public partial class DashboardView : UserControl
{
    public DashboardView()
    {
        InitializeComponent();
        BrowseListBox.AddHandler(InputElement.DoubleTappedEvent, OnBrowseDoubleTapped,
            RoutingStrategies.Bubble);
        BrowseListBox.AddHandler(InputElement.PointerPressedEvent, OnBrowsePointerPressed,
            RoutingStrategies.Bubble);
    }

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

    // File browser single-click → enter folder (without Ctrl modifier)
    private void OnBrowsePointerPressed(object? sender, PointerPressedEventArgs e)
    {
        if (e.KeyModifiers.HasFlag(KeyModifiers.Control)
            || e.KeyModifiers.HasFlag(KeyModifiers.Shift))
            return; // allow multi-select

        NavigateIntoFolder(e.Source as Visual, e);
    }

    // File browser double-click → enter folder
    private void OnBrowseDoubleTapped(object? sender, TappedEventArgs e)
        => NavigateIntoFolder(e.Source as Visual, e);

    private void NavigateIntoFolder(Visual? source, RoutedEventArgs e)
    {
        var el = source;
        while (el != null)
        {
            if (el is Control { DataContext: BrowseItem item } && item.Type == "dir")
            {
                if (GetMainVm()?.CurrentView is DashboardViewModel dvm)
                    dvm.BrowseFolderCommand.Execute(item.Path);
                e.Handled = true;
                return;
            }
            el = el.GetVisualParent();
        }
    }

    // Register selected folders
    private async void OnRegisterSelected(object? sender, RoutedEventArgs e)
    {
        var mainVm = GetMainVm();
        if (mainVm?.CurrentView is not DashboardViewModel dvm) return;

        var selected = new List<BrowseItem>();
        if (BrowseListBox.SelectedItems is null) return;
        foreach (var obj in BrowseListBox.SelectedItems)
        {
            if (obj is BrowseItem bi && bi.Type == "dir")
                selected.Add(bi);
        }
        if (selected.Count == 0) return;

        var count = 0;
        foreach (var item in selected)
        {
            if (item.Type != "dir") continue;
            try
            {
                var api = new ApiClient();
                await api.RegisterProject(item.Path);
                count++;
            }
            catch { }
        }

        dvm.StatusMsg = $"已注册 {count} 个工程";
        await dvm.LoadProjects(); // Refresh the project list

        // Clear selection
        BrowseListBox.SelectedItems.Clear();
    }
}
