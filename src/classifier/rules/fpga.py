"""FPGA 分类规则（LLM 不可用时降级使用）。"""

from __future__ import annotations

from .base import ClassificationResult, Rule
from ...scanner.fingerprint import ProjectFingerprint


class VivadoRule(Rule):
    priority = 100
    l1 = "fpga"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        has_xpr = any("xpr" in kf.get("path", "") for kf in fp.key_files)
        has_zynq = any("Zynq" in fw for fw in fp.frameworks)
        if has_xpr or has_zynq:
            return self._result(l2="hls" if "HLS" in str(fp.frameworks) else "verilog",
                                confidence=0.95 if has_xpr else 0.8,
                                reasoning="Xilinx Vivado / Zynq 工程")
        return None


class VerilogRule(Rule):
    priority = 90
    l1 = "fpga"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        lang_dist = fp.language_distribution
        verilog = lang_dist.get("Verilog", 0) + lang_dist.get("SystemVerilog", 0)
        if verilog > 0:
            return self._result(l2="verilog", confidence=0.9,
                                reasoning=f"包含 {verilog} 个 Verilog 文件")
        return None


class VHDLRule(Rule):
    priority = 90
    l1 = "fpga"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        vhdl = fp.language_distribution.get("VHDL", 0)
        if vhdl > 0:
            return self._result(l2="vhdl", confidence=0.9,
                                reasoning=f"包含 {vhdl} 个 VHDL 文件")
        return None


class HLSRule(Rule):
    priority = 85
    l1 = "fpga"

    async def evaluate(self, fp: ProjectFingerprint) -> ClassificationResult | None:
        if any("HLS" in fw for fw in fp.frameworks):
            return self._result(l2="hls", confidence=0.85,
                                reasoning="高层次综合 (HLS) 工程")
        return None
