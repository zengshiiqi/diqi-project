import os
import uuid
import base64
from io import BytesIO
from fastapi import APIRouter, UploadFile, File, HTTPException
from PIL import Image, ImageDraw, ImageFont

from models import DetectResponse
from config import UPLOAD_DIR, MAX_UPLOAD_SIZE, ALLOWED_MIME
from detectors import get_detector

router = APIRouter(prefix="/api")
detector = get_detector()

COLOR_MAP = {"l1": "#22c55e", "l2": "#3b82f6", "l3": "#f97316"}


def _draw_boxes(image: Image.Image, detections) -> str:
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


@router.post("/detect", response_model=DetectResponse)
async def detect_image(file: UploadFile = File(...)):
    if file.content_type not in ALLOWED_MIME:
        raise HTTPException(status_code=400, detail="仅支持 JPG/PNG 格式图片")

    contents = await file.read()
    if len(contents) > MAX_UPLOAD_SIZE:
        raise HTTPException(status_code=413, detail="文件大小不能超过 10MB")

    try:
        Image.open(BytesIO(contents)).verify()
    except Exception:
        raise HTTPException(status_code=400, detail="无法解析图片文件")

    os.makedirs(UPLOAD_DIR, exist_ok=True)
    image_id = uuid.uuid4().hex[:12]
    ext = ".jpg" if file.content_type == "image/jpeg" else ".png"
    filepath = os.path.join(UPLOAD_DIR, f"{image_id}{ext}")
    with open(filepath, "wb") as f:
        f.write(contents)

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
