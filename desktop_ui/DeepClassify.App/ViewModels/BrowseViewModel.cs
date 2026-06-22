using System.Collections.ObjectModel;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using DeepClassify.App.Models;
using DeepClassify.App.Services;

namespace DeepClassify.App.ViewModels;

public partial class BrowseViewModel : ViewModelBase
{
    private readonly ApiClient _api;
    [ObservableProperty] private ObservableCollection<TreeNode> _tree = [];
    [ObservableProperty] private string? _selectedPath;
    [ObservableProperty] private string? _mdContent;
    [ObservableProperty] private bool _isViewingFile;

    public BrowseViewModel(ApiClient api) { _api = api; _ = LoadAsync(); }

    private async Task LoadAsync()
    {
        var items = await _api.GetDocsTree();
        Tree = new ObservableCollection<TreeNode>(items);
    }

    [RelayCommand]
    private async Task SelectFile(string? path)
    {
        if (path == null) return;
        SelectedPath = path;
        MdContent = await _api.ReadDocFile(path);
        IsViewingFile = true;
    }

    [RelayCommand]
    private void GoBack()
    {
        IsViewingFile = false;
        SelectedPath = null;
        MdContent = null;
    }
}
