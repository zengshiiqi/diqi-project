"""
L1 → L2 → L3 三级管道检测器。

工作流程:
    1. L1 (YOLO): 检测图片中的底栖生物, 输出 bbox + 粗分类
    2. L2 (DINOv2+FAISS): 对每个 patch 做细粒度物种识别
    3. L2 结果 matched → 直接返回
    4. L2 结果 unknown → L3 (多模态 LLM) 深度验证
"""

import logging
from PIL import Image

from models import Detection, BBox, L2Match, L3Evidence
from detectors.base import BaseDetector

logger = logging.getLogger(__name__)


class PipelineDetector(BaseDetector):
    """
    三级检测器管道：L1 检测 → L2 细粒度分类 → L3 多模态验证。

    Args:
        l1_detector: L1 YOLO 检测器
        l2_classifier: L2 细粒度分类器 (L2Classifier)
        l3_verifier: L3 多模态验证器 (L3Verifier)，可选
        l2_enabled: 是否启用 L2
        l2_threshold: L2 余弦相似度阈值
        l3_enabled: 是否启用 L3
    """

    def __init__(
        self,
        l1_detector: BaseDetector,
        l2_classifier,
        l3_verifier=None,
        l2_enabled: bool = True,
        l2_threshold: float = 0.72,
        l3_enabled: bool = True,
    ):
        self.l1 = l1_detector
        self.l2 = l2_classifier
        self.l3 = l3_verifier
        self.l2_enabled = l2_enabled
        self.l2_threshold = l2_threshold
        self.l3_enabled = l3_enabled and l3_verifier is not None

    def detect(self, image_path: str) -> list[Detection]:
        """执行完整三级管道"""
        # ================================================================
        # Stage 1: L1 目标检测
        # ================================================================
        detections = self.l1.detect(image_path)

        if not detections:
            return []

        # --- 加载图片（L2/L3 共用） ---
        try:
            image = Image.open(image_path).convert("RGB")
        except Exception as e:
            logger.error(f"无法打开图片 {image_path}: {e}")
            for det in detections:
                det.l2_status = "error"
                det.l3_status = "error"
            return detections

        # ================================================================
        # Stage 2: L2 细粒度分类
        # ================================================================
        if self.l2_enabled and self.l2.is_ready():
            for det in detections:
                try:
                    crop = self._crop_bbox(image, det.bbox)
                    result = self.l2.classify(crop)

                    det.l2_status = result.status
                    det.l2_confidence = result.confidence

                    if result.status == "matched":
                        det.l2_organism_id = result.organism_id
                        det.l2_name_cn = result.name_cn
                        det.l2_name_scientific = result.name_scientific

                    if result.top_k:
                        det.l2_top_k = [
                            L2Match(
                                organism_id=m.organism_id,
                                name_cn=m.name_cn,
                                name_scientific=m.name_scientific,
                                similarity=m.similarity,
                                faiss_index=m.faiss_index,
                            )
                            for m in result.top_k
                        ]

                except Exception as e:
                    logger.error(f"L2 细化失败 (detection {det.organism_id}): {e}")
                    det.l2_status = "error"
        else:
            for det in detections:
                det.l2_status = "not_processed"

        # ================================================================
        # Stage 3: L3 多模态验证（仅对 L2 unknown 的检测）
        # ================================================================
        if self.l3_enabled and self.l3.is_ready():
            for det in detections:
                # 仅对 L2 不确定或未处理的结果进行 L3 验证
                if det.l2_status not in ("unknown", "not_processed", "error"):
                    det.l3_status = "not_processed"
                    continue

                try:
                    crop = self._crop_bbox(image, det.bbox)

                    # 构建 L2 top-k 信息传给 L3
                    l2_context = None
                    if det.l2_top_k:
                        l2_context = [
                            {"name_cn": m.name_cn, "name_scientific": m.name_scientific, "similarity": m.similarity}
                            for m in det.l2_top_k
                        ]

                    l3_result = self.l3.verify(
                        image=crop,
                        l1_label=det.name_cn,
                        l1_confidence=det.confidence,
                        l2_top_k=l2_context,
                    )

                    det.l3_status = l3_result.status
                    det.l3_confidence = l3_result.confidence
                    det.l3_reasoning = l3_result.reasoning
                    det.l3_suggestion = l3_result.suggestion

                    if l3_result.status == "verified":
                        det.l3_organism_id = l3_result.organism_id
                        det.l3_name_cn = l3_result.name_cn
                        det.l3_name_scientific = l3_result.name_scientific

                    if l3_result.evidence:
                        det.l3_evidence = L3Evidence(
                            body_size=l3_result.evidence.body_size,
                            appendages=l3_result.evidence.appendages,
                            body_segments=l3_result.evidence.body_segments,
                            antennae=l3_result.evidence.antennae,
                            body_form=l3_result.evidence.body_form,
                            additional_notes=l3_result.evidence.additional_notes,
                        )

                except Exception as e:
                    logger.error(f"L3 验证失败 (detection {det.organism_id}): {e}")
                    det.l3_status = "error"
        else:
            for det in detections:
                det.l3_status = "not_processed"

        return detections

    def _crop_bbox(self, image: Image.Image, bbox: BBox) -> Image.Image:
        """根据归一化 bbox 裁剪图像区域，添加 10% padding"""
        w, h = image.size
        x1 = max(0, int(bbox.x * w))
        y1 = max(0, int(bbox.y * h))
        x2 = min(w, int((bbox.x + bbox.width) * w))
        y2 = min(h, int((bbox.y + bbox.height) * h))

        pad_w = int((x2 - x1) * 0.1)
        pad_h = int((y2 - y1) * 0.1)
        x1 = max(0, x1 - pad_w)
        y1 = max(0, y1 - pad_h)
        x2 = min(w, x2 + pad_w)
        y2 = min(h, y2 + pad_h)

        return image.crop((x1, y1, x2, y2))

    def is_ready(self) -> bool:
        l1_ready = self.l1.is_ready()
        l2_ready = self.l2.is_ready() if self.l2_enabled else True
        l3_ready = self.l3.is_ready() if self.l3_enabled else True
        return l1_ready and l2_ready and l3_ready
