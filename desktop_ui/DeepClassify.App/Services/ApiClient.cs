using System.Net.Http.Json;
using DeepClassify.App.Models;

namespace DeepClassify.App.Services;

public class ApiClient
{
    private readonly HttpClient _http;
    private const string BaseUrl = "http://127.0.0.1:8765/api/v1";

    public ApiClient() => _http = new HttpClient { BaseAddress = new Uri(BaseUrl), Timeout = TimeSpan.FromSeconds(30) };

    // Projects
    public async Task<List<ProjectItem>> GetProjects(string? status = null, string? category = null)
    {
        var url = "/projects?limit=100";
        if (status != null) url += $"&status={status}";
        if (category != null) url += $"&category={category}";
        var r = await _http.GetFromJsonAsync<ProjectListResponse>(url);
        return r?.Items ?? [];
    }

    public async Task<ProjectDetail?> GetProject(string id)
        => await _http.GetFromJsonAsync<ProjectDetail>($"/projects/{id}");

    public async Task<ProjectDocument?> GetProjectDoc(string id)
        => await _http.GetFromJsonAsync<ProjectDocument>($"/projects/{id}/doc");

    public async Task DeleteProject(string id)
        => await _http.DeleteAsync($"/projects/{id}");

    public async Task ReclassifyProject(string id)
        => await _http.PostAsync($"/projects/{id}/reclassify", null);

    public async Task<ProjectDocument?> UpdateDoc(string id, string content)
    {
        var r = await _http.PutAsJsonAsync($"/projects/{id}/doc", new { content });
        return await r.Content.ReadFromJsonAsync<ProjectDocument>();
    }

    public async Task RegisterProject(string path)
        => await _http.PostAsJsonAsync("/projects/register", new RegisterRequest(path));

    // Docs tree
    public async Task<List<TreeNode>> GetDocsTree()
    {
        var r = await _http.GetFromJsonAsync<TreeResponse>("/projects/docs/tree");
        return r?.Tree ?? [];
    }

    public async Task<string?> ReadDocFile(string path)
    {
        var r = await _http.GetStringAsync($"/projects/docs/read?path={Uri.EscapeDataString(path)}");
        return r;
    }

    // Search
    public async Task<SearchResponse?> Search(string query)
        => await _http.PostAsJsonAsync("/search", new SearchRequest(query))
            .Result.Content.ReadFromJsonAsync<SearchResponse>();

    // System
    public async Task<Stats?> GetStats()
        => await _http.GetFromJsonAsync<Stats>("/system/stats");

    public async Task Reindex()
        => await _http.PostAsync("/system/reindex", null);

    // Taxonomy
    public async Task<Dictionary<string, object>?> GetTaxonomy()
        => await _http.GetFromJsonAsync<Dictionary<string, object>>("/taxonomy");

    // Knowledge Graph
    public async Task<GraphResponse?> GetGraph()
        => await _http.GetFromJsonAsync<GraphResponse>("/knowledge/graph");

    private record ProjectListResponse(List<ProjectItem> Items, int Offset, int Limit, int Count);
}
