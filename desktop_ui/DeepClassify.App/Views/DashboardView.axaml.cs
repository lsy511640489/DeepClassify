using Avalonia.Controls;
using Avalonia.Interactivity;
using DeepClassify.App.Models;
using DeepClassify.App.Services;
using DeepClassify.App.ViewModels;

namespace DeepClassify.App.Views;

public partial class DashboardView : UserControl
{
    public DashboardView() => InitializeComponent();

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
        if (VisualRoot is not MainWindow mw) return;
        if (mw.DataContext is not MainViewModel mainVm) return;

        mainVm.NavigateToProject(item.Id);

        // Clear selection immediately so user can re-click same item later
        if (sender is ListBox lb)
            lb.SelectedItem = null;
    }
}
