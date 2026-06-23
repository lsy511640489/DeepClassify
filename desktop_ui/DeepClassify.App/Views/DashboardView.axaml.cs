using Avalonia;
using Avalonia.Controls;
using Avalonia.Interactivity;
using DeepClassify.App.Models;
using DeepClassify.App.Services;
using DeepClassify.App.ViewModels;

namespace DeepClassify.App.Views;

public partial class DashboardView : UserControl
{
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

    private void OnProjectSelected(object? sender, SelectionChangedEventArgs e)
    {
        if (e.AddedItems is not { Count: > 0 }) return;
        if (e.AddedItems[0] is not ProjectItem item) return;

        GetMainVm()?.NavigateToProject(item.Id);

        if (sender is ListBox lb)
            lb.SelectedItem = null;
    }
}
