from pydantic import BaseModel, Field
from typing import Optional


class BBox(BaseModel):
    x: float
    y: float
    width: float
    height: float


class L2Match(BaseModel):
    """L2 FAISS 检索返回的单个匹配项"""
    organism_id: str
    name_cn: str
    name_scientific: str
    similarity: float          # 余弦相似度 [0, 1]
    faiss_index: int


class L3Evidence(BaseModel):
    """L3 多维度分析证据"""
    body_size: str = ""
    appendages: str = ""
    body_segments: str = ""
    antennae: str = ""
    body_form: str = ""
    additional_notes: str = ""


class Detection(BaseModel):
    # --- L1 字段 ---
    organism_id: str            # L1 粗分类 ID
    name_cn: str                # L1 中文名
    name_scientific: str        # L1 学名
    confidence: float           # L1 检测置信度 (YOLO)
    bbox: BBox

    # --- L2 细化字段 ---
    l2_status: Optional[str] = None            # "matched" | "unknown" | "not_processed" | "error"
    l2_organism_id: Optional[str] = None       # L2 细粒度物种 ID
    l2_name_cn: Optional[str] = None           # L2 中文名
    l2_name_scientific: Optional[str] = None   # L2 学名
    l2_confidence: Optional[float] = None      # L2 余弦相似度
    l2_top_k: Optional[list[L2Match]] = None   # L2 top-k 匹配列表

    # --- L3 验证字段 ---
    l3_status: Optional[str] = None            # "verified" | "uncertain" | "rejected" | "not_processed" | "error"
    l3_organism_id: Optional[str] = None       # L3 确认的物种 ID
    l3_name_cn: Optional[str] = None           # L3 中文名
    l3_name_scientific: Optional[str] = None   # L3 学名
    l3_confidence: Optional[float] = None      # L3 置信度
    l3_evidence: Optional[L3Evidence] = None   # L3 多维度分析证据
    l3_reasoning: Optional[str] = None         # L3 推理过程
    l3_suggestion: Optional[str] = None        # L3 建议操作


class DetectResponse(BaseModel):
    image_id: str
    filename: str
    detections: list[Detection]
    image_with_boxes: Optional[str] = None


class Taxonomy(BaseModel):
    kingdom: str = ""
    phylum: str = ""
    class_name: str = Field(default="", alias="class")
    order: str = ""
    family: str = ""
    genus: str = ""
    species: str = ""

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


class HarmItem(BaseModel):
    icon: str = ""
    text: str = ""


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
    morphology: list[str] = []
    habits: list[str] = []
    habitat_tags: list[str] = []
    distribution_text: str = ""
    harm: list[HarmItem] = []


class OrganismSummary(BaseModel):
    organism_id: str
    name_cn: str
    name_scientific: str
    color: str
