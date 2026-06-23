using System.Text.Json;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using DeepClassify.App.Services;

namespace DeepClassify.App.ViewModels;

public partial class ProjectDetailViewModel : ViewModelBase
{
    private readonly ApiClient _api;
    private readonly string _projectId;
    [ObservableProperty] private string _projectName = "";
    [ObservableProperty] private string _originalPath = "";
    [ObservableProperty] private string _classificationPath = "";
    [ObservableProperty] private string _classificationReason = "";
    [ObservableProperty] private string _mdContent = "";
    [ObservableProperty] private bool _isEditing;
    [ObservableProperty] private string _editContent = "";
    [ObservableProperty] private bool _isConfirming;
    [ObservableProperty] private bool _isDeleting;

    public event Action? GoBackRequested;

    public ProjectDetailViewModel(ApiClient api, string projectId)
    {
        _api = api; _projectId = projectId; _ = LoadAsync();
    }

    private async Task LoadAsync()
    {
        try
        {
            var p = await _api.GetProject(_projectId);
            if (p == null) return;
            ProjectName = p.Name;
            OriginalPath = p.OriginalPath ?? "";
            if (p.Classification?.Path != null)
            {
                try
                {
                    var parts = JsonSerializer.Deserialize<List<string>>(p.Classification.Path);
                    ClassificationPath = parts != null ? string.Join(" > ", parts) : "";
                }
                catch { ClassificationPath = p.Classification.Path; }
            }
            ClassificationReason = p.Classification?.Reasoning ?? "";
            var doc = await _api.GetProjectDoc(_projectId);
            if (doc != null) MdContent = doc.Content;
        }
        catch { }
    }

    [RelayCommand] private async Task ReclassifyAsync()
    {
        try { await _api.ReclassifyProject(_projectId); await LoadAsync(); }
        catch { }
    }

    [RelayCommand]
    private void RequestDelete() => IsConfirming = true;

    [RelayCommand]
    private void CancelDelete() => IsConfirming = false;

    [RelayCommand]
    private async Task ConfirmDeleteAsync()
    {
        IsConfirming = false;
        IsDeleting = true;
        try
        {
            await _api.DeleteProject(_projectId);
        }
        catch { }
        GoBackRequested?.Invoke();
    }

    [RelayCommand]
    private void StartEdit()
    {
        EditContent = MdContent;
        IsEditing = true;
    }

    [RelayCommand]
    private void CancelEdit() => IsEditing = false;

    [RelayCommand]
    private async Task SaveEdit()
    {
        try
        {
            var doc = await _api.UpdateDoc(_projectId, EditContent);
            if (doc != null) MdContent = doc.Content;
            IsEditing = false;
        }
        catch { }
    }

    [RelayCommand]
    private void GoBack() => GoBackRequested?.Invoke();
}
