"""
L3 多模态验证器 — 对 L2 不确定结果进行深度分析和交叉验证。

当前为 Mock 实现（框架占位），后续接入真实 VLM 模型。
"""

import logging
import random
from dataclasses import dataclass, field
from typing import Optional

logger = logging.getLogger(__name__)


@dataclass
class L3Evidence:
    """L3 多维度分析证据"""
    body_size: str = ""          # 体型
    appendages: str = ""         # 附肢
    body_segments: str = ""      # 体节
    antennae: str = ""           # 触角
    body_form: str = ""          # 体态
    additional_notes: str = ""   # 补充说明


@dataclass
class L3Result:
    """L3 验证结果"""
    status: str = "not_processed"          # "verified" | "uncertain" | "rejected" | "not_processed" | "error"
    organism_id: Optional[str] = None
    name_cn: str = ""
    name_scientific: str = ""
    confidence: float = 0.0                # L3 置信度 [0, 1]
    evidence: L3Evidence = field(default_factory=L3Evidence)
    reasoning: str = ""                    # 推理过程文本
    suggestion: str = ""                   # 建议操作


# Mock 数据：针对常见底栖生物的预设分析
_MOCK_KNOWLEDGE = {
    "扁形动物": L3Result(
        status="verified",
        organism_id="planaria_gonocephala",
        name_cn="涡虫",
        name_scientific="Planaria gonocephala",
        confidence=0.88,
        evidence=L3Evidence(
            body_size="体长约10-20mm，扁平叶状",
            appendages="无分节附肢，腹面密布纤毛用于滑行",
            body_segments="体节不明显，头部三角形具眼点",
            antennae="无触角，头部两侧有耳状突（耳突）",
            body_form="静止时贴附基质，运动时波浪状滑动",
            additional_notes="体色棕褐，消化管三分支明显可见",
        ),
        reasoning="体型扁平叶状、头部三角形态、无分节附肢——与涡虫纲特征完全匹配。L2 top-1 候选与之吻合。",
        suggestion="可确认。建议记录为清洁水体指示物种。",
    ),
    "毛翅目幼虫": L3Result(
        status="verified",
        organism_id="hydropsyche_sp",
        name_cn="石蛾幼虫",
        name_scientific="Hydropsyche sp.",
        confidence=0.85,
        evidence=L3Evidence(
            body_size="体长约15-30mm，圆柱形",
            appendages="3对胸足发达，腹末有一对带钩臀足",
            body_segments="头胸腹分明，腹部9节",
            antennae="触角短小，不明显",
            body_form="栖息于自制的丝质巢管中，头部常伸出管外",
            additional_notes="腹面有气管鳃簇，用于水中呼吸",
        ),
        reasoning="圆柱形体、胸足3对、带钩臀足、具巢管——毛翅目幼虫典型特征。",
        suggestion="可确认。注意观察巢管材质以进一步定种。",
    ),
    "蜉蝣若虫": L3Result(
        status="verified",
        organism_id="baetis_sp",
        name_cn="蜉蝣若虫",
        name_scientific="Baetis sp.",
        confidence=0.82,
        evidence=L3Evidence(
            body_size="体长约8-15mm，流线型",
            appendages="3对胸足，末端具爪",
            body_segments="腹部10节，1-7节各具一对鳃",
            antennae="触角丝状，较长",
            body_form="游泳型，身体侧扁，尾部具3根尾丝（尾毛+中尾丝）",
            additional_notes="鳃片状或丝状，位于腹节背面两侧",
        ),
        reasoning="侧扁流线体型、腹节具叶状鳃、3尾丝——蜉蝣目若虫的鉴别特征。",
        suggestion="可确认。作为清洁水体指示物种记录。",
    ),
}


class L3Verifier:
    """
    L3 多模态验证器。

    当前 Mock 模式：基于 L1 粗分类标签返回预设分析结果。
    后续接入真实 VLM 后替换为模型推理。

    Args:
        model_dir: L3 模型产物目录（后续使用）
        enabled: 是否启用 L3
    """

    def __init__(self, model_dir: str = "", enabled: bool = True):
        self.model_dir = model_dir
        self.enabled = enabled
        self._ready = True  # Mock 始终就绪

        # 后续: 加载 LoRA 模型
        # self.adapter = L3LoRAAdapter(...)
        # self.adapter.load()

        logger.info(f"L3 验证器已就绪 (Mock 模式, enabled={enabled})")

    def verify(
        self,
        image,                          # PIL Image
        l1_label: str = "",
        l1_confidence: float = 0.0,
        l2_top_k: Optional[list[dict]] = None,
    ) -> L3Result:
        """
        对 L1/L2 不确定的检测结果进行多模态验证。

        Args:
            image: PIL Image，裁剪的生物 patch
            l1_label: L1 YOLO 粗分类标签
            l1_confidence: L1 置信度
            l2_top_k: L2 FAISS top-k 候选 [{similarity, name_cn, name_scientific}, ...]

        Returns:
            L3Result: 验证结果，含多维度证据和推理过程
        """
        if not self.enabled:
            return L3Result(status="not_processed")

        # --- Mock 实现 ---
        # 后续替换为: self.adapter.generate(image, prompt)

        # 先尝试匹配预设知识库
        result = self._mock_verify(l1_label, l2_top_k)

        # 模拟推理延迟
        logger.info(f"L3 验证完成: status={result.status}, species={result.name_cn}, confidence={result.confidence:.2f}")

        return result

    def _mock_verify(self, l1_label: str, l2_top_k: Optional[list[dict]]) -> L3Result:
        """Mock: 基于 L1 标签匹配预设分析"""
        # 精确匹配
        if l1_label in _MOCK_KNOWLEDGE:
            result = _MOCK_KNOWLEDGE[l1_label]
            # 添加些许随机变化
            result.confidence = round(result.confidence * random.uniform(0.95, 1.05), 2)
            result.confidence = min(1.0, max(0.0, result.confidence))
            return result

        # 模糊匹配
        for key, result in _MOCK_KNOWLEDGE.items():
            if key in l1_label or l1_label in key:
                result.confidence = round(result.confidence * random.uniform(0.90, 1.0), 2)
                return result

        # 无匹配 → 返回不确定
        return L3Result(
            status="uncertain",
            confidence=round(random.uniform(0.45, 0.65), 2),
            evidence=L3Evidence(
                additional_notes="当前知识库未收录该粗分类物种的详细特征",
            ),
            reasoning=f"粗分类标签 '{l1_label}' 不在预设知识库中，无法进行交叉验证。",
            suggestion="建议: 1) 扩充 L3 知识库; 2) 提交专家人工鉴定",
        )

    def is_ready(self) -> bool:
        return self._ready and self.enabled
