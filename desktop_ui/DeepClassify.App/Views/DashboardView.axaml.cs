using Avalonia.Controls;
using Avalonia.Input;
using DeepClassify.App.Models;
using DeepClassify.App.Services;
using DeepClassify.App.ViewModels;

namespace DeepClassify.App.Views;

public partial class DashboardView : UserControl
{
    public DashboardView() => InitializeComponent();

    protected override async void OnLoaded(Avalonia.Interactivity.RoutedEventArgs e)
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
        catch
        {
            // graph not available, leave empty
        }
    }

    private void OnProjectTapped(object? sender, TappedEventArgs e)
    {
        if (sender is Control { DataContext: ProjectItem item }
            && VisualRoot is MainWindow mainWindow
            && mainWindow.DataContext is MainViewModel mainVm)
        {
            mainVm.NavigateToProject(item.Id);
        }
    }
}
