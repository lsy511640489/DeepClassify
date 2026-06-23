using Avalonia.Controls;
using Avalonia.Input;
using Avalonia.Threading;
using DeepClassify.App.ViewModels;

namespace DeepClassify.App.Views;

public partial class ChatView : UserControl
{
    public ChatView()
    {
        InitializeComponent();

        DataContextChanged += (_, _) =>
        {
            if (DataContext is ChatViewModel vm)
            {
                vm.Messages.CollectionChanged += (_, _)
                    => Dispatcher.UIThread.Post(() => MsgScroller.ScrollToEnd(), DispatcherPriority.Background);
            }
        };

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
