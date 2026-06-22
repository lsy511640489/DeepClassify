using System.Collections.ObjectModel;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using DeepClassify.App.Models;
using DeepClassify.App.Services;

namespace DeepClassify.App.ViewModels;

public partial class SearchViewModel : ViewModelBase
{
    private readonly ApiClient _api;
    [ObservableProperty] private string _query = "";
    [ObservableProperty] private ObservableCollection<SearchResultItem> _results = [];
    [ObservableProperty] private int _total;
    [ObservableProperty] private int _elapsedMs;
    [ObservableProperty] private bool _isSearching;
    [ObservableProperty] private bool _hasSearched;

    public SearchViewModel(ApiClient api) => _api = api;

    [RelayCommand]
    private async Task SearchAsync()
    {
        if (string.IsNullOrWhiteSpace(Query)) return;
        IsSearching = true; HasSearched = true;
        try
        {
            var r = await _api.Search(Query);
            if (r != null)
            {
                Results = new ObservableCollection<SearchResultItem>(r.Results);
                Total = r.Total;
                ElapsedMs = r.SearchTimeMs;
            }
        }
        catch { Results.Clear(); }
        finally { IsSearching = false; }
    }
}
