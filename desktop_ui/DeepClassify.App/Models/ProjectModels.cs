using System.Text.Json.Serialization;

namespace DeepClassify.App.Models;

public record ProjectItem(
    string Id, string Name, string Status,
    string CreatedAt, string UpdatedAt);

public record ProjectDetail(
    string Id, string Name, string OriginalPath, string StoredPath,
    string Status, string? ErrorMessage,
    string CreatedAt, string UpdatedAt,
    ProjectMeta? Metadata,
    ClassificationInfo? Classification,
    List<string>? Tags);

public record ProjectMeta(
    string? Languages, string? Frameworks, int? FileCount);

public record ClassificationInfo(
    string? Path, double? Confidence,
    string? Method, string? Reasoning);

public record ProjectDocument(
    string ProjectId, string Content, string? Summary,
    string GeneratedAt, int Version);

public record SearchRequest(string Query, int TopK = 10);

public record SearchResponse(List<SearchResultItem> Results, int Total, int SearchTimeMs);

public record SearchResultItem(
    string ProjectId, string ProjectName, double BestScore, string Source,
    List<MatchChunk> MatchedChunks);

public record MatchChunk(string Text, string Section, double Score);

public record Stats(
    int TotalProjects, int ReadyProjects,
    int ProcessingProjects,
    Dictionary<string, int>? Categories);

public record TreeNode(string Name, string Type, string? Path = null, List<TreeNode>? Children = null);

public record TreeResponse(List<TreeNode> Tree);

public record GraphNode(
    string Id, string Label, string Category, string? L2,
    string Color, double Size, int FileCount, string? ProjectId = null);

public record GraphResponse(List<GraphNode> Nodes, List<object> Edges);

public record RegisterRequest(string Path);

// Chat
public record ChatRequest(string Message);

public record ChatRecommendation(string Name, string Url, string Description, string Source);

public record ChatResponse(string Reply, List<ChatRecommendation>? Recommendations);

public record LlmConfig(string Provider, string ApiKey, string Model, string BaseUrl);

public record BrowseItem(string Name, string Path, string Type);

public record BrowseResponse(string Current, string? Parent, List<BrowseItem> Items);
