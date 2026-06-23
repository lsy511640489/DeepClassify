using System.Collections.ObjectModel;
using CommunityToolkit.Mvvm.ComponentModel;
using CommunityToolkit.Mvvm.Input;
using DeepClassify.App.Models;
using DeepClassify.App.Services;

namespace DeepClassify.App.ViewModels;

public partial class ChatViewModel : ViewModelBase
{
    private readonly ApiClient _api;
    private CancellationTokenSource? _cts;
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
        _cts = new CancellationTokenSource();

        var content = "";
        var thinking = "";
        try
        {
            await foreach (var token in _api.SendChatStream(text).WithCancellation(_cts.Token))
            {
                if (token.Type == "think")
                {
                    thinking += token.Text;
                }
                else
                {
                    content += token.Text;
                }
                var idx = FindAiIdx(aiMsg);
                if (idx >= 0)
                    Messages[idx] = new ChatMsg("assistant", content, aiMsg.Id,
                        !_cts.IsCancellationRequested, thinking);
            }
        }
        catch (OperationCanceledException)
        {
            // User cancelled
        }
        catch
        {
            var idx = FindAiIdx(aiMsg);
            if (idx >= 0 && string.IsNullOrEmpty(content) && string.IsNullOrEmpty(thinking))
                Messages[idx] = new ChatMsg("assistant", "抱歉，AI 服务暂时不可用。", aiMsg.Id, false);
        }
        finally
        {
            var idx = FindAiIdx(aiMsg);
            if (idx >= 0)
                Messages[idx] = new ChatMsg("assistant",
                    content + (_cts?.IsCancellationRequested == true ? " [已停止]" : ""),
                    aiMsg.Id, false, thinking);
            IsSending = false;
            _cts = null;
        }
    }

    [RelayCommand]
    private void StopMessage()
    {
        _cts?.Cancel();
    }

    private int FindAiIdx(ChatMsg msg)
    {
        for (int i = Messages.Count - 1; i >= 0; i--)
            if (Messages[i].Id == msg.Id) return i;
        return -1;
    }
}

public record ChatMsg(string Role, string Content, int Id, bool IsStreaming, string ThinkingContent = "")
{
    public bool IsUser => Role == "user";
    public bool HasThinking => !string.IsNullOrEmpty(ThinkingContent);
}
