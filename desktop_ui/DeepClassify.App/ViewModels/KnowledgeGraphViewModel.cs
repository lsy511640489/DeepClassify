using System.Collections.ObjectModel;
using CommunityToolkit.Mvvm.ComponentModel;
using DeepClassify.App.Models;

namespace DeepClassify.App.ViewModels;

public record LegendItem(string Color, string Label);

public partial class KnowledgeGraphViewModel : ViewModelBase
{
    [ObservableProperty] private ObservableCollection<GraphNode> _nodes = [];
    [ObservableProperty] private ObservableCollection<LegendItem> _legend = [];

    public event EventHandler? NodesChanged;

    public void LoadData(List<GraphNode> nodes)
    {
        Nodes = new ObservableCollection<GraphNode>(nodes);
        var cats = nodes.Select(n => n.Category).Distinct();
        var labels = new Dictionary<string, string>
        {
            ["embedded"] = "嵌入式", ["ai-ml"] = "AI/ML", ["web"] = "Web",
            ["mobile"] = "移动", ["fpga"] = "FPGA", ["system"] = "系统",
            ["tool"] = "工具", ["library"] = "库",
        };
        Legend = new ObservableCollection<LegendItem>(
            cats.Select(c => new LegendItem(
                nodes.First(n => n.Category == c).Color,
                labels.GetValueOrDefault(c, c)
            ))
        );
        NodesChanged?.Invoke(this, EventArgs.Empty);
    }
}
