using Avalonia;
using Avalonia.Controls;
using Avalonia.Interactivity;
using DeepClassify.App.Models;
using DeepClassify.App.ViewModels;

namespace DeepClassify.App.Views;

public partial class SearchView : UserControl
{
    public SearchView() => InitializeComponent();

    private void OnResultClicked(object? sender, RoutedEventArgs e)
    {
        if (sender is Control { DataContext: SearchResultItem item }
            && TopLevel.GetTopLevel(this) is MainWindow mw
            && mw.DataContext is MainViewModel vm)
        {
            vm.NavigateToProject(item.ProjectId);
        }
    }
}
