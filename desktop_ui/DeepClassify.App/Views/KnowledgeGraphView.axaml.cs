using Avalonia;
using Avalonia.Controls;
using Avalonia.Controls.Shapes;
using Avalonia.Input;
using Avalonia.Media;
using Avalonia.Threading;
using DeepClassify.App.ViewModels;

namespace DeepClassify.App.Views;

public partial class KnowledgeGraphView : UserControl
{
    private readonly Dictionary<string, (double x, double y, double size)> _nodeBounds = new();
    private Point _dragStart, _mousePos;
    private bool _dragging;
    private double _offsetX, _offsetY;
    private double _rotationAngle;
    private string? _hoveredId;
    private DispatcherTimer? _animTimer;

    public KnowledgeGraphView()
    {
        InitializeComponent();
        _animTimer = new DispatcherTimer(TimeSpan.FromMilliseconds(40), DispatcherPriority.Render, OnAnimationTick);
        _animTimer.Start();

        DataContextChanged += (_, _) =>
        {
            if (DataContext is KnowledgeGraphViewModel vm)
            {
                vm.NodesChanged += (_, _) => InvalidateVisual();
                if (vm.Nodes.Count > 0) InvalidateVisual();
            }
        };
    }

    private void OnAnimationTick(object? s, EventArgs e)
    {
        _rotationAngle += 0.003;
        if (_rotationAngle > 2 * Math.PI) _rotationAngle -= 2 * Math.PI;
        InvalidateVisual();
    }

    private void OnPointerPressed(object? s, PointerPressedEventArgs e)
    {
        _dragging = true;
        _dragStart = e.GetPosition(this);
        _animTimer?.Stop();
    }

    private void OnPointerMoved(object? s, PointerEventArgs e)
    {
        var pos = e.GetPosition(this);
        _mousePos = pos;

        if (_dragging)
        {
            _offsetX += pos.X - _dragStart.X;
            _offsetY += pos.Y - _dragStart.Y;
            _dragStart = pos;
            return;
        }

        // Hover detection
        _hoveredId = null;
        foreach (var (id, bounds) in _nodeBounds)
        {
            double dx = pos.X - bounds.x;
            double dy = pos.Y - bounds.y;
            double r = bounds.size / 2 + 6;
            if (dx * dx + dy * dy <= r * r)
            {
                _hoveredId = id;
                break;
            }
        }
    }

    private void OnPointerReleased(object? s, PointerReleasedEventArgs e)
    {
        _dragging = false;
        _animTimer?.Start();
    }

    private void OnWheel(object? s, PointerWheelEventArgs e) { }

    private void OnCanvasTapped(object? s, TappedEventArgs e)
    {
        if (DataContext is not KnowledgeGraphViewModel vm) return;
        if (TopLevel.GetTopLevel(this) is not MainWindow mw) return;
        if (mw.DataContext is not MainViewModel mainVm) return;

        var pos = e.GetPosition(GraphCanvas);
        foreach (var node in vm.Nodes)
        {
            if (!_nodeBounds.TryGetValue(node.Id, out var b)) continue;
            double dx = pos.X - b.x;
            double dy = pos.Y - b.y;
            double r = b.size / 2 + 8;
            if (dx * dx + dy * dy <= r * r)
            {
                if (!string.IsNullOrEmpty(node.ProjectId))
                    mainVm.NavigateToProject(node.ProjectId);
                break;
            }
        }
    }

    private new void InvalidateVisual()
    {
        if (DataContext is not KnowledgeGraphViewModel vm) return;
        var canvas = GraphCanvas;
        canvas.Children.Clear();
        _nodeBounds.Clear();
        if (vm.Nodes.Count == 0) return;

        double cx = canvas.Bounds.Width / 2 + _offsetX;
        double cy = canvas.Bounds.Height / 2 + _offsetY;
        double radius = Math.Min(canvas.Bounds.Width, canvas.Bounds.Height) * 0.35;

        for (int i = 0; i < vm.Nodes.Count; i++)
        {
            var node = vm.Nodes[i];
            double angle = (2 * Math.PI * i) / vm.Nodes.Count + _rotationAngle;
            double baseSize = node.Size;
            bool isHovered = _hoveredId == node.Id;

            // Breathing effect on hover
            double size = isHovered ? baseSize * 1.35 : baseSize;
            double offset = size / 2;

            double x = cx + radius * Math.Cos(angle) - offset;
            double y = cy + radius * Math.Sin(angle) - offset;

            _nodeBounds[node.Id] = (x + offset, y + offset, size);

            var color = Color.Parse(node.Color);
            var ellipse = new Ellipse
            {
                Width = size, Height = size,
                Fill = new SolidColorBrush(color),
                Stroke = new SolidColorBrush(Colors.White),
                StrokeThickness = isHovered ? 3 : 2,
                Cursor = new Cursor(StandardCursorType.Hand),
            };

            // Glow effect on hover via opacity overlay
            if (isHovered)
            {
                ellipse.Opacity = 1;
                ellipse.RenderTransform = new ScaleTransform(1, 1);
            }

            Canvas.SetLeft(ellipse, x); Canvas.SetTop(ellipse, y);
            canvas.Children.Add(ellipse);

            var label = new TextBlock
            {
                Text = node.Label.Length > 14 ? node.Label[..12] + ".." : node.Label,
                FontSize = isHovered ? 12 : 11,
                FontWeight = isHovered ? FontWeight.Bold : FontWeight.SemiBold,
                Foreground = isHovered
                    ? new SolidColorBrush(Color.Parse("#1e293b"))
                    : new SolidColorBrush(Color.Parse("#334155")),
            };
            Canvas.SetLeft(label, x - 10 + (size - baseSize) / 2);
            Canvas.SetTop(label, y + size + 4);
            canvas.Children.Add(label);
        }
    }
}
