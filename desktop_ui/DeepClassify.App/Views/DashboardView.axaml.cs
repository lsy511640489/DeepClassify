using Avalonia.Controls;
using DeepClassify.App.Services;
using DeepClassify.App.ViewModels;

namespace DeepClassify.App.Views;

public partial class DashboardView : UserControl
{
    public DashboardView() => InitializeComponent();
    protected override async void OnLoaded(Avalonia.Interactivity.RoutedEventArgs e)
    {
        base.OnLoaded(e);
        var api = new ApiClient();
        var graph = await api.GetGraph();
        if (graph != null)
        {
            var vm = new KnowledgeGraphViewModel();
            vm.LoadData(graph.Nodes);
            GraphView.DataContext = vm;
        }
    }
}
