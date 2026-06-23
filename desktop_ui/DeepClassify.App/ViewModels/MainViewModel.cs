using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using DeepClassify.App.Services;

namespace DeepClassify.App.ViewModels;

public partial class MainViewModel : ViewModelBase
{
    private readonly ApiClient _api = new();
    [ObservableProperty] private ViewModelBase _currentView;
    public ChatViewModel ChatVm { get; }

    public MainViewModel()
    {
        ChatVm = new ChatViewModel(_api);
        CurrentView = new DashboardViewModel(_api);
    }

    [RelayCommand] private void Navigate(string page)
    {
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
        var vm = new ProjectDetailViewModel(_api, projectId);
        vm.GoBackRequested += () => CurrentView = new DashboardViewModel(_api);
        CurrentView = vm;
    }
}
