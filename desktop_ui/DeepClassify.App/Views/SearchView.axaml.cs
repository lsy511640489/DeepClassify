using Avalonia;
using Avalonia.Controls;
using Avalonia.Input;
using Avalonia.Interactivity;
using DeepClassify.App.Models;
using DeepClassify.App.ViewModels;

namespace DeepClassify.App.Views;

public partial class SearchView : UserControl
{
    public SearchView()
    {
        InitializeComponent();
        SearchBox.KeyDown += (_, e) =>
        {
            if (e.Key == Key.Enter && DataContext is SearchViewModel vm)
            {
                vm.SearchCommand.Execute(null);
                e.Handled = true;
            }
        };
    }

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
