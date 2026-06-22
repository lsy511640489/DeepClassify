using Avalonia.Controls;
using DeepClassify.App.ViewModels;

namespace DeepClassify.App;

public partial class MainWindow : Window
{
    public MainWindow()
    {
        InitializeComponent();
        DataContext = new MainViewModel();
    }
}
