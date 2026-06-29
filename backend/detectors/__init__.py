from detectors.base import BaseDetector
from detectors.mock_detector import MockDetector
from detectors.yolo_detector import YoloDetector
from config import DETECTOR_TYPE


def get_detector() -> BaseDetector:
    if DETECTOR_TYPE == "yolo":
        return YoloDetector()
    return MockDetector()
