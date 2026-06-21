"""框架检测 — 基于文件特征、目录结构、依赖声明识别工程框架。"""

from __future__ import annotations

from pathlib import Path

# 框架签名: {框架名: {files, dirs, keywords}}
# files: 根目录下必须存在的文件/glob
# dirs: 必须存在的目录模式
# deps: 在依赖文件中必须包含的关键词
FRAMEWORK_SIGNATURES: dict[str, dict] = {
    # ---- 嵌入式 ----
    "STM32-HAL": {
        "files": ["*.ioc"],
        "dirs": ["Drivers/STM32*_HAL_Driver", "Core", "Middlewares"],
        "keywords_in_file": ["stm32f", "stm32g", "stm32h", "stm32l", "stm32u", "stm32w"],
    },
    "STM32-LL": {
        "files": ["*.ioc"],
        "dirs": ["Drivers/STM32*_LL_Driver"],
        "keywords_in_file": ["stm32"],
    },
    "ESP-IDF": {
        "files": ["sdkconfig", "CMakeLists.txt"],
        "dirs": ["components", "main"],
        "keywords_in_file": ["esp_err_t", "esp_event", "nvs_flash", "esp_bt"],
    },
    "Arduino": {
        "files": ["*.ino"],
        "dirs": [],
        "keywords_in_file": ["Arduino.h", "setup()", "loop()"],
    },
    "PlatformIO": {
        "files": ["platformio.ini"],
        "dirs": ["src", "lib"],
        "keywords_in_file": [],
    },
    "Zynq-Vivado": {
        "files": ["*.xpr"],
        "dirs": ["*.srcs", "*.sdk"],
        "keywords_in_file": ["vivado", "zynq", "xilinx"],
    },
    "Zynq-Vitis": {
        "files": [],
        "dirs": ["*_system"],
        "keywords_in_file": ["xparameters.h", "XPAR_"],
    },
    "FreeRTOS": {
        "files": ["FreeRTOSConfig.h"],
        "dirs": ["FreeRTOS"],
        "keywords_in_file": ["FreeRTOS.h", "xTaskCreate", "vTaskStartScheduler"],
    },
    "RT-Thread": {
        "files": ["rtconfig.h"],
        "dirs": ["rt-thread", "applications"],
        "keywords_in_file": ["rt_thread", "rt_kprintf"],
    },
    "RISC-V": {
        "files": [],
        "dirs": [],
        "keywords_in_file": ["__riscv", "riscv", "csrr", "mstatus"],
    },

    # ---- FPGA ----
    "Verilog-Project": {
        "files": ["*.v", "*.sv"],
        "dirs": ["rtl", "tb", "sim"],
        "keywords_in_file": ["module ", "always @", "assign "],
    },
    "VHDL-Project": {
        "files": ["*.vhd", "*.vhdl"],
        "dirs": ["src", "tb"],
        "keywords_in_file": ["entity ", "architecture ", "port ("],
    },
    "HLS-Project": {
        "files": [],
        "dirs": [],
        "keywords_in_file": ["#pragma HLS", "hls::stream", "ap_int"],
    },

    # ---- AI/ML ----
    "LangChain": {
        "files": ["pyproject.toml", "requirements.txt"],
        "deps": ["langchain", "langchain-core", "langchain-community"],
        "keywords_in_file": ["langchain", "ChatOpenAI", "AgentExecutor"],
    },
    "LangGraph": {
        "files": ["pyproject.toml"],
        "deps": ["langgraph"],
        "keywords_in_file": ["StateGraph", "langgraph"],
    },
    "AutoGPT": {
        "files": ["pyproject.toml"],
        "deps": ["autogpt", "auto-gpt"],
        "keywords_in_file": ["autogpt", "AutoGPT"],
    },
    "CrewAI": {
        "files": ["pyproject.toml"],
        "deps": ["crewai"],
        "keywords_in_file": ["Crew", "Agent", "Task", "crewai"],
    },
    "PyTorch": {
        "files": ["pyproject.toml"],
        "deps": ["torch", "pytorch"],
        "keywords_in_file": ["torch.nn", "torch.optim", "DataLoader", "nn.Module"],
    },
    "TensorFlow": {
        "files": ["pyproject.toml"],
        "deps": ["tensorflow", "tf"],
        "keywords_in_file": ["tensorflow", "keras", "tf.keras"],
    },
    "HuggingFace": {
        "files": ["pyproject.toml"],
        "deps": ["transformers", "datasets", "accelerate", "peft"],
        "keywords_in_file": ["AutoModel", "Trainer", "pipeline"],
    },
    "Ollama": {
        "files": ["Modelfile"],
        "dirs": [],
        "keywords_in_file": ["FROM ", "PARAMETER ", "TEMPLATE "],
    },

    # ---- Web ----
    "React": {
        "files": ["package.json"],
        "deps": ["react", "react-dom"],
        "dirs": ["src"],
    },
    "Next.js": {
        "files": ["package.json"],
        "deps": ["next"],
        "dirs": ["pages", "app"],
    },
    "Vue": {
        "files": ["package.json"],
        "deps": ["vue"],
        "dirs": ["src/components"],
    },
    "FastAPI": {
        "files": ["pyproject.toml"],
        "deps": ["fastapi", "uvicorn"],
        "keywords_in_file": ["FastAPI", "APIRouter", "@app."],
    },
    "Flask": {
        "files": ["pyproject.toml"],
        "deps": ["flask"],
        "keywords_in_file": ["Flask(__name__)", "flask"],
    },
    "Django": {
        "files": ["manage.py"],
        "deps": ["django"],
        "dirs": [],
    },
    "Express": {
        "files": ["package.json"],
        "deps": ["express"],
        "keywords_in_file": ["express()", "app.use"],
    },

    # ---- 移动 ----
    "Flutter": {
        "files": ["pubspec.yaml"],
        "dirs": ["lib"],
        "keywords_in_file": ["flutter"],
    },
    "React-Native": {
        "files": ["package.json"],
        "deps": ["react-native"],
        "keywords_in_file": [],
    },
    "Android": {
        "files": ["build.gradle", "build.gradle.kts"],
        "dirs": ["app/src", "res"],
        "keywords_in_file": ["android", "activity"],
    },

    # ---- 系统 ----
    "Linux-Kernel": {
        "files": ["Kconfig", "Kbuild"],
        "dirs": ["arch", "drivers", "kernel"],
        "keywords_in_file": ["MODULE_LICENSE", "__init", "printk"],
    },
    "U-Boot": {
        "files": ["Kconfig"],
        "dirs": ["board", "arch"],
        "keywords_in_file": ["U_BOOT_", "bootstage"],
    },
    "Zephyr": {
        "files": ["CMakeLists.txt", "prj.conf"],
        "dirs": [],
        "keywords_in_file": ["zephyr", "CONFIG_ZEPHYR", "device_get_binding"],
    },
}


