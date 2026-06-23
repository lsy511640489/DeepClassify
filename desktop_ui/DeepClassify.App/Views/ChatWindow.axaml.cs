using Avalonia.Controls;

namespace DeepClassify.App.Views;

public partial class ChatWindow : Window
{
    public ChatWindow()
    {
        InitializeComponent();
    }

    public ChatWindow(object dataContext) : this()
    {
        DataContext = dataContext;
    }
}
