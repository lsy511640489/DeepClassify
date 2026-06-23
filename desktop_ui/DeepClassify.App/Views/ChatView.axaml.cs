using Avalonia.Controls;
using Avalonia.Input;
using DeepClassify.App.ViewModels;

namespace DeepClassify.App.Views;

public partial class ChatView : UserControl
{
    public ChatView()
    {
        InitializeComponent();
        MsgPanel.LayoutUpdated += (_, _) => MsgScroller.ScrollToEnd();
        InputBox.KeyDown += (_, e) =>
        {
            if (e.Key == Key.Enter && !e.KeyModifiers.HasFlag(KeyModifiers.Shift))
            {
                if (DataContext is ChatViewModel vm)
                {
                    vm.SendMessageCommand.Execute(null);
                    e.Handled = true;
                }
            }
        };
    }
}
