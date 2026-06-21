"""规则校验器 — 验证 AI 分类结果与硬指纹是否一致。"""

from __future__ import annotations

from ..utils.logging import get_logger

logger = get_logger("rule_validator")

# 硬指纹 → 期望的一级分类映射
HARD_SIGNAL_L1: dict[str, str] = {
    "*.ioc": "embedded",
    "platformio.ini": "embedded",
    "sdkconfig": "embedded",
    "*.ino": "embedded",
    "*.v": "fpga",
    "*.vhd": "fpga",
    "*.sv": "fpga",
    "*.xpr": "fpga",
    "langchain": "ai-ml",
    "langgraph": "ai-ml",
    "crewai": "ai-ml",
    "autogpt": "ai-ml",
    "react": "web",
    "vue": "web",
    "next": "web",
    "fastapi": "web",
    "flutter": "mobile",
    "react-native": "mobile",
}

# 框架 → 期望的一级分类
FRAMEWORK_L1: dict[str, str] = {
    "STM32-HAL": "embedded",
    "STM32-LL": "embedded",
    "ESP-IDF": "embedded",
    "Arduino": "embedded",
    "FreeRTOS": "embedded",
    "Zynq-Vivado": "fpga",
    "Verilog-Project": "fpga",
    "VHDL-Project": "fpga",
    "HLS-Project": "fpga",
    "LangChain": "ai-ml",
    "LangGraph": "ai-ml",
    "CrewAI": "ai-ml",
    "AutoGPT": "ai-ml",
    "PyTorch": "ai-ml",
    "HuggingFace": "ai-ml",
    "React": "web",
    "Vue": "web",
    "Next.js": "web",
    "FastAPI": "web",
    "Flask": "web",
    "Django": "web",
    "Express": "web",
    "Flutter": "mobile",
    "React-Native": "mobile",
    "Android": "mobile",
}


async def validate(
    classification: dict,
    clues: dict,
    frameworks: list[str],
) -> dict:
    """校验 LLM 分类结果。

    Args:
        classification: {l1, l2, l3, confidence, reasoning}
        clues: 预筛阶段提取的 clues
        frameworks: 检测到的框架列表

    Returns:
        {consistent: bool, conflicts: [str], adjusted_confidence: float}
    """
    conflicts: list[str] = []
    l1 = classification.get("l1", "")

    # 检查硬信号一致性
    hard_signals = clues.get("hard_signals", [])
    for signal in hard_signals:
        if isinstance(signal, tuple):
            sig_name, sig_l1, description = signal
        else:
            continue

        # 检查信号文件名是否在映射中
        if sig_name in HARD_SIGNAL_L1:
            expected = HARD_SIGNAL_L1[sig_name]
            if l1 != expected:
                conflicts.append(f"硬信号 '{sig_name}' 期望 l1={expected}，但 AI 输出 l1={l1}")

    # 检查框架一致性
    for fw in frameworks:
        if fw in FRAMEWORK_L1:
            expected = FRAMEWORK_L1[fw]
            if l1 != expected:
                conflicts.append(f"框架 '{fw}' 期望 l1={expected}，但 AI 输出 l1={l1}")

    # 调整置信度
    adjusted = classification.get("confidence", 0.5)
    if conflicts:
        # 每个冲突降 30% 置信度
        adjusted *= max(0.3, 1.0 - len(conflicts) * 0.3)
        logger.warning(f"校验发现 {len(conflicts)} 个冲突，置信度调整为 {adjusted:.2f}")

    return {
        "consistent": len(conflicts) == 0,
        "conflicts": conflicts,
        "adjusted_confidence": round(adjusted, 3),
    }
