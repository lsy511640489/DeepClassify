using Avalonia;
using Avalonia.Controls;
using Avalonia.Controls.Shapes;
using Avalonia.Input;
using Avalonia.Media;
using DeepClassify.App.ViewModels;

namespace DeepClassify.App.Views;

public partial class KnowledgeGraphView : UserControl
{
    private readonly Dictionary<string, (double x, double y)> _positions = new();
    private Point _dragStart;
    private bool _dragging;
    private double _offsetX, _offsetY;

    public KnowledgeGraphView()
    {
        InitializeComponent();
        DataContextChanged += (_, _) =>
        {
            if (DataContext is KnowledgeGraphViewModel vm)
            {
                vm.NodesChanged += (_, _) => InvalidateVisual();
                if (vm.Nodes.Count > 0) InvalidateVisual();
            }
        };
    }

    private void OnPointerPressed(object? s, PointerPressedEventArgs e)
    {
        _dragging = true;
        _dragStart = e.GetPosition(this);
        InvalidateVisual();
    }

    private void OnPointerMoved(object? s, PointerEventArgs e)
    {
        if (!_dragging) return;
        var pos = e.GetPosition(this);
        _offsetX += pos.X - _dragStart.X;
        _offsetY += pos.Y - _dragStart.Y;
        _dragStart = pos;
        InvalidateVisual();
    }

    private void OnPointerReleased(object? s, PointerReleasedEventArgs e)
    {
        _dragging = false;
        InvalidateVisual();
    }

    private void OnWheel(object? s, PointerWheelEventArgs e) { }

    private new void InvalidateVisual()
    {
        if (DataContext is not KnowledgeGraphViewModel vm) return;
        var canvas = GraphCanvas;
        canvas.Children.Clear();
        if (vm.Nodes.Count == 0) return;

        double cx = canvas.Bounds.Width / 2 + _offsetX;
        double cy = canvas.Bounds.Height / 2 + _offsetY;
        double radius = Math.Min(canvas.Bounds.Width, canvas.Bounds.Height) * 0.35;
        var cats = vm.Nodes.Select(n => n.Category).Distinct().ToList();

        for (int i = 0; i < vm.Nodes.Count; i++)
        {
            var node = vm.Nodes[i];
            double angle = (2 * Math.PI * i) / vm.Nodes.Count;
            double x = cx + radius * Math.Cos(angle) - node.Size / 2;
            double y = cy + radius * Math.Sin(angle) - node.Size / 2;

            var color = Color.Parse(node.Color);
            var ellipse = new Ellipse
            {
                Width = node.Size, Height = node.Size,
                Fill = new SolidColorBrush(color),
                Stroke = new SolidColorBrush(Colors.White),
                StrokeThickness = 2,
            };
            Canvas.SetLeft(ellipse, x); Canvas.SetTop(ellipse, y);
            canvas.Children.Add(ellipse);

            var label = new TextBlock
            {
                Text = node.Label.Length > 14 ? node.Label[..12] + ".." : node.Label,
                FontSize = 11, FontWeight = FontWeight.SemiBold,
                Foreground = new SolidColorBrush(Color.Parse("#334155")),
            };
            Canvas.SetLeft(label, x - 10); Canvas.SetTop(label, y + node.Size + 4);
            canvas.Children.Add(label);
        }
    }
}
