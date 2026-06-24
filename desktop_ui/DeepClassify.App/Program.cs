using System.Diagnostics;
using System.Net.Http;
using Avalonia;

namespace DeepClassify.App;

class Program
{
    private static Process? _backendProcess;

    [STAThread]
    public static void Main(string[] args)
    {
        _ = TryStartBackendAsync();

        try
        {
            BuildAvaloniaApp().StartWithClassicDesktopLifetime(args);
            // Give backend time to flush before exit
            if (_backendProcess is { HasExited: false })
                Thread.Sleep(300);
        }
        finally
        {
            StopBackend();
        }
    }

    public static AppBuilder BuildAvaloniaApp()
        => AppBuilder.Configure<App>()
            .UsePlatformDetect()
            .WithInterFont()
            .LogToTrace();

    /// <summary>尝试启动后端服务，失败不阻塞桌面端启动。</summary>
    private static async Task TryStartBackendAsync()
    {
        // 1. 后端已经在运行？
        if (await IsBackendAlive())
            return;

        // 2. 找到后端项目根目录
        var backendRoot = FindBackendRoot();
        if (backendRoot == null)
            return; // 找不到就跳过，让启动脚本兜底

        // 3. 启动后端进程
        try
        {
            _backendProcess = new Process
            {
                StartInfo = new ProcessStartInfo
                {
                    FileName = "uv",
                    Arguments = "run python -m src.main",
                    WorkingDirectory = backendRoot,
                    UseShellExecute = false,
                    CreateNoWindow = true,
                    RedirectStandardOutput = true,
                    RedirectStandardError = true,
                },
                EnableRaisingEvents = true,
            };

            _backendProcess.Start();
            // 静默消费输出，避免缓冲区满导致进程挂起
            _ = ConsumeStreamAsync(_backendProcess.StandardOutput);
            _ = ConsumeStreamAsync(_backendProcess.StandardError);

            // 4. 等待后端就绪（最多 30 秒）
            for (int i = 0; i < 60; i++)
            {
                await Task.Delay(500);
                if (await IsBackendAlive())
                    return;
            }
        }
        catch
        {
            // uv 未安装 / 路径不对 — 静默跳过
        }
    }

    private static void StopBackend()
    {
        if (_backendProcess is { HasExited: false })
        {
            try { _backendProcess.Kill(entireProcessTree: true); }
            catch { }
            _backendProcess.Dispose();
            _backendProcess = null;
        }
    }

    private static async Task<bool> IsBackendAlive()
    {
        try
        {
            using var http = new HttpClient { Timeout = TimeSpan.FromSeconds(2) };
            var resp = await http.GetAsync("http://127.0.0.1:8765/api/v1/system/health");
            return resp.IsSuccessStatusCode;
        }
        catch
        {
            return false;
        }
    }

    /// <summary>向上搜索 pyproject.toml 找到后端根目录。</summary>
    private static string? FindBackendRoot()
    {
        var dir = AppContext.BaseDirectory;
        while (dir != null)
        {
            if (File.Exists(Path.Combine(dir, "pyproject.toml")) &&
                File.Exists(Path.Combine(dir, "src", "main.py")))
                return dir;

            var parent = Path.GetDirectoryName(dir);
            if (parent == dir) break;
            dir = parent;
        }
        return null;
    }

    private static async Task ConsumeStreamAsync(StreamReader reader)
    {
        try { while (await reader.ReadLineAsync() != null) { } }
        catch { }
    }
}
