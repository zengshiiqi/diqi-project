"""L2 分类器门面 — 协调特征提取 + FAISS 搜索 + 阈值决策"""

import logging
from dataclasses import dataclass, field
from typing import Optional

from PIL import Image

from .feature_extractor import DinoV2FeatureExtractor
from .faiss_searcher import FaissSearcher

logger = logging.getLogger(__name__)


@dataclass
class L2Match:
    """单个 L2 匹配结果"""
    organism_id: str
    name_cn: str
    name_scientific: str
    similarity: float          # 余弦相似度 [0, 1]
    faiss_index: int


@dataclass
class L2Result:
    """L2 分类完整结果"""
    status: str                # "matched" | "unknown" | "error"
    organism_id: Optional[str] = None
    name_cn: str = "未知物种"
    name_scientific: str = ""
    confidence: float = 0.0    # 最高相似度
    top_k: list[L2Match] = field(default_factory=list)


class L2Classifier:
    """
    L2 细粒度物种分类器。

    工作流程:
        1. DinoV2FeatureExtractor 提取图像特征
        2. FaissSearcher 在索引中搜索 top-k 最近邻
        3. 根据阈值判断: >= threshold → "matched", < threshold → "unknown"

    Args:
        model_dir: L2 产物目录（含 faiss_index.bin, id_to_label.json）
        variant: DINOv2 模型变体
        threshold: 余弦相似度阈值（低于此值标记为 unknown）
        device: 推理设备
    """

    def __init__(
        self,
        model_dir: str,
        variant: str = "dinov2_vits14",
        threshold: float = 0.72,
        device: str = "cpu",
    ):
        import os

        index_path = os.path.join(model_dir, "faiss_index.bin")
        metadata_path = os.path.join(model_dir, "id_to_label.json")

        self.extractor = DinoV2FeatureExtractor(variant=variant, device=device)
        self.searcher = FaissSearcher(index_path, metadata_path)
        self.threshold = threshold
        self._ready = True

        logger.info(f"L2 分类器已就绪: threshold={threshold}, device={device}")

    def classify(self, image: Image.Image, top_k: int = 5) -> L2Result:
        """
        对单张图像（L1 裁剪的生物 patch）进行细粒度分类。

        Args:
            image: PIL Image，L1 检测框裁剪出的生物区域
            top_k: 返回的最近邻数量

        Returns:
            L2Result: 包含状态、预测物种、置信度、top-k 列表
        """
        try:
            embedding = self.extractor.extract(image)
            matches_raw = self.searcher.search(embedding, k=top_k)

            matches = [
                L2Match(
                    organism_id=m["organism_id"],
                    name_cn=m["name_cn"],
                    name_scientific=m["name_scientific"],
                    similarity=m["similarity"],
                    faiss_index=m["faiss_index"],
                )
                for m in matches_raw
            ]

            if not matches:
                return L2Result(status="unknown", top_k=[])

            best = matches[0]
            if best.similarity >= self.threshold:
                return L2Result(
                    status="matched",
                    organism_id=best.organism_id,
                    name_cn=best.name_cn,
                    name_scientific=best.name_scientific,
                    confidence=best.similarity,
                    top_k=matches,
                )
            else:
                return L2Result(
                    status="unknown",
                    confidence=best.similarity,
                    top_k=matches,
                )

        except Exception as e:
            logger.error(f"L2 分类失败: {e}")
            return L2Result(status="error")

    def is_ready(self) -> bool:
        return self._ready
