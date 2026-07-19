from detectors.base import BaseDetector
from detectors.mock_detector import MockDetector
from detectors.yolo_detector import YoloDetector
from detectors.pipeline_detector import PipelineDetector
from config import DETECTOR_TYPE


def get_detector() -> BaseDetector:
    if DETECTOR_TYPE == "yolo":
        return YoloDetector()

    if DETECTOR_TYPE == "pipeline":
        from config import (
            L2_MODEL_DIR, L2_VARIANT, L2_SIMILARITY_THRESHOLD, L2_DEVICE,
            L3_ENABLED, L3_MODEL_DIR,
        )
        from l2_classifier import L2Classifier
        from l3_verifier import L3Verifier

        l1 = YoloDetector()
        l2 = L2Classifier(
            model_dir=L2_MODEL_DIR,
            variant=L2_VARIANT,
            threshold=L2_SIMILARITY_THRESHOLD,
            device=L2_DEVICE,
        )
        l3 = L3Verifier(
            model_dir=L3_MODEL_DIR,
            enabled=L3_ENABLED,
        )
        return PipelineDetector(
            l1_detector=l1,
            l2_classifier=l2,
            l3_verifier=l3,
            l2_enabled=True,
            l2_threshold=L2_SIMILARITY_THRESHOLD,
            l3_enabled=L3_ENABLED,
        )

    return MockDetector()
