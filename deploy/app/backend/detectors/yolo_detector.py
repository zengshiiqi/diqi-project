import os
import sys
from models import Detection, BBox
from detectors.base import BaseDetector

# L1 YOLO 模型目录（项目根下的 L1_yolo）
_L1_YOLO_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "..", "L1_yolo")


class YoloDetector(BaseDetector):
    def __init__(self, model_path: str = ""):
        self._model = None
        self._ready = False

        from ultralytics import YOLO

        # 确保能加载项目内 L1_yolo 的模型
        if _L1_YOLO_DIR not in sys.path:
            sys.path.insert(0, _L1_YOLO_DIR)

        default_path = os.path.join(os.path.dirname(__file__), "..", "best.pt")
        path = model_path or default_path

        if os.path.exists(path):
            self._model = YOLO(path)
            self._ready = True
            print(f"[YoloDetector] 模型已加载: {path}")
            print(f"[YoloDetector] 类别: {self._model.names}")
        else:
            print(f"[YoloDetector] 模型文件不存在: {path}")

    def is_ready(self) -> bool:
        return self._ready

    def detect(self, image_path: str) -> list[Detection]:
        if not self._ready:
            return []

        results = self._model(image_path, verbose=False)[0]
        detections = []
        if results.boxes is None:
            return detections

        for box in results.boxes:
            cls_id = int(box.cls[0])
            xywh = box.xywhn[0].tolist()
            conf = float(box.conf[0])
            name = results.names[cls_id]

            detections.append(Detection(
                organism_id=f"l1_{cls_id}",
                name_cn=name,
                name_scientific="",
                confidence=round(conf, 2),
                bbox=BBox(
                    x=round(xywh[0], 2),
                    y=round(xywh[1], 2),
                    width=round(xywh[2], 2),
                    height=round(xywh[3], 2),
                ),
            ))
        return detections
