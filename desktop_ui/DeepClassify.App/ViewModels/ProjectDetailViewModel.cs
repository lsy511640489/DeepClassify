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
    [ObservableProperty] private string _classificationPath = "";
    [ObservableProperty] private string _classificationReason = "";
    [ObservableProperty] private string _mdContent = "";

    public ProjectDetailViewModel(ApiClient api, string projectId)
    {
        _api = api; _projectId = projectId; _ = LoadAsync();
    }

    private async Task LoadAsync()
    {
        var p = await _api.GetProject(_projectId);
        if (p == null) return;
        ProjectName = p.Name;
        if (p.Classification?.Path != null)
        {
            try
            {
                var parts = JsonSerializer.Deserialize<List<string>>(p.Classification.Path);
                ClassificationPath = parts != null ? string.Join(" › ", parts) : "";
            }
            catch { ClassificationPath = p.Classification.Path; }
        }
        ClassificationReason = p.Classification?.Reasoning ?? "";
        var doc = await _api.GetProjectDoc(_projectId);
        if (doc != null) MdContent = doc.Content;
    }

    [RelayCommand] private async Task ReclassifyAsync()
    {
        await _api.ReclassifyProject(_projectId);
        await LoadAsync();
    }

    [RelayCommand] private async Task DeleteAsync()
    {
        await _api.DeleteProject(_projectId);
    }

    [RelayCommand] private static void GoBack() { /* Navigation handled by parent */ }
}
