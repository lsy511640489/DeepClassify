"""嵌入式系统分类规则（LLM 不可用时降级使用）。"""

from __future__ import annotations

from .base import ClassificationResult, Rule
from ...scanner.fingerprint import ProjectFingerprint


class STM32Rule(Rule):
    priority = 100
    l1 = "embedded"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        has_ioc = any("ioc" in kf.get("path", "").lower() for kf in fp.key_files)
        has_hal = any("STM32" in fw for fw in fp.frameworks)
        has_cmsis = any("CMSIS" in d for d in fp.key_directories)

        if has_ioc or has_hal:
            # 判断子类
            l2 = "stm32"
            l3 = _infer_stm32_domain(fp)
            confidence = 0.95 if has_ioc else 0.8
            return self._result(l2=l2, l3=l3, confidence=confidence,
                                reasoning=f"STM32 工程 (ioc={has_ioc}, hal={has_hal})")
        if has_cmsis:
            return self._result(l2="stm32", l3="general", confidence=0.7,
                                reasoning="包含 ARM CMSIS 驱动")
        return None


class ArduinoRule(Rule):
    priority = 90
    l1 = "embedded"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        has_ino = any(kf.get("path", "").endswith(".ino") for kf in fp.key_files)
        has_arduino_fw = any("Arduino" in fw for fw in fp.frameworks)
        if has_ino or has_arduino_fw:
            return self._result(l2="arduino", confidence=0.95 if has_ino else 0.8,
                                reasoning="Arduino 工程")
        return None


class ESP32Rule(Rule):
    priority = 90
    l1 = "embedded"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        has_sdkconfig = any("sdkconfig" in kf.get("path", "") for kf in fp.key_files)
        # 必须有 sdkconfig 文件才算 ESP32 工程（避免 FreeRTOS 等被误判）
        if has_sdkconfig:
            return self._result(l2="esp32", confidence=0.95,
                                reasoning="ESP32 / ESP-IDF 工程")
        return None


class FreeRTOSRule(Rule):
    priority = 95
    l1 = "embedded"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        has_freertos = any("FreeRTOS" in fw for fw in fp.frameworks)
        name_is_rtos = "freertos" in fp.name.lower() or "rtos" in fp.name.lower()
        if has_freertos or name_is_rtos:
            conf = 0.95 if name_is_rtos else 0.8
            return self._result(l2="stm32", l3="general", confidence=conf,
                                reasoning="FreeRTOS 实时操作系统工程")
        return None


class GeneralEmbeddedRule(Rule):
    priority = 50
    l1 = "embedded"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        # C 语言为主 + 嵌入式构建系统
        lang_dist = fp.language_distribution
        if not lang_dist:
            return None
        c_family = lang_dist.get("C", 0) + lang_dist.get("C++", 0)
        total = sum(lang_dist.values())
        if total > 0 and c_family / total > 0.5:
            has_make = "Makefile" in fp.build_systems or "CMake" in fp.build_systems
            if has_make:
                return self._result(l2="other-mcu", confidence=0.5,
                                    reasoning="C 语言为主 + Make 构建，可能是嵌入式工程")
        return None


def _infer_stm32_domain(fp: ProjectFingerprint) -> str | None:
    """从关键词推断 STM32 子领域。"""
    name_lower = fp.name.lower()
    if any(kw in name_lower for kw in ["motor", "foc", "bldc", "pmsm", "电机", "马达"]):
        return "motor-control"
    if any(kw in name_lower for kw in ["sensor", "temp", "humid", "传感器", "温湿度"]):
        return "iot-sensor"
    if any(kw in name_lower for kw in ["can", "uart", "spi", "i2c", "ble", "wifi", "lora", "通信"]):
        return "communication"
    if any(kw in name_lower for kw in ["lcd", "oled", "tft", "display", "显示", "屏幕"]):
        return "display"
    if any(kw in name_lower for kw in ["power", "bms", "charg", "电源", "电池"]):
        return "power"
    return "general"
