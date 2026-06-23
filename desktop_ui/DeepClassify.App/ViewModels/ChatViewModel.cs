using System.Collections.ObjectModel;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using DeepClassify.App.Models;
using DeepClassify.App.Services;

namespace DeepClassify.App.ViewModels;

public partial class ChatViewModel : ViewModelBase
{
    private readonly ApiClient _api;
    [ObservableProperty] private string _inputText = "";
    [ObservableProperty] private bool _isLoading;
    [ObservableProperty] private ObservableCollection<ChatMessage> _messages = [];
    [ObservableProperty] private ObservableCollection<ChatRecommendation> _recommendations = [];

    public ChatViewModel(ApiClient api) => _api = api;

    [RelayCommand]
    private async Task SendMessage()
    {
        var text = InputText.Trim();
        if (string.IsNullOrWhiteSpace(text)) return;
        InputText = "";

        Messages.Add(new ChatMessage("user", text));
        var aiIdx = Messages.Count;
        Messages.Add(new ChatMessage("assistant", ""));
        IsLoading = true;
        Recommendations.Clear();

        var content = "";
        try
        {
            await foreach (var token in _api.SendChatStream(text))
            {
                content += token;
                Messages[aiIdx] = new ChatMessage("assistant", content);
            }
        }
        catch
        {
            if (string.IsNullOrEmpty(content))
                Messages[aiIdx] = new ChatMessage("assistant", "抱歉，AI 服务暂时不可用。");
        }
        finally { IsLoading = false; }
    }
}

public record ChatMessage(string Role, string Content);
