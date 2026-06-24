@echo off
chcp 65001 >nul
title DeepClassify 发布打包

echo ========================================
echo   DeepClassify 发布打包
echo ========================================

set "PROJECT_ROOT=%~dp0"
set "PUBLISH_DIR=%PROJECT_ROOT%dist\DeepClassify"
set "DESKTOP_UI=%PROJECT_ROOT%desktop_ui\DeepClassify.App"

:: 1. 发布桌面端
echo [1/3] 发布桌面端...
dotnet publish "%DESKTOP_UI%\DeepClassify.App.csproj" -c Release -o "%PUBLISH_DIR%" --self-contained false
if %errorlevel% neq 0 (
    echo 发布失败！
    pause
    exit /b 1
)

:: 2. 复制后端源码
echo [2/3] 复制后端源码...
xcopy "%PROJECT_ROOT%src" "%PUBLISH_DIR%\src\" /E /I /Y /Q
xcopy "%PROJECT_ROOT%pyproject.toml" "%PUBLISH_DIR%\" /Y /Q
xcopy "%PROJECT_ROOT%uv.lock" "%PUBLISH_DIR%\" /Y /Q
xcopy "%PROJECT_ROOT%config.example.yaml" "%PUBLISH_DIR%\" /Y /Q
xcopy "%PROJECT_ROOT%config.yaml" "%PUBLISH_DIR%\" /Y /Q

:: 3. 复制启动脚本 + 数据目录模板
echo [3/3] 复制启动脚本...
copy "%PROJECT_ROOT%启动.bat" "%PUBLISH_DIR%\" /Y >nul
mkdir "%PUBLISH_DIR%\data" 2>nul
mkdir "%PUBLISH_DIR%\data\inbox" 2>nul
mkdir "%PUBLISH_DIR%\data\projects" 2>nul
mkdir "%PUBLISH_DIR%\data\docs" 2>nul

echo.
echo ========================================
echo   打包完成！
echo   输出目录: %PUBLISH_DIR%
echo.
echo   发给别人时，对方需要安装:
echo   - uv: https://docs.astral.sh/uv/
echo.
echo   首次使用:
echo   1. 双击 启动.bat
echo   2. 首次运行 uv 会自动安装依赖
echo   3. 浏览器访问 http://127.0.0.1:8765
echo ========================================
pause
