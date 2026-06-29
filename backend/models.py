from pydantic import BaseModel, Field
from typing import Optional


class BBox(BaseModel):
    x: float
    y: float
    width: float
    height: float


class Detection(BaseModel):
    organism_id: str
    name_cn: str
    name_scientific: str
    confidence: float
    bbox: BBox


class DetectResponse(BaseModel):
    image_id: str
    filename: str
    detections: list[Detection]
    image_with_boxes: Optional[str] = None


class Taxonomy(BaseModel):
    phylum: str = ""
    class_name: str = Field(default="", alias="class")
    order: str = ""
    family: str = ""

    model_config = {"populate_by_name": True}


class Characteristics(BaseModel):
    body_size: str = ""
    color_desc: str = ""
    habitat: str = ""
    sensitivity: str = ""


class Ecology(BaseModel):
    feeding: str = ""
    reproduction: str = ""
    distribution: str = ""


class OrganismDetail(BaseModel):
    organism_id: str
    name_cn: str
    name_scientific: str
    taxonomy: Taxonomy = Taxonomy()
    characteristics: Characteristics = Characteristics()
    ecology: Ecology = Ecology()
    image_url: str = ""
    reference: str = ""
    color: str = "#6b7280"


class OrganismSummary(BaseModel):
    organism_id: str
    name_cn: str
    name_scientific: str
    color: str
