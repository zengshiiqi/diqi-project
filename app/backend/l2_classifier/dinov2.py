"""DINOv2 + FAISS L2 细粒度分类器"""
import os
import time
import logging
import numpy as np
from PIL import Image

from .base import BaseL2Classifier, L2Result, L2Match
from .feature_extractor import DinoV2FeatureExtractor
from .faiss_searcher import FaissSearcher

logger = logging.getLogger(__name__)


class DinoV2Classifier(BaseL2Classifier):
    """DINOv2 特征提取 + FAISS 检索式细粒度分类"""

    def __init__(
        self,
        model_dir: str,
        variant: str = "dinov2_vits14",
        threshold: float = 0.72,
        device: str = "cpu",
    ):
        index_path = os.path.join(model_dir, "faiss_index.bin")
        metadata_path = os.path.join(model_dir, "id_to_label.json")

        self._ready = False
        if not os.path.exists(index_path):
            logger.warning(f"[DINOv2] 索引不存在: {index_path}")
            return
        if not os.path.exists(metadata_path):
            logger.warning(f"[DINOv2] 元数据不存在: {metadata_path}")
            return

        self.extractor = DinoV2FeatureExtractor(variant=variant, device=device)
        self.searcher = FaissSearcher(index_path, metadata_path)
        self.threshold = threshold
        self._ready = True
        logger.info(f"[DINOv2] 就绪: {self.searcher.ntotal} 个向量, threshold={threshold}")

    def is_ready(self) -> bool:
        return self._ready

    def classify(self, image: Image.Image, top_k: int = 5) -> L2Result:
        if not self._ready:
            return L2Result(model_name="DINOv2", status="error", name_cn="模型未就绪")

        t0 = time.time()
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

            elapsed = (time.time() - t0) * 1000

            if not matches:
                return L2Result(model_name="DINOv2", status="unknown", inference_ms=elapsed)

            best = matches[0]
            if best.similarity >= self.threshold:
                return L2Result(
                    model_name="DINOv2", status="matched",
                    organism_id=best.organism_id, name_cn=best.name_cn,
                    name_scientific=best.name_scientific,
                    confidence=best.similarity, top_k=matches,
                    inference_ms=elapsed,
                )
            return L2Result(
                model_name="DINOv2", status="unknown",
                confidence=best.similarity, top_k=matches,
                inference_ms=elapsed,
            )

        except Exception as e:
            logger.error(f"[DINOv2] 分类失败: {e}")
            return L2Result(model_name="DINOv2", status="error", name_cn=str(e))
