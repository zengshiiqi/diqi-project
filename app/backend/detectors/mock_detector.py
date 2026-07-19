import json
import os
import random
from models import Detection, BBox
from detectors.base import BaseDetector
from config import DATA_DIR


class MockDetector(BaseDetector):
    def __init__(self):
        path = os.path.join(DATA_DIR, "organisms.json")
        with open(path, "r", encoding="utf-8") as f:
            self._organisms = json.load(f)
        self._ready = True

    def is_ready(self) -> bool:
        return self._ready

    def detect(self, image_path: str) -> list[Detection]:
        count = random.randint(1, min(3, len(self._organisms)))
        selected = random.sample(self._organisms, count)
        detections = []

        cols = min(count, 2)
        cell_w, cell_h = 0.45, 0.45
        margin = 0.05

        for i, org in enumerate(selected):
            col = i % cols
            row = i // cols
            bbox = BBox(
                x=round(margin + col * 0.50, 2),
                y=round(margin + row * 0.50, 2),
                width=round(cell_w + random.uniform(-0.05, 0.05), 2),
                height=round(cell_h + random.uniform(-0.05, 0.05), 2),
            )
            detections.append(Detection(
                organism_id=org["organism_id"],
                name_cn=org["name_cn"],
                name_scientific=org["name_scientific"],
                confidence=round(random.uniform(0.85, 0.98), 2),
                bbox=bbox,
            ))
        return detections
