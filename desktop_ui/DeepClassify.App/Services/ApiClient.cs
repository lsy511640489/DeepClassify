using System.Net.Http.Json;
using System.Text.Json;
using DeepClassify.App.Models;

namespace DeepClassify.App.Services;

public class ApiClient
{
    private readonly HttpClient _http;
    private static readonly JsonSerializerOptions JsonOptions = new()
    {
        PropertyNameCaseInsensitive = true,
        PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower,
    };
    private static readonly JsonSerializerOptions SendOptions = new()
    {
        PropertyNamingPolicy = JsonNamingPolicy.SnakeCaseLower,
    };
    private const string BaseUrl = "http://127.0.0.1:8765/api/v1/";

    public ApiClient() => _http = new HttpClient { BaseAddress = new Uri(BaseUrl), Timeout = TimeSpan.FromSeconds(30) };

    // Projects
    public async Task<List<ProjectItem>> GetProjects(string? status = null, string? category = null)
    {
        var url = "projects?limit=100";
        if (status != null) url += $"&status={status}";
        if (category != null) url += $"&category={category}";
        var r = await _http.GetFromJsonAsync<ProjectListResponse>(url, JsonOptions);
        return r?.Items ?? [];
    }

    public async Task<ProjectDetail?> GetProject(string id)
        => await _http.GetFromJsonAsync<ProjectDetail>($"projects/{id}", JsonOptions);

    public async Task<ProjectDocument?> GetProjectDoc(string id)
        => await _http.GetFromJsonAsync<ProjectDocument>($"projects/{id}/doc", JsonOptions);

    public async Task DeleteProject(string id)
        => await _http.DeleteAsync($"projects/{id}");

    public async Task ReclassifyProject(string id)
        => await _http.PostAsync($"projects/{id}/reclassify", null);

    public async Task<ProjectDocument?> UpdateDoc(string id, string content)
    {
        var r = await _http.PutAsJsonAsync($"projects/{id}/doc", new { content }, SendOptions);
        return await r.Content.ReadFromJsonAsync<ProjectDocument>(JsonOptions);
    }

    public async Task RegisterProject(string path)
        => await _http.PostAsJsonAsync("projects/register", new RegisterRequest(path), SendOptions);

    // Docs tree
    public async Task<List<TreeNode>> GetDocsTree()
    {
        var r = await _http.GetFromJsonAsync<TreeResponse>("projects/docs/tree", JsonOptions);
        return r?.Tree ?? [];
    }

    public async Task<string?> ReadDocFile(string path)
    {
        var r = await _http.GetFromJsonAsync<DocReadResponse>($"projects/docs/read?path={Uri.EscapeDataString(path)}", JsonOptions);
        return r?.Content;
    }

    // Search
    public async Task<SearchResponse?> Search(string query)
    {
        var r = await _http.PostAsJsonAsync("search", new SearchRequest(query), SendOptions);
        return await r.Content.ReadFromJsonAsync<SearchResponse>(JsonOptions);
    }

    // System
    public async Task<Stats?> GetStats()
        => await _http.GetFromJsonAsync<Stats>("system/stats", JsonOptions);

    public async Task Reindex()
        => await _http.PostAsync("system/reindex", null);

    public async Task ResetVectors()
        => await _http.PostAsync("system/reset-vectors", null);

    // Taxonomy
    public async Task<Dictionary<string, object>?> GetTaxonomy()
        => await _http.GetFromJsonAsync<Dictionary<string, object>>("taxonomy", JsonOptions);

    // Knowledge Graph
    public async Task<GraphResponse?> GetGraph()
        => await _http.GetFromJsonAsync<GraphResponse>("knowledge/graph", JsonOptions);

    // Chat
    public async Task<ChatResponse?> SendChat(string message)
    {
        var r = await _http.PostAsJsonAsync("chat", new ChatRequest(message), SendOptions);
        return await r.Content.ReadFromJsonAsync<ChatResponse>(JsonOptions);
    }

    public record struct StreamToken(string Type, string Text); // Type: "content" | "think"

    public async IAsyncEnumerable<StreamToken> SendChatStream(string message)
    {
        var req = new HttpRequestMessage(HttpMethod.Post, "chat/stream")
        {
            Content = JsonContent.Create(new ChatRequest(message), options: SendOptions)
        };
        req.Headers.Accept.Add(new System.Net.Http.Headers.MediaTypeWithQualityHeaderValue("text/event-stream"));

        var resp = await _http.SendAsync(req, HttpCompletionOption.ResponseHeadersRead);
        using var stream = await resp.Content.ReadAsStreamAsync();
        using var reader = new StreamReader(stream);

        while (true)
        {
            var line = await reader.ReadLineAsync();
            if (line == null || line == "data: [DONE]") break;
            if (line.StartsWith("data: [ERROR]"))
            {
                yield return new StreamToken("content", line[13..]);
                break;
            }
            if (line.StartsWith("data: [R]"))
                yield return new StreamToken("think", line[10..]);
            else if (line.StartsWith("data: "))
                yield return new StreamToken("content", line[6..]);
        }
    }

    // LLM Config
    public async Task<LlmConfig?> GetLlmConfig()
        => await _http.GetFromJsonAsync<LlmConfig>("system/llm-config", JsonOptions);

    public async Task SaveLlmConfig(LlmConfig cfg)
        => await _http.PutAsJsonAsync("system/llm-config", cfg, SendOptions);

    // File Browser
    public async Task<BrowseResponse?> BrowseFolder(string? path = null)
    {
        var url = "system/browse";
        if (!string.IsNullOrEmpty(path))
            url += $"?path={Uri.EscapeDataString(path)}";
        return await _http.GetFromJsonAsync<BrowseResponse>(url, JsonOptions);
    }

    private record ProjectListResponse(List<ProjectItem> Items, int Offset, int Limit, int Count);
    private record DocReadResponse(string Path, string Content);
}
