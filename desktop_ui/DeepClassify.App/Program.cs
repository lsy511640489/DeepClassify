using System.Diagnostics;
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
        if (await IsBackendAlive())
            return;

        var appDir = AppContext.BaseDirectory;

        // 优先级 1: 同目录下的 backend.exe（PyInstaller 打包产物）
        var backendExe = Path.Combine(appDir, "backend.exe");
        if (File.Exists(backendExe))
        {
            if (StartProcess(backendExe, "", appDir))
            {
                await WaitForBackend();
                return;
            }
        }

        // 优先级 2: 子目录 backend/backend.exe
        backendExe = Path.Combine(appDir, "backend", "backend.exe");
        if (File.Exists(backendExe))
        {
            if (StartProcess(backendExe, "", Path.GetDirectoryName(backendExe)!))
            {
                await WaitForBackend();
                return;
            }
        }

        // 优先级 3: 开发模式 — uv run python
        var backendRoot = FindBackendRoot();
        if (backendRoot != null)
        {
            if (StartProcess("uv", "run python -m src.main", backendRoot))
            {
                await WaitForBackend();
                return;
            }
        }
    }

    private static bool StartProcess(string fileName, string args, string workDir)
    {
        try
        {
            _backendProcess = new Process
            {
                StartInfo = new ProcessStartInfo
                {
                    FileName = fileName,
                    Arguments = args,
                    WorkingDirectory = workDir,
                    UseShellExecute = false,
                    CreateNoWindow = true,
                    RedirectStandardOutput = true,
                    RedirectStandardError = true,
                },
                EnableRaisingEvents = true,
            };

            _backendProcess.Start();
            _ = ConsumeStreamAsync(_backendProcess.StandardOutput);
            _ = ConsumeStreamAsync(_backendProcess.StandardError);
            return true;
        }
        catch
        {
            return false;
        }
    }

    private static async Task WaitForBackend()
    {
        for (int i = 0; i < 60; i++)
        {
            await Task.Delay(500);
            if (await IsBackendAlive())
                return;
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

    /// <summary>向上搜索 pyproject.toml 找到后端根目录（开发模式）。</summary>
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
