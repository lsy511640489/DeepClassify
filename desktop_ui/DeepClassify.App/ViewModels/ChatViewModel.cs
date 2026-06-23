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
        var aiMsg = new ChatMessage("assistant", "");
        Messages.Add(aiMsg);
        IsLoading = true;
        Recommendations.Clear();

        try
        {
            await foreach (var token in _api.SendChatStream(text))
            {
                aiMsg = aiMsg with { Content = aiMsg.Content + token };
                var idx = Messages.IndexOf(aiMsg);
                if (idx >= 0) Messages[idx] = aiMsg;
            }
        }
        catch
        {
            aiMsg = aiMsg with { Content = "抱歉，AI 服务暂时不可用。" };
            var idx = Messages.IndexOf(aiMsg);
            if (idx >= 0) Messages[idx] = aiMsg;
        }
        finally { IsLoading = false; }
    }
}

public record ChatMessage(string Role, string Content);
