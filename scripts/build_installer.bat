@echo off
chcp 65001 >nul
title DeepClassify 构建安装包

echo ========================================
echo   DeepClassify 完整安装包构建
echo ========================================
echo.

set "ROOT=%~dp0"
set "DIST=%ROOT%dist"
set "PUBLISH_DIR=%DIST%\publish"
set "DESKTOP_PROJ=%ROOT%desktop_ui\DeepClassify.App\DeepClassify.App.csproj"

:: ---- Step 1: Publish Desktop App ----
echo [1/3] 发布桌面端...
dotnet publish "%DESKTOP_PROJ%" -c Release -o "%PUBLISH_DIR%" --self-contained false
if %errorlevel% neq 0 (
    echo [FAIL] 桌面端发布失败!
    pause & exit /b 1
)
echo [OK] 桌面端已发布

:: ---- Step 2: Build Backend EXE ----
echo.
echo [2/3] 构建后端 standalone exe (PyInstaller, 约5-15分钟)...
uv run python "%ROOT%scripts\build_backend.py"
if %errorlevel% neq 0 (
    echo [FAIL] 后端构建失败!
    pause & exit /b 1
)
echo [OK] 后端构建完成

:: ---- Step 3: Assemble Distribution ----
echo.
echo [3/3] 整合发布目录...

:: 复制后端 (backend.exe + config.yaml)
copy "%ROOT%dist\backend.exe" "%PUBLISH_DIR%\" /Y >nul
xcopy "%ROOT%dist\backend\*" "%PUBLISH_DIR%\" /E /Y /Q
:: 补充项目根目录的运行时文件
if not exist "%PUBLISH_DIR%\taxonomy.yaml" copy "%ROOT%taxonomy.yaml" "%PUBLISH_DIR%\" /Y >nul
:: 确保数据目录存在
mkdir "%PUBLISH_DIR%\data\inbox" 2>nul
mkdir "%PUBLISH_DIR%\data\projects" 2>nul
mkdir "%PUBLISH_DIR%\data\docs" 2>nul
mkdir "%PUBLISH_DIR%\data\vectordb" 2>nul
mkdir "%PUBLISH_DIR%\data\logs" 2>nul

echo [OK] 发布目录已整合

echo.
echo ========================================
echo   构建完成!
echo   便携版: %PUBLISH_DIR%
echo   直接双击 %PUBLISH_DIR%\DeepClassify.App.exe 即可使用
echo.
echo   创建安装包 (需Inno Setup):
echo     iscc scripts\setup.iss
echo ========================================
pause
