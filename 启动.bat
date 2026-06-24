@echo off
chcp 65001 >nul
title DeepClassify 启动中...

echo ========================================
echo   DeepClassify - AI工程分类系统
echo ========================================
echo.

:: 检测 uv 是否安装
where uv >nul 2>&1
if %errorlevel% neq 0 (
    echo [错误] 未找到 uv，请先安装: https://docs.astral.sh/uv/
    pause
    exit /b 1
)

:: 进入项目目录（脚本所在目录）
cd /d "%~dp0"

:: 1. 启动后端
echo [1/2] 启动后端服务 (127.0.0.1:8765)...
start "DeepClassify-Backend" /MIN uv run python -m src.main

:: 2. 等待后端就绪
echo [2/2] 等待后端就绪...
set /a retry=0
:health_loop
timeout /t 1 /nobreak >nul
curl -s http://127.0.0.1:8765/api/v1/system/health >nul 2>&1
if %errorlevel% equ 0 goto backend_ok
set /a retry+=1
if %retry% lss 30 goto health_loop

echo [警告] 后端启动超时，仍将启动桌面端...

:backend_ok
echo 后端已就绪

:: 3. 启动桌面端
echo 启动桌面应用...
start "" "%~dp0DeepClassify.App.exe"
echo 桌面应用已启动
exit /b 0
