from models import Detection, BBox
from detectors.base import BaseDetector


class YoloDetector(BaseDetector):
    def __init__(self, model_path: str = ""):
        self._model = None
        self._ready = False
        # 训练好模型后取消注释:
        # from ultralytics import YOLO
        # self._model = YOLO(model_path or "best.pt")
        # self._ready = True

    def is_ready(self) -> bool:
        return self._ready

    def detect(self, image_path: str) -> list[Detection]:
        # 真实推理代码（训练好后启用）:
        # results = self._model(image_path)[0]
        # detections = []
        # for box in results.boxes:
        #     cls_id = int(box.cls[0])
        #     xywh = box.xywhn[0].tolist()
        #     conf = float(box.conf[0])
        #     name = results.names[cls_id]
        #     detections.append(Detection(
        #         organism_id=f"l{cls_id+1}",
        #         name_cn=name, name_scientific="",
        #         confidence=round(conf, 2),
        #         bbox=BBox(x=round(xywh[0],2), y=round(xywh[1],2),
        #                   width=round(xywh[2],2), height=round(xywh[3],2)),
        #     ))
        # return detections
        return []
