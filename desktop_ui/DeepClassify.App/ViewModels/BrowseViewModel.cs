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
    [ObservableProperty] private TreeNode? _selectedTreeItem;

    public BrowseViewModel(ApiClient api) { _api = api; _ = LoadAsync(); }

    private async Task LoadAsync()
    {
        try
        {
            var items = await _api.GetDocsTree();
            Tree = new ObservableCollection<TreeNode>(items);
        }
        catch { }
    }

    partial void OnSelectedTreeItemChanged(TreeNode? value)
    {
        if (value?.Path != null)
            _ = SelectFile(value.Path);
    }

    [RelayCommand]
    private async Task SelectFile(string? path)
    {
        if (path == null) return;
        SelectedPath = path;
        try
        {
            MdContent = await _api.ReadDocFile(path);
            IsViewingFile = true;
        }
        catch { }
    }

    [RelayCommand]
    private void GoBack()
    {
        IsViewingFile = false;
        SelectedPath = null;
        MdContent = null;
        SelectedTreeItem = null;
    }
}