def detect_frameworks(project_path: Path, dependencies: list[str]) -> list[str]:
    """检测工程使用的框架列表。"""
    found: set[str] = set()

    for fw, sig in FRAMEWORK_SIGNATURES.items():
        score = 0
        required = 0

        # 检查文件模式
        if sig.get("files"):
            required += 1
            if _check_files(project_path, sig["files"]):
                score += 1

        # 检查目录模式
        if sig.get("dirs"):
            required += 1
            if _check_dirs(project_path, sig["dirs"]):
                score += 1

        # 检查依赖
        if sig.get("deps"):
            required += 1
            if _check_deps(dependencies, sig["deps"]):
                score += 1

        # 检查文件内容关键词
        if sig.get("keywords_in_file"):
            required += 1
            if _check_keywords(project_path, sig["keywords_in_file"]):
                score += 1

        # 至少匹配一半的信号
        if required > 0 and score >= max(1, required // 2):
            found.add(fw)
        elif required == 0:
            # 纯关键词匹配
            if sig.get("keywords_in_file") and _check_keywords(project_path, sig["keywords_in_file"]):
                found.add(fw)

    return sorted(found)


def _check_files(root: Path, patterns: list[str]) -> bool:
    """检查根目录下是否存在匹配的文件/glob。"""
    for pat in patterns:
        matches = list(root.glob(pat))
        if matches:
            return True
    return False


def _check_dirs(root: Path, patterns: list[str]) -> bool:
    """检查是否存在匹配的目录。"""
    for pat in patterns:
        matches = [p for p in root.glob(pat) if p.is_dir()]
        if matches:
            return True
    return False


def _check_deps(deps: list[str], targets: list[str]) -> bool:
    """检查依赖列表中是否包含目标。"""
    deps_lower = [d.lower() for d in deps]
    for t in targets:
        if t.lower() in deps_lower:
            return True
    return False


def _check_keywords(root: Path, keywords: list[str]) -> bool:
    """扫描关键源文件，检查是否包含特征关键词。"""
    ext_priority = [".c", ".h", ".cpp", ".py", ".ts", ".js", ".v", ".vhd", ".sv"]
    checked = 0
    for ext in ext_priority:
        for f in root.rglob(f"*{ext}"):
            if _file_contains(f, keywords):
                return True
            checked += 1
            if checked > 20:
                return False
    return False


def _file_contains(path: Path, keywords: list[str]) -> bool:
    """检查文件内容是否包含任一关键词（不区分大小写）。"""
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            content = f.read(8192).lower()
    except Exception:
        return False
    return any(kw.lower() in content for kw in keywords)
