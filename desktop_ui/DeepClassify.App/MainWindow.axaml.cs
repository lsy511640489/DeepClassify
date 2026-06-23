using Avalonia.Controls;
using Avalonia.Interactivity;
using DeepClassify.App.ViewModels;
using DeepClassify.App.Views;

namespace DeepClassify.App;

public partial class MainWindow : Window
{
    private ChatWindow? _chatWindow;
    private MainViewModel? _vm;

    public MainWindow()
    {
        InitializeComponent();
        _vm = new MainViewModel();
        DataContext = _vm;
    }

    private void OnOpenChat(object? sender, RoutedEventArgs e)
    {
        if (_chatWindow is { IsVisible: true })
        {
            _chatWindow.Close();
        }
        else
        {
            _chatWindow = new ChatWindow(_vm!.ChatVm);
            _chatWindow.Show();
        }
    }
}
