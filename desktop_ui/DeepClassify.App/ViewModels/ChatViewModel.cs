using System.Collections.ObjectModel;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using DeepClassify.App.Models;
using DeepClassify.App.Services;

namespace DeepClassify.App.ViewModels;

public partial class ChatViewModel : ViewModelBase
{
    private readonly ApiClient _api;
    private static int _nextId;

    [ObservableProperty] private string _inputText = "";
    [ObservableProperty] private bool _isSending;
    [ObservableProperty] private ObservableCollection<ChatMsg> _messages = [];
    [ObservableProperty] private bool _hasMessages;

    public ChatViewModel(ApiClient api) => _api = api;

    [RelayCommand]
    private async Task SendMessage()
    {
        var text = InputText.Trim();
        if (string.IsNullOrWhiteSpace(text) || IsSending) return;
        InputText = "";

        var userMsg = new ChatMsg("user", text, _nextId++, false);
        Messages.Add(userMsg);
        var aiMsg = new ChatMsg("assistant", "", _nextId++, true);
        Messages.Add(aiMsg);
        HasMessages = true;
        IsSending = true;

        var content = "";
        try
        {
            await foreach (var token in _api.SendChatStream(text))
            {
                content += token;
                var idx = Messages.IndexOf(aiMsg);
                if (idx >= 0)
                    Messages[idx] = new ChatMsg("assistant", content, aiMsg.Id, true);
            }
        }
        catch
        {
            var idx = Messages.IndexOf(aiMsg);
            if (idx >= 0 && string.IsNullOrEmpty(content))
                Messages[idx] = new ChatMsg("assistant", "抱歉，AI 服务暂时不可用。", aiMsg.Id, false);
        }
        finally
        {
            var idx = Messages.IndexOf(aiMsg);
            if (idx >= 0)
                Messages[idx] = new ChatMsg("assistant", content, aiMsg.Id, false);
            IsSending = false;
        }
    }
}

public record ChatMsg(string Role, string Content, int Id, bool IsStreaming)
{
    public bool IsUser => Role == "user";
}
