from abc import ABC, abstractmethod
from models import Detection


class BaseDetector(ABC):
    @abstractmethod
    def detect(self, image_path: str) -> list[Detection]:
        ...

    @abstractmethod
    def is_ready(self) -> bool:
        ...
