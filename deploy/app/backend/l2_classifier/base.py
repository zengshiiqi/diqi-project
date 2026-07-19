"""L2 分类器基类"""
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from PIL import Image


@dataclass
class L2Match:
    organism_id: str
    name_cn: str
    name_scientific: str
    similarity: float
    faiss_index: int


@dataclass
class L2Result:
    model_name: str          # "DINOv2" or "BioCLIP"
    status: str              # "matched" | "unknown" | "error"
    organism_id: str = ""
    name_cn: str = ""
    name_scientific: str = ""
    confidence: float = 0.0
    top_k: list[L2Match] = field(default_factory=list)
    inference_ms: float = 0.0


class BaseL2Classifier(ABC):
    @abstractmethod
    def is_ready(self) -> bool: ...

    @abstractmethod
    def classify(self, image: Image.Image, top_k: int = 5) -> L2Result: ...
