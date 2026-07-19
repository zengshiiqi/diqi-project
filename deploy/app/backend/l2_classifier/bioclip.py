"""BioCLIP + FAISS L2 细粒度分类器 — 零训练检索式"""
import os
import time
import logging
import numpy as np
from PIL import Image
import torch
import torch.nn.functional as F
from torchvision import transforms

from .base import BaseL2Classifier, L2Result, L2Match
from .faiss_searcher import FaissSearcher

logger = logging.getLogger(__name__)


class BioCLIPClassifier(BaseL2Classifier):
    """BioCLIP 特征提取 + FAISS 检索式细粒度分类

    BioCLIP 在 TreeOfLife-10M（含 BIOSCAN-1M 昆虫显微图）上训练，
    对底栖生物显微镜图像特征提取能力优于通用 DINOv2。
    """

    def __init__(
        self,
        model_dir: str,
        threshold: float = 0.72,
        device: str = "cpu",
    ):
        index_path = os.path.join(model_dir, "faiss_index.bin")
        metadata_path = os.path.join(model_dir, "id_to_label.json")

        self._ready = False
        if not os.path.exists(index_path):
            logger.warning(f"[BioCLIP] 索引不存在: {index_path}")
            return
        if not os.path.exists(metadata_path):
            logger.warning(f"[BioCLIP] 元数据不存在: {metadata_path}")
            return

        self.threshold = threshold
        self.device = torch.device(device)

        # 加载 BioCLIP 模型 (使用国内镜像)
        try:
            os.environ.setdefault('HF_ENDPOINT', 'https://hf-mirror.com')
            import open_clip
            self.model, _, self.preprocess = open_clip.create_model_and_transforms(
                'hf-hub:imageomics/bioclip'
            )
            self.model.to(self.device)
            self.model.eval()
            self.tokenizer = open_clip.get_tokenizer('hf-hub:imageomics/bioclip')
            self.embed_dim = self.model.visual.output_dim
            logger.info(f"[BioCLIP] 模型加载成功, embed_dim={self.embed_dim}")
        except Exception as e:
            logger.warning(f"[BioCLIP] open_clip 加载失败: {e}，尝试本地缓存...")
            try:
                import open_clip
                self.model, _, self.preprocess = open_clip.create_model_and_transforms(
                    'ViT-B-16', pretrained='laion2b_s34b_b88k'
                )
                self.model.to(self.device)
                self.model.eval()
                self.tokenizer = open_clip.get_tokenizer('ViT-B-16')
                self.embed_dim = 512
                logger.info(f"[BioCLIP] 回退到 OpenCLIP ViT-B-16, embed_dim={self.embed_dim}")
            except Exception as e2:
                logger.error(f"[BioCLIP] 所有加载方式均失败: {e2}")
                return

        self.searcher = FaissSearcher(index_path, metadata_path)
        self._ready = True
        logger.info(f"[BioCLIP] 就绪: {self.searcher.ntotal} 个向量, threshold={threshold}")

    def is_ready(self) -> bool:
        return self._ready

    def extract_features(self, image: Image.Image) -> np.ndarray:
        """提取 BioCLIP 图像特征"""
        tensor = self.preprocess(image).unsqueeze(0).to(self.device)
        with torch.no_grad():
            features = self.model.encode_image(tensor)
            features = F.normalize(features, p=2, dim=1)
        return features.cpu().numpy().astype(np.float32)[0]

    def classify(self, image: Image.Image, top_k: int = 5) -> L2Result:
        if not self._ready:
            return L2Result(model_name="BioCLIP", status="error", name_cn="模型未就绪")

        t0 = time.time()
        try:
            embedding = self.extract_features(image)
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
                return L2Result(model_name="BioCLIP", status="unknown", inference_ms=elapsed)

            best = matches[0]
            if best.similarity >= self.threshold:
                return L2Result(
                    model_name="BioCLIP", status="matched",
                    organism_id=best.organism_id, name_cn=best.name_cn,
                    name_scientific=best.name_scientific,
                    confidence=best.similarity, top_k=matches,
                    inference_ms=elapsed,
                )
            return L2Result(
                model_name="BioCLIP", status="unknown",
                confidence=best.similarity, top_k=matches,
                inference_ms=elapsed,
            )

        except Exception as e:
            logger.error(f"[BioCLIP] 分类失败: {e}")
            return L2Result(model_name="BioCLIP", status="error", name_cn=str(e))
