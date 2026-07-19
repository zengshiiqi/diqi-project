import os
import uuid
import base64
from io import BytesIO
from typing import Optional
from fastapi import APIRouter, UploadFile, File, HTTPException, Form
from PIL import Image, ImageDraw, ImageFont

from models import DetectResponse, Detection, BBox
from config import UPLOAD_DIR, MAX_UPLOAD_SIZE, ALLOWED_MIME
from detectors import get_detector

router = APIRouter(prefix="/api")
detector = get_detector()

COLOR_MAP = {"l1": "#22c55e", "l2": "#3b82f6", "l3": "#f97316"}


def _draw_boxes(image: Image.Image, detections: list) -> str:
    draw = ImageDraw.Draw(image)
    w, h = image.size
    for d in detections:
        x1 = int(d.bbox.x * w)
        y1 = int(d.bbox.y * h)
        x2 = int((d.bbox.x + d.bbox.width) * w)
        y2 = int((d.bbox.y + d.bbox.height) * h)
        color = COLOR_MAP.get(d.organism_id, "#ef4444")
        draw.rectangle([x1, y1, x2, y2], outline=color, width=3)
        label = f"{d.name_cn} ({d.confidence:.0%})"
        tw = len(label) * 14 + 8
        draw.rectangle([x1, max(y1 - 22, 0), x1 + tw, max(y1, 22)], fill=color)
        try:
            font = ImageFont.truetype("arial.ttf", 16)
        except OSError:
            font = ImageFont.load_default()
        draw.text((x1 + 4, max(y1 - 20, 2)), label, fill="white", font=font)
    buf = BytesIO()
    image.save(buf, format="JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode()


def _save_upload(contents: bytes, content_type: str) -> tuple[str, str]:
    """保存上传文件，返回 (image_id, filepath)"""
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    image_id = uuid.uuid4().hex[:12]
    ext = ".jpg" if content_type == "image/jpeg" else ".png"
    filepath = os.path.join(UPLOAD_DIR, f"{image_id}{ext}")
    with open(filepath, "wb") as f:
        f.write(contents)
    return image_id, filepath


def _validate_image(file: UploadFile):
    """验证图片格式和大小"""
    if file.content_type not in ALLOWED_MIME:
        raise HTTPException(status_code=400, detail=f"仅支持 JPG/PNG 格式: {file.filename}")


# ============================================================
# 旧接口：单图检测（兼容保留）
# ============================================================
@router.post("/detect", response_model=DetectResponse)
async def detect_image(file: UploadFile = File(...)):
    _validate_image(file)
    contents = await file.read()
    if len(contents) > MAX_UPLOAD_SIZE:
        raise HTTPException(status_code=413, detail="文件超过10MB")

    try:
        Image.open(BytesIO(contents)).verify()
    except Exception:
        raise HTTPException(status_code=400, detail="无法解析图片")

    image_id, filepath = _save_upload(contents, file.content_type)

    if not detector.is_ready():
        raise HTTPException(status_code=503, detail="检测模型未就绪")

    detections = detector.detect(filepath)
    image = Image.open(filepath).convert("RGB")
    image_with_boxes = _draw_boxes(image.copy(), detections) if detections else None

    return DetectResponse(
        image_id=image_id,
        filename=file.filename or f"{image_id}{ext}",
        detections=detections,
        image_with_boxes=image_with_boxes,
    )


# ============================================================
# 新接口：多图分析（整体图 + 局部特征图）
# ============================================================
@router.post("/analyze")
async def analyze_images(
    full_body: UploadFile = File(..., description="整体图（必需）"),
    detail1: Optional[UploadFile] = File(None, description="局部特征1"),
    detail2: Optional[UploadFile] = File(None, description="局部特征2"),
    detail3: Optional[UploadFile] = File(None, description="局部特征3"),
    detail4: Optional[UploadFile] = File(None, description="局部特征4"),
):
    if not detector.is_ready():
        raise HTTPException(status_code=503, detail="检测模型未就绪")

    # ---- 1. L1 分析整体图 ----
    _validate_image(full_body)
    fb_contents = await full_body.read()
    if len(fb_contents) > MAX_UPLOAD_SIZE:
        raise HTTPException(status_code=413, detail="整体图超过10MB")

    fb_id, fb_path = _save_upload(fb_contents, full_body.content_type)

    l1_detections = detector.detect(fb_path)
    image = Image.open(fb_path).convert("RGB")
    image_with_boxes = _draw_boxes(image.copy(), l1_detections) if l1_detections else None

    # ---- 2. L2 分析局部特征图 ----
    l2_results: list[dict] = []
    detail_files = {
        "detail1": detail1,
        "detail2": detail2,
        "detail3": detail3,
        "detail4": detail4,
    }

    for part_name, part_file in detail_files.items():
        if part_file is None:
            continue
        _validate_image(part_file)
        pc = await part_file.read()
        if len(pc) > MAX_UPLOAD_SIZE:
            continue

        pid, ppath = _save_upload(pc, part_file.content_type)

        # L2 推理
        l2_pred = _run_l2_inference(ppath, part_name)

        l2_results.append({
            "part": part_name,
            "part_label": f"局部特征 {part_name[-1]}",
            "image_id": pid,
            "prediction": l2_pred,
        })

    # ---- 3. 拼接完整分类链 ----
    return {
        "image_id": fb_id,
        "filename": full_body.filename or f"{fb_id}.jpg",
        # L1 结果
        "l1_detections": [d.model_dump() for d in l1_detections],
        "l1_image_with_boxes": image_with_boxes,
        # L2 结果
        "l2_results": l2_results,
        # 类别数量
        "l1_count": len(l1_detections),
        "l2_detail_count": len(l2_results),
    }


def _run_l2_inference(image_path: str, part_type: str) -> dict:
    """L2 细粒度推理 — 同时运行 DINOv2 和 BioCLIP [v2]"""
    print(f"[L2-v2] Starting inference on {image_path}")
    from PIL import Image
    result = {"part": part_type, "dinov2": None, "bioclip": None}

    # 尝试 DINOv2
    try:
        from l2_classifier.dinov2 import DinoV2Classifier
        import os
        l2_dir = os.path.join(os.path.dirname(__file__), "..", "..", "..", "l2_species", "outputs", "l2_diptera")
        l2_dir = os.path.abspath(l2_dir)

        if not hasattr(_run_l2_inference, "_dinov2"):
            _run_l2_inference._dinov2 = DinoV2Classifier(model_dir=l2_dir, threshold=0.5)

        dino = _run_l2_inference._dinov2
        if dino.is_ready():
            img = Image.open(image_path).convert("RGB")
            res = dino.classify(img, top_k=3)
            result["dinov2"] = {
                "status": res.status,
                "name_cn": res.name_cn,
                "confidence": round(res.confidence, 3),
                "top_k": [{"name": m.name_cn, "sim": round(m.similarity, 3)} for m in res.top_k[:3]],
                "inference_ms": round(res.inference_ms, 1),
            }
    except Exception as e:
        result["dinov2"] = {"status": "error", "message": str(e)}

    # 尝试 BioCLIP (如果可用)
    try:
        from l2_classifier.bioclip import BioCLIPClassifier
        import os
        l2_dir = os.path.join(os.path.dirname(__file__), "..", "..", "..", "l2_species", "outputs", "l2_bioclip")
        l2_dir = os.path.abspath(l2_dir)

        if not hasattr(_run_l2_inference, "_bioclip"):
            _run_l2_inference._bioclip = BioCLIPClassifier(model_dir=l2_dir, threshold=0.5)

        bioc = _run_l2_inference._bioclip
        if bioc.is_ready():
            img = Image.open(image_path).convert("RGB")
            res = bioc.classify(img, top_k=3)
            result["bioclip"] = {
                "status": res.status,
                "name_cn": res.name_cn,
                "confidence": round(res.confidence, 3),
                "top_k": [{"name": m.name_cn, "sim": round(m.similarity, 3)} for m in res.top_k[:3]],
                "inference_ms": round(res.inference_ms, 1),
            }
    except Exception as e:
        result["bioclip"] = {"status": "not_available", "message": str(e)[:100]}

    return result
