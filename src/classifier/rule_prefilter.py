"""规则预筛器 — 从工程指纹中提取硬信号线索，不直接决定分类。"""

from __future__ import annotations

from ..scanner.fingerprint import ProjectFingerprint

# 硬信号映射: 信号名 → 建议一级分类 + 信号描述
HARD_SIGNAL_MAP: dict[str, list[tuple[str, str]]] = {
    # 文件信号
    "*.ioc":          [("embedded", "STM32 CubeMX 工程文件")],
    "*.xpr":          [("fpga", "Vivado 工程文件")],
    "platformio.ini": [("embedded", "PlatformIO 配置")],
    "sdkconfig":      [("embedded", "ESP-IDF 配置")],
    "*.ino":          [("embedded", "Arduino 源码")],
    "*.v":            [("fpga", "Verilog 源码")],
    "*.vhd":          [("fpga", "VHDL 源码")],
    "*.sv":           [("fpga", "SystemVerilog 源码")],
    "manage.py":      [("web", "Django 管理脚本")],

    # 目录信号
    "Drivers/CMSIS":  [("embedded", "ARM CMSIS 驱动")],
    "FreeRTOS":       [("embedded", "FreeRTOS 实时系统")],
    "components":     [("embedded", "ESP-IDF 组件目录")],

    # 依赖信号
    "langchain":      [("ai-ml", "LangChain AI 框架")],
    "langgraph":      [("ai-ml", "LangGraph Agent 框架")],
    "crewai":         [("ai-ml", "CrewAI 多 Agent 框架")],
    "autogpt":        [("ai-ml", "AutoGPT Agent")],
    "torch":          [("ai-ml", "PyTorch 深度学习")],
    "transformers":   [("ai-ml", "HuggingFace Transformers")],
    "react":          [("web", "React 前端框架")],
    "vue":            [("web", "Vue 前端框架")],
    "next":           [("web", "Next.js 全栈框架")],
    "fastapi":        [("web", "FastAPI 后端框架")],
    "django":         [("web", "Django 后端框架")],
    "flask":          [("web", "Flask 后端框架")],
    "express":        [("web", "Express 后端框架")],
    "react-native":   [("mobile", "React Native 移动框架")],
    "flutter":        [("mobile", "Flutter 移动框架")],

    # 框架信号
    "STM32-HAL":      [("embedded", "STM32 HAL 库")],
    "STM32-LL":       [("embedded", "STM32 LL 库")],
    "ESP-IDF":        [("embedded", "ESP32 官方框架")],
    "Arduino":        [("embedded", "Arduino 框架")],
    "FreeRTOS":       [("embedded", "FreeRTOS 实时系统")],
    "Zynq-Vivado":    [("fpga", "Xilinx Zynq Vivado")],
    "LangChain":      [("ai-ml", "LangChain 框架")],
    "FastAPI":        [("web", "FastAPI 框架")],
}


async def prefilter(fingerprint: ProjectFingerprint) -> dict:
    """从指纹中提取硬信号线索，供 LLM 分类参考。"""
    clues: dict[str, list] = {
        "hard_signals": [],           # [(signal, suggested_l1, description)]
        "suggested_l1": [],           # 建议的一级分类列表（去重）
        "languages_summary": "",      # 语言分布简况
        "frameworks_found": [],       # 检测到的框架
        "build_systems": [],          # 构建系统
    }

    # 检查文件信号
    for kf in fingerprint.key_files:
        fname = kf.get("path", "")
        ftype = kf.get("type", "")
        if ftype in ("stm32_config", "vivado_project", "embedded_config", "esp32_config"):
            if ftype == "stm32_config":
                clues["hard_signals"].append((fname, "embedded", "STM32 配置文件"))
                clues["suggested_l1"].append("embedded")
            elif ftype == "vivado_project":
                clues["hard_signals"].append((fname, "fpga", "Vivado 工程文件"))
                clues["suggested_l1"].append("fpga")
            elif ftype == "esp32_config":
                clues["hard_signals"].append((fname, "embedded", "ESP32 配置"))
                clues["suggested_l1"].append("embedded")

    # 检查框架信号
    for fw in fingerprint.frameworks:
        if fw in HARD_SIGNAL_MAP:
            for l1, desc in HARD_SIGNAL_MAP[fw]:
                clues["hard_signals"].append((fw, l1, desc))
                clues["suggested_l1"].append(l1)

    # 检查依赖信号
    for dep in fingerprint.dependencies:
        dep_lower = dep.lower()
        if dep_lower in HARD_SIGNAL_MAP:
            for l1, desc in HARD_SIGNAL_MAP[dep_lower]:
                clues["hard_signals"].append((dep, l1, f"依赖: {desc}"))

    # 语言分布简况
    if fingerprint.language_distribution:
        top_langs = list(fingerprint.language_distribution.items())[:5]
        clues["languages_summary"] = ", ".join(
            f"{lang}({count} files)" for lang, count in top_langs
        )

    # 去重 suggested_l1
    clues["suggested_l1"] = list(set(clues["suggested_l1"]))
    clues["frameworks_found"] = fingerprint.frameworks
    clues["build_systems"] = fingerprint.build_systems

    return clues
