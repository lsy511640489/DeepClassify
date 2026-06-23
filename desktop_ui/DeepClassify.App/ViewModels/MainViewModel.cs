using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using DeepClassify.App.Services;

namespace DeepClassify.App.ViewModels;

public partial class MainViewModel : ViewModelBase
{
    private readonly ApiClient _api = new();
    [ObservableProperty] private ViewModelBase _currentView;
    private ViewModelBase? _previousView;

    public MainViewModel() => CurrentView = new DashboardViewModel(_api);

    [RelayCommand] private void Navigate(string page)
    {
        _previousView = CurrentView;
        CurrentView = page switch
        {
            "dashboard" => new DashboardViewModel(_api),
            "browse" => new BrowseViewModel(_api),
            "search" => new SearchViewModel(_api),
            "settings" => new SettingsViewModel(_api),
            _ => CurrentView
        };
    }

    public void NavigateToProject(string projectId)
    {
        _previousView = CurrentView;
        var vm = new ProjectDetailViewModel(_api, projectId);
        vm.GoBackRequested += () => CurrentView = _previousView ?? new DashboardViewModel(_api);
        CurrentView = vm;
    }

    public void GoBack()
    {
        if (_previousView != null)
            CurrentView = _previousView;
    }
}
