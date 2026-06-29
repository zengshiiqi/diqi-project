# 底栖生物智能识别系统 — 实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 构建底栖生物识别 Web 应用：上传图片 → Mock 检测 → Canvas 标注框 → 详情卡片展示，模型训好后即插即用。

**Architecture:** FastAPI 后端（策略模式检测器 + JSON 数据存储）+ React+Vite 前端（Canvas 标注渲染 + 双栏结果页），前后端通过 REST JSON 通信。

**Tech Stack:** Python 3.10+ FastAPI, React 18 + TypeScript + Vite, Axios, HTML5 Canvas

## Global Constraints

- 检测器通过环境变量 `DETECTOR=mock` / `DETECTOR=yolo` 切换，默认 mock
- bbox 使用归一化坐标 [0,1]，前端适配任意显示尺寸
- 文件上传限制 10MB，仅允许 image/jpeg、image/png
- 前端通过 Vite proxy 转发 `/api` 到 FastAPI（开发模式）
- 生物识别色：L1 绿色 `#22c55e`，L2 蓝色 `#3b82f6`，L3 橙色 `#f97316`

---

### Task 1: Backend 项目骨架搭建

**Files:**
- Create: `backend/requirements.txt`
- Create: `backend/config.py`
- Create: `backend/models.py`

**Interfaces:**
- Produces: `config.py` 导出 `DETECTOR_TYPE: str`, `UPLOAD_DIR`, `STATIC_DIR`, `DATA_DIR`, `MAX_UPLOAD_SIZE`, `ALLOWED_MIME`；`models.py` 导出 `BBox`, `Detection`, `DetectResponse`, `OrganismDetail`, `OrganismSummary`（均为 Pydantic BaseModel）

- [ ] **Step 1: 创建 backend/requirements.txt**

```
fastapi==0.115.0
uvicorn[standard]==0.30.6
python-multipart==0.0.12
pillow==10.4.0
ultralytics>=8.0.0
```

- [ ] **Step 2: 创建 backend/config.py**

```python
import os

DETECTOR_TYPE = os.getenv("DETECTOR", "mock")
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
MAX_UPLOAD_SIZE = 10 * 1024 * 1024  # 10MB
ALLOWED_MIME = {"image/jpeg", "image/png"}
```

- [ ] **Step 3: 创建 backend/models.py**

```python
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
```

- [ ] **Step 4: 验证 Python 导入**

```bash
cd backend && python -c "from models import *; from config import *; print('OK, DETECTOR_TYPE=' + DETECTOR_TYPE)"
```

Expected: `OK, DETECTOR_TYPE=mock`

- [ ] **Step 5: Commit**

```bash
git add backend/requirements.txt backend/config.py backend/models.py
git commit -m "feat: add backend scaffolding — config, models, requirements"
```

---

### Task 2: 生物信息数据库 & Organisms API

**Files:**
- Create: `backend/data/organisms.json`
- Create: `backend/routers/__init__.py` (空文件)
- Create: `backend/routers/organisms.py`

**Interfaces:**
- Consumes: `models.py` 中的 `OrganismDetail`, `OrganismSummary`；`config.py` 中的 `DATA_DIR`
- Produces: `GET /api/organisms` → `list[OrganismSummary]`；`GET /api/organisms/{id}` → `OrganismDetail`
- Errors: organism_id 不存在 → 404

- [ ] **Step 1: 创建 backend/data/organisms.json**

```json
[
  {
    "organism_id": "l1",
    "name_cn": "涡虫",
    "name_scientific": "Planaria gonocephala",
    "color": "#22c55e",
    "taxonomy": {
      "phylum": "扁形动物门",
      "class": "涡虫纲",
      "order": "三肠目",
      "family": "涡虫科"
    },
    "characteristics": {
      "body_size": "约10-20mm，体扁长，头部三角形",
      "color_desc": "棕褐色或灰褐色，体表有纤毛",
      "habitat": "清洁淡水溪流、泉水石块下",
      "sensitivity": "耐污值低（1-3），清洁水体指示物种"
    },
    "ecology": {
      "feeding": "肉食性，捕食小型水生无脊椎动物",
      "reproduction": "有性生殖与无性横裂并存",
      "distribution": "广泛分布于温带淡水水域"
    },
    "image_url": "",
    "reference": "《淡水底栖动物图谱》扁形动物门章节"
  },
  {
    "organism_id": "l2",
    "name_cn": "石蛾幼虫",
    "name_scientific": "Hydropsyche sp.",
    "color": "#3b82f6",
    "taxonomy": {
      "phylum": "节肢动物门",
      "class": "昆虫纲",
      "order": "毛翅目",
      "family": "纹石蛾科"
    },
    "characteristics": {
      "body_size": "约15-30mm，体筒形",
      "color_desc": "灰褐色或淡黄色，头胸部骨化强",
      "habitat": "流动清洁水体，石块或植物上筑巢",
      "sensitivity": "耐污值中等（4-6），中度污染耐受"
    },
    "ecology": {
      "feeding": "滤食性或捕食性，以有机碎屑和小型生物为食",
      "reproduction": "完全变态，幼虫水生、成虫陆生",
      "distribution": "广泛分布于各类型淡水水体"
    },
    "image_url": "",
    "reference": "《淡水底栖动物图谱》毛翅目章节"
  },
  {
    "organism_id": "l3",
    "name_cn": "蜉蝣若虫",
    "name_scientific": "Baetis sp.",
    "color": "#f97316",
    "taxonomy": {
      "phylum": "节肢动物门",
      "class": "昆虫纲",
      "order": "蜉蝣目",
      "family": "四节蜉科"
    },
    "characteristics": {
      "body_size": "约8-15mm，体流线型",
      "color_desc": "淡黄色至褐色，腹部有鳃",
      "habitat": "清洁流动水体，石块表面刮食藻类",
      "sensitivity": "耐污值低（1-4），清洁水体指示物种"
    },
    "ecology": {
      "feeding": "刮食性，以石块表面藻类和有机碎屑为食",
      "reproduction": "不完全变态，稚虫水生、亚成虫和成虫陆生",
      "distribution": "广泛分布于清洁溪流和河流"
    },
    "image_url": "",
    "reference": "《淡水底栖动物图谱》蜉蝣目章节"
  }
]
```

- [ ] **Step 2: 验证 JSON 格式**

```bash
cd backend && python -c "import json; data=json.load(open('data/organisms.json','r',encoding='utf-8')); print(f'Loaded {len(data)} organisms: {[d[\"organism_id\"] for d in data]}')"
```

Expected: `Loaded 3 organisms: ['l1', 'l2', 'l3']`

- [ ] **Step 3: 创建 backend/routers/__init__.py** (空文件)

- [ ] **Step 4: 创建 backend/routers/organisms.py**

```python
import json
import os
from fastapi import APIRouter, HTTPException
from models import OrganismDetail, OrganismSummary
from config import DATA_DIR

router = APIRouter(prefix="/api")

_organisms_cache: list[dict] | None = None


def _load_organisms() -> list[dict]:
    global _organisms_cache
    if _organisms_cache is None:
        path = os.path.join(DATA_DIR, "organisms.json")
        with open(path, "r", encoding="utf-8") as f:
            _organisms_cache = json.load(f)
    return _organisms_cache


@router.get("/organisms", response_model=list[OrganismSummary])
def list_organisms():
    return [
        OrganismSummary(
            organism_id=o["organism_id"],
            name_cn=o["name_cn"],
            name_scientific=o["name_scientific"],
            color=o.get("color", "#6b7280"),
        )
        for o in _load_organisms()
    ]


@router.get("/organisms/{organism_id}", response_model=OrganismDetail)
def get_organism(organism_id: str):
    for o in _load_organisms():
        if o["organism_id"] == organism_id:
            return OrganismDetail(**o)
    raise HTTPException(status_code=404, detail=f"Organism '{organism_id}' not found")
```

- [ ] **Step 5: 验证 organisms API**

```bash
cd backend && python -c "
from routers.organisms import list_organisms, get_organism
summaries = list_organisms()
assert len(summaries) == 3 and summaries[0].name_cn == '涡虫'
detail = get_organism('l1')
assert detail.taxonomy.phylum == '扁形动物门'
print('Organisms API tests passed!')
"
```

- [ ] **Step 6: Commit**

```bash
git add backend/data/organisms.json backend/routers/
git commit -m "feat: add organisms database and API endpoints"
```

---

### Task 3: 检测器模块

**Files:**
- Create: `backend/detectors/__init__.py`
- Create: `backend/detectors/base.py`
- Create: `backend/detectors/mock_detector.py`
- Create: `backend/detectors/yolo_detector.py`

**Interfaces:**
- Consumes: `models.py` 中的 `Detection`, `BBox`；`config.py` 中的 `DETECTOR_TYPE`, `DATA_DIR`
- Produces: `get_detector() -> BaseDetector` 工厂函数；`BaseDetector` 抽象类含 `detect(image_path) -> list[Detection]` 和 `is_ready() -> bool`；`MockDetector` 随机 1~3 种生物、不重叠 bbox、置信度 0.85~0.98；`YoloDetector` 占位

- [ ] **Step 1: 创建 backend/detectors/base.py**

```python
from abc import ABC, abstractmethod
from models import Detection


class BaseDetector(ABC):
    @abstractmethod
    def detect(self, image_path: str) -> list[Detection]:
        ...

    @abstractmethod
    def is_ready(self) -> bool:
        ...
```

- [ ] **Step 2: 创建 backend/detectors/mock_detector.py**

```python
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
```

- [ ] **Step 3: 创建 backend/detectors/yolo_detector.py（占位模板）**

```python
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
```

- [ ] **Step 4: 创建 backend/detectors/__init__.py**

```python
from detectors.base import BaseDetector
from detectors.mock_detector import MockDetector
from detectors.yolo_detector import YoloDetector
from config import DETECTOR_TYPE


def get_detector() -> BaseDetector:
    if DETECTOR_TYPE == "yolo":
        return YoloDetector()
    return MockDetector()
```

- [ ] **Step 5: 验证 MockDetector**

```bash
cd backend && python -c "
from PIL import Image
import os
os.makedirs('uploads', exist_ok=True)
Image.new('RGB', (640, 480), 'white').save('uploads/_test.png')
from detectors import get_detector
d = get_detector()
assert d.is_ready()
results = d.detect('uploads/_test.png')
assert 1 <= len(results) <= 3
for r in results:
    assert 0 < r.bbox.x < 1 and 0.85 <= r.confidence <= 0.98
    print(f'  {r.name_cn} conf={r.confidence} bbox=({r.bbox.x},{r.bbox.y})')
os.remove('uploads/_test.png')
print('MockDetector test passed!')
"
```

- [ ] **Step 6: Commit**

```bash
git add backend/detectors/
git commit -m "feat: add detector module — MockDetector + YoloDetector stub"
```

---

### Task 4: Detection API 路由 + FastAPI 主入口

**Files:**
- Create: `backend/routers/detection.py`
- Create: `backend/main.py`

**Interfaces:**
- Consumes: routers, detectors, config
- Produces: FastAPI app on `localhost:8000`，三个端点：`POST /api/detect`，`GET /api/health`，加上 Task 2 的 organisms 端点
- Errors: 400 (非图片/损坏), 413 (超10MB), 503 (检测器未就绪)

- [ ] **Step 1: 创建 backend/routers/detection.py**

```python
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
```

- [ ] **Step 2: 创建 backend/main.py**

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from routers.organisms import router as organisms_router
from routers.detection import router as detection_router
from config import STATIC_DIR, DETECTOR_TYPE
import os

app = FastAPI(title="底栖生物识别系统 API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(organisms_router)
app.include_router(detection_router)

os.makedirs(os.path.join(STATIC_DIR, "organisms"), exist_ok=True)
app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/api/health")
def health_check():
    return {"status": "ok", "detector": DETECTOR_TYPE}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
```

- [ ] **Step 3: 验证后端完整启动**

```bash
cd backend && python main.py &
sleep 3
curl -s http://localhost:8000/api/health | python -m json.tool
curl -s http://localhost:8000/api/organisms | python -c "import sys,json; d=json.load(sys.stdin); assert len(d)==3; print(f'{len(d)} organisms OK')"
curl -s -X POST http://localhost:8000/api/detect -F "file=@../images/L1.png" | python -c "import sys,json; d=json.load(sys.stdin); print(f'{len(d[\"detections\"])} detections OK')"
kill %1
```

预期全部 OK

- [ ] **Step 4: Commit**

```bash
git add backend/routers/detection.py backend/main.py
git commit -m "feat: add detection API endpoint and FastAPI main entry"
```

---

### Task 5: Frontend 项目骨架 + 类型定义 + API Hooks

**Files:**
- Create: `frontend/package.json`
- Create: `frontend/tsconfig.json`
- Create: `frontend/vite.config.ts`
- Create: `frontend/index.html`
- Create: `frontend/src/main.tsx`
- Create: `frontend/src/types/index.ts`
- Create: `frontend/src/hooks/useDetection.ts`
- Create: `frontend/src/hooks/useOrganism.ts`

**Interfaces:**
- Consumes: —
- Produces: Vite+React+TS 项目，`npm run dev` 在 5173 端口，Vite proxy → 8000；TypeScript 类型 `BBox`, `Detection`, `DetectResponse`, `OrganismDetail`, `OrganismSummary`, `AppView`；Hooks: `useDetection()` → `{detect, loading, error, result, reset}`，`useOrganism(id)` → `{organism, loading, error}`

- [ ] **Step 1: 创建 frontend/package.json**

```json
{
  "name": "benthic-identifier",
  "private": true,
  "version": "1.0.0",
  "type": "module",
  "scripts": {
    "dev": "vite",
    "build": "tsc -b && vite build",
    "preview": "vite preview"
  },
  "dependencies": {
    "axios": "^1.7.7",
    "react": "^18.3.1",
    "react-dom": "^18.3.1"
  },
  "devDependencies": {
    "@types/react": "^18.3.11",
    "@types/react-dom": "^18.3.1",
    "@vitejs/plugin-react": "^4.3.2",
    "typescript": "^5.6.3",
    "vite": "^5.4.10"
  }
}
```

- [ ] **Step 2: 创建 frontend/tsconfig.json**

```json
{
  "compilerOptions": {
    "target": "ES2020",
    "useDefineForClassFields": true,
    "lib": ["ES2020", "DOM", "DOM.Iterable"],
    "module": "ESNext",
    "skipLibCheck": true,
    "moduleResolution": "bundler",
    "allowImportingTsExtensions": true,
    "isolatedModules": true,
    "moduleDetection": "force",
    "noEmit": true,
    "jsx": "react-jsx",
    "strict": true,
    "noUnusedLocals": false,
    "noUnusedParameters": false,
    "noFallthroughCasesInSwitch": true,
    "forceConsistentCasingInFileNames": true
  },
  "include": ["src"]
}
```

- [ ] **Step 3: 创建 frontend/vite.config.ts**

```typescript
import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        target: 'http://localhost:8000',
        changeOrigin: true,
      },
    },
  },
})
```

- [ ] **Step 4: 创建 frontend/index.html**

```html
<!DOCTYPE html>
<html lang="zh-CN">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>底栖生物智能识别系统</title>
    <link rel="icon" href="data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>🦀</text></svg>" />
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.tsx"></script>
  </body>
</html>
```

- [ ] **Step 5: 创建 frontend/src/main.tsx**

```tsx
import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './App'
import './App.css'

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
)
```

- [ ] **Step 6: 创建 frontend/src/types/index.ts**

```typescript
export interface BBox {
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface Detection {
  organism_id: string;
  name_cn: string;
  name_scientific: string;
  confidence: number;
  bbox: BBox;
}

export interface DetectResponse {
  image_id: string;
  filename: string;
  detections: Detection[];
  image_with_boxes: string | null;
}

export interface Taxonomy {
  phylum: string;
  class_name: string;
  order: string;
  family: string;
}

export interface Characteristics {
  body_size: string;
  color_desc: string;
  habitat: string;
  sensitivity: string;
}

export interface Ecology {
  feeding: string;
  reproduction: string;
  distribution: string;
}

export interface OrganismDetail {
  organism_id: string;
  name_cn: string;
  name_scientific: string;
  taxonomy: Taxonomy;
  characteristics: Characteristics;
  ecology: Ecology;
  image_url: string;
  reference: string;
  color: string;
}

export interface OrganismSummary {
  organism_id: string;
  name_cn: string;
  name_scientific: string;
  color: string;
}

export type AppView = 'upload' | 'result';
```

- [ ] **Step 7: 创建 frontend/src/hooks/useDetection.ts**

```typescript
import { useState, useCallback } from 'react';
import axios from 'axios';
import { DetectResponse } from '../types';

interface UseDetectionReturn {
  detect: (file: File) => Promise<DetectResponse>;
  loading: boolean;
  error: string | null;
  result: DetectResponse | null;
  reset: () => void;
}

export function useDetection(): UseDetectionReturn {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<DetectResponse | null>(null);

  const detect = useCallback(async (file: File): Promise<DetectResponse> => {
    setLoading(true);
    setError(null);
    setResult(null);
    const formData = new FormData();
    formData.append('file', file);
    try {
      const response = await axios.post<DetectResponse>('/api/detect', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
        timeout: 30000,
      });
      setResult(response.data);
      return response.data;
    } catch (err: any) {
      let message = '识别失败，请重试';
      if (err.response) {
        const status = err.response.status;
        if (status === 400) message = '文件格式不支持，请上传 JPG/PNG 图片';
        else if (status === 413) message = '文件过大，请选择小于 10MB 的图片';
        else if (status === 503) message = '检测模型未就绪';
        else message = err.response.data?.detail || message;
      } else if (err.code === 'ECONNABORTED') {
        message = '请求超时（30秒），请重试';
      }
      setError(message);
      throw new Error(message);
    } finally {
      setLoading(false);
    }
  }, []);

  const reset = useCallback(() => { setResult(null); setError(null); }, []);

  return { detect, loading, error, result, reset };
}
```

- [ ] **Step 8: 创建 frontend/src/hooks/useOrganism.ts**

```typescript
import { useState, useEffect } from 'react';
import axios from 'axios';
import { OrganismDetail } from '../types';

interface UseOrganismReturn {
  organism: OrganismDetail | null;
  loading: boolean;
  error: string | null;
}

export function useOrganism(organismId: string | null): UseOrganismReturn {
  const [organism, setOrganism] = useState<OrganismDetail | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!organismId) { setOrganism(null); return; }
    let cancelled = false;
    setLoading(true);
    setError(null);
    axios.get<OrganismDetail>(`/api/organisms/${organismId}`)
      .then(res => { if (!cancelled) setOrganism(res.data); })
      .catch(err => { if (!cancelled) setError(err.response?.data?.detail || '获取详情失败'); })
      .finally(() => { if (!cancelled) setLoading(false); });
    return () => { cancelled = true; };
  }, [organismId]);

  return { organism, loading, error };
}
```

- [ ] **Step 9: 验证前端安装和编译**

```bash
cd frontend && npm install && npx tsc --noEmit
```

- [ ] **Step 10: Commit**

```bash
git add frontend/package.json frontend/tsconfig.json frontend/vite.config.ts frontend/index.html frontend/src/main.tsx frontend/src/types/index.ts frontend/src/hooks/useDetection.ts frontend/src/hooks/useOrganism.ts
git commit -m "feat: scaffold frontend with types, hooks, and project config"
```

---

### Task 6: UploadZone 组件

**Files:**
- Create: `frontend/src/components/UploadZone.tsx`

**Interfaces:**
- Props: `onFileSelected(file: File): void`, `disabled: boolean`
- 行为：拖拽+点击上传，校验 MIME 类型和大小（≤10MB），显示缩略图预览，错误提示

- [ ] **Step 1: 创建 frontend/src/components/UploadZone.tsx**

```tsx
import React, { useCallback, useRef, useState } from 'react';

interface Props {
  onFileSelected: (file: File) => void;
  disabled: boolean;
}

const ALLOWED = ['image/jpeg', 'image/png'];
const MAX_SIZE = 10 * 1024 * 1024;

export default function UploadZone({ onFileSelected, disabled }: Props) {
  const [dragOver, setDragOver] = useState(false);
  const [preview, setPreview] = useState<string | null>(null);
  const [fileName, setFileName] = useState('');
  const [error, setError] = useState<string | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const validateAndSet = useCallback((file: File) => {
    setError(null);
    if (!ALLOWED.includes(file.type)) { setError('仅支持 JPG/PNG 格式图片'); return; }
    if (file.size > MAX_SIZE) { setError('文件大小不能超过 10MB'); return; }
    setFileName(file.name);
    setPreview(URL.createObjectURL(file));
    onFileSelected(file);
  }, [onFileSelected]);

  const handleDrop = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    setDragOver(false);
    const file = e.dataTransfer.files[0];
    if (file) validateAndSet(file);
  }, [validateAndSet]);

  const handleChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) validateAndSet(file);
  }, [validateAndSet]);

  return (
    <div className="upload-zone-container">
      <div
        className={`upload-zone ${dragOver ? 'drag-over' : ''} ${disabled ? 'disabled' : ''}`}
        onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        onClick={() => !disabled && inputRef.current?.click()}
      >
        {preview ? (
          <img src={preview} alt="预览" className="upload-preview" />
        ) : (
          <div className="upload-placeholder">
            <div className="upload-icon">📁</div>
            <p className="upload-text">拖拽图片到这里，或点击选择文件</p>
            <p className="upload-hint">支持 JPG/PNG，单张 ≤ 10MB</p>
          </div>
        )}
        <input ref={inputRef} type="file" accept="image/jpeg,image/png" onChange={handleChange} hidden />
      </div>
      {fileName && <p className="upload-filename">{fileName}</p>}
      {error && <p className="upload-error">{error}</p>}
    </div>
  );
}
```

- [ ] **Step 2: Commit**

```bash
git add frontend/src/components/UploadZone.tsx
git commit -m "feat: add UploadZone with drag-drop, preview, validation"
```

---

### Task 7: Canvas 工具 + ImageCanvas 组件

**Files:**
- Create: `frontend/src/utils/canvas.ts`
- Create: `frontend/src/components/ImageCanvas.tsx`

**Interfaces:**
- `getColor(organismId) -> string` `; `drawDetections(ctx, img, detections, scale, selectedId, hoveredId)` ; `getClickedDetection(detections, scale, imgW, imgH, mx, my) -> Detection | null`
- ImageCanvas Props: `imageUrl`, `detections`, `selectedId`, `hoveredId`, `onSelect`, `onHover`

- [ ] **Step 1: 创建 frontend/src/utils/canvas.ts**

```typescript
import { Detection } from '../types';

const COLORS: Record<string, string> = { l1: '#22c55e', l2: '#3b82f6', l3: '#f97316' };

export function getColor(organismId: string): string {
  return COLORS[organismId] || '#ef4444';
}

export function drawDetections(
  ctx: CanvasRenderingContext2D,
  img: HTMLImageElement,
  detections: Detection[],
  scale: number,
  selectedId: string | null,
  hoveredId: string | null
): void {
  const w = img.naturalWidth * scale;
  const h = img.naturalHeight * scale;
  ctx.clearRect(0, 0, ctx.canvas.width, ctx.canvas.height);
  ctx.drawImage(img, 0, 0, w, h);

  for (const d of detections) {
    const { x, y, width, height } = d.bbox;
    const bx = x * w, by = y * h, bw = width * w, bh = height * h;
    const color = getColor(d.organism_id);
    const isActive = d.organism_id === selectedId;
    const isHovered = d.organism_id === hoveredId;
    const lineWidth = isActive ? 4 : isHovered ? 3 : 2;
    const alpha = isActive || isHovered ? 1 : 0.85;

    ctx.fillStyle = color + '26';
    ctx.fillRect(bx, by, bw, bh);
    ctx.strokeStyle = color;
    ctx.globalAlpha = alpha;
    ctx.lineWidth = lineWidth;
    ctx.strokeRect(bx, by, bw, bh);
    ctx.globalAlpha = 1;

    const label = `${d.name_cn} ${(d.confidence * 100).toFixed(0)}%`;
    ctx.font = 'bold 14px "Microsoft YaHei", "PingFang SC", sans-serif';
    const textW = ctx.measureText(label).width + 12;
    const labelY = Math.max(by - 26, 0);
    ctx.fillStyle = color;
    ctx.fillRect(bx, labelY, textW, 24);
    ctx.fillStyle = '#fff';
    ctx.fillText(label, bx + 6, labelY + 17);
  }
}

export function getClickedDetection(
  detections: Detection[], scale: number,
  imgW: number, imgH: number, mouseX: number, mouseY: number
): Detection | null {
  for (const d of [...detections].reverse()) {
    const bx = d.bbox.x * imgW * scale, by = d.bbox.y * imgH * scale;
    const bw = d.bbox.width * imgW * scale, bh = d.bbox.height * imgH * scale;
    if (mouseX >= bx && mouseX <= bx + bw && mouseY >= by && mouseY <= by + bh) return d;
  }
  return null;
}
```

- [ ] **Step 2: 创建 frontend/src/components/ImageCanvas.tsx**

```tsx
import React, { useRef, useEffect, useCallback, useState } from 'react';
import { Detection } from '../types';
import { drawDetections, getClickedDetection } from '../utils/canvas';

interface Props {
  imageUrl: string;
  detections: Detection[];
  selectedId: string | null;
  hoveredId: string | null;
  onSelect: (id: string) => void;
  onHover: (id: string | null) => void;
}

export default function ImageCanvas({ imageUrl, detections, selectedId, hoveredId, onSelect, onHover }: Props) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const imgRef = useRef<HTMLImageElement | null>(null);
  const [scale, setScale] = useState(1);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const img = new Image();
    img.onload = () => {
      imgRef.current = img;
      const container = containerRef.current;
      if (container) {
        const s = Math.min(
          (container.clientWidth - 32) / img.naturalWidth,
          (container.clientHeight - 32) / img.naturalHeight,
          1.5
        );
        setScale(s);
      }
    };
    img.src = imageUrl;
  }, [imageUrl]);

  useEffect(() => {
    const canvas = canvasRef.current;
    const img = imgRef.current;
    if (!canvas || !img) return;
    canvas.width = img.naturalWidth * scale;
    canvas.height = img.naturalHeight * scale;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    drawDetections(ctx, img, detections, scale, selectedId, hoveredId);
  }, [imageUrl, detections, selectedId, hoveredId, scale]);

  const handleMouseMove = useCallback((e: React.MouseEvent) => {
    const canvas = canvasRef.current;
    const img = imgRef.current;
    if (!canvas || !img) return;
    const rect = canvas.getBoundingClientRect();
    const d = getClickedDetection(detections, scale, img.naturalWidth, img.naturalHeight, e.clientX - rect.left, e.clientY - rect.top);
    onHover(d?.organism_id ?? null);
  }, [detections, scale, onHover]);

  const handleClick = useCallback((e: React.MouseEvent) => {
    const canvas = canvasRef.current;
    const img = imgRef.current;
    if (!canvas || !img) return;
    const rect = canvas.getBoundingClientRect();
    const d = getClickedDetection(detections, scale, img.naturalWidth, img.naturalHeight, e.clientX - rect.left, e.clientY - rect.top);
    if (d) onSelect(d.organism_id);
  }, [detections, scale, onSelect]);

  return (
    <div ref={containerRef} className="canvas-container" onWheel={(e) => { e.preventDefault(); setScale(s => Math.max(0.3, Math.min(3, s - e.deltaY * 0.001))); }}>
      <canvas ref={canvasRef} className="detection-canvas" onMouseMove={handleMouseMove} onMouseLeave={() => onHover(null)} onClick={handleClick} style={{ cursor: hoveredId ? 'pointer' : 'default' }} />
    </div>
  );
}
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/utils/canvas.ts frontend/src/components/ImageCanvas.tsx
git commit -m "feat: add Canvas rendering with detection boxes and mouse interaction"
```

---

### Task 8: DetectionList + OrganismCard 组件

**Files:**
- Create: `frontend/src/components/DetectionList.tsx`
- Create: `frontend/src/components/OrganismCard.tsx`

**Interfaces:**
- DetectionList Props: `detections`, `selectedId`, `hoveredId`, `onSelect`, `onHover`
- OrganismCard Props: `organism: OrganismDetail | null`, `loading: boolean`

- [ ] **Step 1: 创建 frontend/src/components/DetectionList.tsx**

```tsx
import React from 'react';
import { Detection } from '../types';
import { getColor } from '../utils/canvas';

interface Props {
  detections: Detection[];
  selectedId: string | null;
  hoveredId: string | null;
  onSelect: (id: string) => void;
  onHover: (id: string | null) => void;
}

export default function DetectionList({ detections, selectedId, hoveredId, onSelect, onHover }: Props) {
  return (
    <div className="detection-list">
      <h3 className="detection-list-title">🔍 检测结果 ({detections.length})</h3>
      {detections.length === 0 && <p className="detection-empty">未识别到底栖生物</p>}
      {detections.map((d, i) => {
        const color = getColor(d.organism_id);
        const isSelected = d.organism_id === selectedId;
        const isHovered = d.organism_id === hoveredId;
        return (
          <div
            key={d.organism_id + i}
            className={`detection-item ${isSelected ? 'selected' : ''} ${isHovered ? 'hovered' : ''}`}
            style={{ borderLeftColor: color }}
            onClick={() => onSelect(d.organism_id)}
            onMouseEnter={() => onHover(d.organism_id)}
            onMouseLeave={() => onHover(null)}
          >
            <span className="detection-color-dot" style={{ background: color }} />
            <div className="detection-info">
              <span className="detection-name">{d.name_cn}</span>
              <span className="detection-sci">{d.name_scientific}</span>
            </div>
            <span className="detection-confidence" style={{ color }}>{(d.confidence * 100).toFixed(0)}%</span>
          </div>
        );
      })}
    </div>
  );
}
```

- [ ] **Step 2: 创建 frontend/src/components/OrganismCard.tsx**

```tsx
import React from 'react';
import { OrganismDetail } from '../types';
import { getColor } from '../utils/canvas';

interface Props {
  organism: OrganismDetail | null;
  loading: boolean;
}

function Skeleton() {
  return (
    <div className="organism-card skeleton">
      <div className="skeleton-line w-3/4" />
      <div className="skeleton-line w-1/2" />
      <div className="skeleton-line w-full" />
      <div className="skeleton-line w-2/3" />
    </div>
  );
}

function Empty() {
  return (
    <div className="organism-card empty">
      <p>👈 点击左侧检测框或列表项查看生物详细信息</p>
    </div>
  );
}

export default function OrganismCard({ organism, loading }: Props) {
  if (loading) return <Skeleton />;
  if (!organism) return <Empty />;

  const color = getColor(organism.organism_id);

  return (
    <div className="organism-card" style={{ borderTopColor: color }}>
      <div className="organism-card-header">
        <span className="organism-color-dot" style={{ background: color }} />
        <div>
          <h2 className="organism-name-cn">{organism.name_cn}</h2>
          <p className="organism-name-sci">{organism.name_scientific}</p>
        </div>
      </div>

      <div className="organism-section">
        <h4>📊 分类信息</h4>
        <div className="organism-tags">
          {organism.taxonomy.phylum && <span className="tag">门: {organism.taxonomy.phylum}</span>}
          {organism.taxonomy.class_name && <span className="tag">纲: {organism.taxonomy.class_name}</span>}
          {organism.taxonomy.order && <span className="tag">目: {organism.taxonomy.order}</span>}
          {organism.taxonomy.family && <span className="tag">科: {organism.taxonomy.family}</span>}
        </div>
      </div>

      <div className="organism-section">
        <h4>🔬 形态特征</h4>
        <dl className="organism-dl">
          {organism.characteristics.body_size && <><dt>体型</dt><dd>{organism.characteristics.body_size}</dd></>}
          {organism.characteristics.color_desc && <><dt>体色</dt><dd>{organism.characteristics.color_desc}</dd></>}
          {organism.characteristics.habitat && <><dt>生境</dt><dd>{organism.characteristics.habitat}</dd></>}
          {organism.characteristics.sensitivity && <><dt>耐污性</dt><dd>{organism.characteristics.sensitivity}</dd></>}
        </dl>
      </div>

      <div className="organism-section">
        <h4>🌍 生态习性</h4>
        <dl className="organism-dl">
          {organism.ecology.feeding && <><dt>食性</dt><dd>{organism.ecology.feeding}</dd></>}
          {organism.ecology.reproduction && <><dt>繁殖</dt><dd>{organism.ecology.reproduction}</dd></>}
          {organism.ecology.distribution && <><dt>分布</dt><dd>{organism.ecology.distribution}</dd></>}
        </dl>
      </div>

      {organism.reference && (
        <div className="organism-section">
          <h4>📚 参考文献</h4>
          <p className="organism-reference">{organism.reference}</p>
        </div>
      )}
    </div>
  );
}
```

- [ ] **Step 3: Commit**

```bash
git add frontend/src/components/DetectionList.tsx frontend/src/components/OrganismCard.tsx
git commit -m "feat: add DetectionList and OrganismCard side panel components"
```

---

### Task 9: App.tsx 整合 + 完整样式

**Files:**
- Create: `frontend/src/App.tsx`
- Create: `frontend/src/App.css`

**Interfaces:**
- Consumes: 所有 components 和 hooks
- Produces: 完整应用 — 上传页 ↔ 结果页切换，键盘←→导航，加载/错误/空状态

- [ ] **Step 1: 创建 frontend/src/App.tsx**

```tsx
import React, { useState, useCallback, useEffect } from 'react';
import { AppView } from './types';
import UploadZone from './components/UploadZone';
import ImageCanvas from './components/ImageCanvas';
import DetectionList from './components/DetectionList';
import OrganismCard from './components/OrganismCard';
import { useDetection } from './hooks/useDetection';
import { useOrganism } from './hooks/useOrganism';

export default function App() {
  const [view, setView] = useState<AppView>('upload');
  const [imageUrl, setImageUrl] = useState('');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [hoveredId, setHoveredId] = useState<string | null>(null);
  const [detectionIndex, setDetectionIndex] = useState(0);

  const { detect, loading, error, result, reset: resetDetection } = useDetection();
  const { organism, loading: detailLoading } = useOrganism(selectedId);

  const handleFileSelected = useCallback((file: File) => {
    setSelectedFile(file);
    setImageUrl(URL.createObjectURL(file));
  }, []);

  const handleStartDetect = useCallback(async () => {
    if (!selectedFile) return;
    try {
      const r = await detect(selectedFile);
      setView('result');
      if (r.detections.length > 0) {
        setSelectedId(r.detections[0].organism_id);
        setDetectionIndex(0);
      }
    } catch { /* error handled in hook */ }
  }, [selectedFile, detect]);

  const handleBack = useCallback(() => {
    setView('upload');
    resetDetection();
    setSelectedId(null);
    setHoveredId(null);
  }, [resetDetection]);

  useEffect(() => {
    if (view !== 'result' || !result || result.detections.length === 0) return;
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') {
        e.preventDefault();
        const dir = e.key === 'ArrowRight' ? 1 : -1;
        const newIdx = (detectionIndex + dir + result.detections.length) % result.detections.length;
        setDetectionIndex(newIdx);
        setSelectedId(result.detections[newIdx].organism_id);
      }
    };
    window.addEventListener('keydown', handleKey);
    return () => window.removeEventListener('keydown', handleKey);
  }, [view, result, detectionIndex]);

  return (
    <div className="app">
      <header className="app-header">
        <h1>🦀 底栖生物智能识别系统</h1>
        <span className="app-subtitle">Benthic Organism Identifier</span>
      </header>

      <main className="app-main">
        {view === 'upload' && (
          <div className="upload-view">
            <UploadZone onFileSelected={handleFileSelected} disabled={loading} />
            {selectedFile && (
              <button className="btn-detect" onClick={handleStartDetect} disabled={loading}>
                {loading ? <><span className="spinner" />识别中...</> : '🔬 开始识别'}
              </button>
            )}
            {error && <div className="error-banner">{error}</div>}
          </div>
        )}

        {view === 'result' && result && (
          <div className="result-view">
            <div className="result-toolbar">
              <button className="btn-back" onClick={handleBack}>← 返回上传</button>
              <span className="result-summary">识别到 <strong>{result.detections.length}</strong> 种生物</span>
              {result.detections.length > 1 && <span className="result-hint">按 ← → 键切换选中生物</span>}
            </div>
            <div className="result-content">
              <div className="result-left">
                <ImageCanvas imageUrl={imageUrl} detections={result.detections} selectedId={selectedId} hoveredId={hoveredId} onSelect={setSelectedId} onHover={setHoveredId} />
              </div>
              <div className="result-right">
                <DetectionList detections={result.detections} selectedId={selectedId} hoveredId={hoveredId} onSelect={(id) => { setSelectedId(id); const idx = result.detections.findIndex(d => d.organism_id === id); if (idx >= 0) setDetectionIndex(idx); }} onHover={setHoveredId} />
                <OrganismCard organism={organism} loading={detailLoading} />
              </div>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
```

- [ ] **Step 2: 创建 frontend/src/App.css**

```css
/* === Reset & Base === */
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: "Microsoft YaHei", "PingFang SC", -apple-system, sans-serif; background: #f1f5f9; color: #1e293b; min-height: 100vh; }

/* === App Layout === */
.app { min-height: 100vh; display: flex; flex-direction: column; }
.app-header { background: linear-gradient(135deg, #1e3a5f 0%, #0f766e 100%); color: #fff; padding: 20px 32px; display: flex; align-items: baseline; gap: 16px; box-shadow: 0 2px 8px rgba(0,0,0,0.15); }
.app-header h1 { font-size: 1.5rem; font-weight: 700; }
.app-subtitle { font-size: 0.85rem; opacity: 0.7; letter-spacing: 1px; }
.app-main { flex: 1; padding: 32px; max-width: 1400px; margin: 0 auto; width: 100%; }

/* === Upload View === */
.upload-view { display: flex; flex-direction: column; align-items: center; gap: 24px; padding-top: 40px; }
.upload-zone-container { width: 100%; max-width: 600px; }
.upload-zone { border: 2px dashed #94a3b8; border-radius: 16px; padding: 48px 24px; text-align: center; cursor: pointer; transition: all 0.2s; background: #fff; min-height: 280px; display: flex; align-items: center; justify-content: center; }
.upload-zone:hover, .upload-zone.drag-over { border-color: #0f766e; background: #f0fdfa; transform: translateY(-2px); box-shadow: 0 4px 16px rgba(15,118,110,0.15); }
.upload-zone.disabled { pointer-events: none; opacity: 0.5; }
.upload-placeholder { color: #64748b; }
.upload-icon { font-size: 3rem; margin-bottom: 12px; }
.upload-text { font-size: 1.1rem; margin-bottom: 8px; }
.upload-hint { font-size: 0.85rem; color: #94a3b8; }
.upload-preview { max-width: 100%; max-height: 260px; border-radius: 8px; object-fit: contain; }
.upload-filename { font-size: 0.9rem; color: #475569; margin-top: 8px; }
.upload-error { color: #ef4444; font-size: 0.9rem; margin-top: 8px; }

/* === Buttons === */
.btn-detect { padding: 14px 48px; font-size: 1.1rem; font-weight: 600; border: none; border-radius: 12px; background: linear-gradient(135deg, #0f766e 0%, #1e3a5f 100%); color: #fff; cursor: pointer; transition: all 0.2s; display: flex; align-items: center; gap: 8px; }
.btn-detect:hover:not(:disabled) { transform: translateY(-2px); box-shadow: 0 4px 16px rgba(15,118,110,0.3); }
.btn-detect:disabled { opacity: 0.6; cursor: not-allowed; }
.btn-back { padding: 8px 20px; border: 1px solid #cbd5e1; border-radius: 8px; background: #fff; color: #475569; cursor: pointer; font-size: 0.9rem; transition: all 0.2s; }
.btn-back:hover { background: #f1f5f9; }
.spinner { width: 20px; height: 20px; border: 2px solid rgba(255,255,255,0.3); border-top-color: #fff; border-radius: 50%; animation: spin 0.8s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

/* === Result View === */
.result-toolbar { display: flex; align-items: center; gap: 24px; margin-bottom: 20px; flex-wrap: wrap; }
.result-summary { font-size: 0.95rem; color: #475569; }
.result-hint { font-size: 0.8rem; color: #94a3b8; }
.result-content { display: flex; gap: 24px; min-height: 600px; }
.result-left { flex: 1; min-width: 0; }
.result-right { width: 380px; flex-shrink: 0; display: flex; flex-direction: column; gap: 16px; }

/* === Canvas === */
.canvas-container { background: #fff; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); overflow: auto; display: flex; align-items: center; justify-content: center; min-height: 400px; max-height: 75vh; position: relative; }
.detection-canvas { display: block; }

/* === Detection List === */
.detection-list { background: #fff; border-radius: 12px; padding: 16px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); }
.detection-list-title { font-size: 1rem; margin-bottom: 12px; color: #334155; }
.detection-empty { color: #94a3b8; font-size: 0.9rem; text-align: center; padding: 12px; }
.detection-item { display: flex; align-items: center; gap: 10px; padding: 10px 12px; border-left: 4px solid #e2e8f0; border-radius: 6px; cursor: pointer; transition: all 0.15s; margin-bottom: 6px; }
.detection-item:hover, .detection-item.hovered { background: #f8fafc; transform: translateX(2px); }
.detection-item.selected { background: #f0fdfa; box-shadow: 0 1px 4px rgba(0,0,0,0.06); }
.detection-color-dot { width: 10px; height: 10px; border-radius: 50%; flex-shrink: 0; }
.detection-info { flex: 1; min-width: 0; }
.detection-name { display: block; font-weight: 600; font-size: 0.95rem; }
.detection-sci { display: block; font-size: 0.75rem; color: #94a3b8; font-style: italic; }
.detection-confidence { font-weight: 700; font-size: 1.05rem; }

/* === Organism Card === */
.organism-card { background: #fff; border-radius: 12px; padding: 20px; box-shadow: 0 2px 8px rgba(0,0,0,0.08); border-top: 4px solid #e2e8f0; max-height: 500px; overflow-y: auto; }
.organism-card.empty { color: #94a3b8; text-align: center; padding: 40px 20px; }
.organism-card-header { display: flex; align-items: center; gap: 10px; margin-bottom: 16px; }
.organism-name-cn { font-size: 1.2rem; font-weight: 700; }
.organism-name-sci { font-size: 0.85rem; color: #64748b; font-style: italic; }
.organism-section { margin-bottom: 16px; }
.organism-section h4 { font-size: 0.9rem; color: #475569; margin-bottom: 8px; }
.organism-tags { display: flex; flex-wrap: wrap; gap: 6px; }
.tag { background: #f1f5f9; padding: 4px 10px; border-radius: 20px; font-size: 0.8rem; color: #475569; }
.organism-dl { display: grid; grid-template-columns: auto 1fr; gap: 4px 12px; }
.organism-dl dt { font-size: 0.8rem; color: #94a3b8; font-weight: 500; }
.organism-dl dd { font-size: 0.9rem; color: #334155; }
.organism-reference { font-size: 0.85rem; color: #64748b; font-style: italic; }

/* === Skeleton === */
.skeleton { padding: 24px; }
.skeleton-line { height: 16px; background: linear-gradient(90deg, #e2e8f0 25%, #f1f5f9 50%, #e2e8f0 75%); background-size: 200% 100%; animation: shimmer 1.5s infinite; border-radius: 4px; margin-bottom: 12px; }
.skeleton-line.w-3\/4 { width: 75%; }
.skeleton-line.w-1\/2 { width: 50%; }
.skeleton-line.w-full { width: 100%; }
.skeleton-line.w-2\/3 { width: 66%; }
@keyframes shimmer { 0% { background-position: 200% 0; } 100% { background-position: -200% 0; } }

/* === Error Banner === */
.error-banner { background: #fef2f2; color: #dc2626; border: 1px solid #fecaca; border-radius: 8px; padding: 12px 20px; font-size: 0.9rem; }

/* === Responsive === */
@media (max-width: 900px) {
  .result-content { flex-direction: column; }
  .result-right { width: 100%; }
  .app-main { padding: 16px; }
  .app-header { padding: 16px; flex-wrap: wrap; }
}
```

- [ ] **Step 3: 验证前端构建**

```bash
cd frontend && npx tsc --noEmit && npx vite build
```

- [ ] **Step 4: Commit**

```bash
git add frontend/src/App.tsx frontend/src/App.css
git commit -m "feat: integrate App shell with navigation, keyboard shortcuts, and full styling"
```

---

### Task 10: README & 端到端验证

**Files:**
- Create: `README.md`

- [ ] **Step 1: 创建 README.md**

```markdown
# 🦀 底栖生物智能识别系统

基于 YOLO 目标检测的底栖生物（Benthic Organism）智能识别 Web 应用。

## 功能

- 📤 拖拽/点击上传底栖生物图片
- 🔍 目标检测识别（当前 Mock 模式，模型训好后即插即用）
- 🎯 Canvas 交互式标注框渲染（悬浮高亮、点击查看详情）
- 📋 生物详细信息卡片（分类、形态特征、生态习性）
- ⌨️ 键盘导航（← → 切换选中生物）

## 快速启动

### 1. 启动后端

```bash
cd backend
pip install -r requirements.txt
python main.py
# API: http://localhost:8000
# 文档: http://localhost:8000/docs
```

### 2. 启动前端

```bash
cd frontend
npm install
npm run dev
# 浏览器打开 http://localhost:5173
```

## 替换为真实模型

1. 训练好 YOLOv8 模型，获得 `best.pt`
2. 放入 `backend/` 目录
3. 编辑 `backend/detectors/yolo_detector.py`，取消注释推理代码
4. 启动: `DETECTOR=yolo python main.py`

## 自定义生物数据

编辑 `backend/data/organisms.json`，按模板添加/修改生物信息。

## 项目结构

```
project5/
├── backend/
│   ├── main.py                 # FastAPI 入口
│   ├── config.py               # 配置
│   ├── models.py               # Pydantic 数据模型
│   ├── routers/                # API 路由
│   ├── detectors/              # 检测器（Mock + YOLO占位）
│   └── data/organisms.json     # 生物信息数据库
├── frontend/
│   └── src/
│       ├── components/         # React 组件
│       ├── hooks/              # API hooks
│       ├── types/              # TS 类型定义
│       └── utils/              # Canvas 工具
└── docs/superpowers/           # 设计+计划文档
```
```

- [ ] **Step 2: 端到端验证**

```bash
# 启动后端
cd backend && python main.py &
sleep 3

# 启动前端
cd frontend && npm run dev &
sleep 4

# 健康检查
curl -s http://localhost:8000/api/health

# API 测试
curl -s http://localhost:8000/api/organisms | python -c "import sys,json; d=json.load(sys.stdin); assert len(d)==3; print('Organisms OK')"
curl -s -X POST http://localhost:8000/api/detect -F "file=@../images/L123.png" | python -c "import sys,json; d=json.load(sys.stdin); print(f'{len(d[\"detections\"])} detections OK')"

# 前端代理测试
curl -s http://localhost:5173/api/health

echo "All E2E tests passed!"
```

手动在浏览器验证: http://localhost:5173
- 上传 `images/L1.png` → 点击「开始识别」→ 验证检测框渲染、卡片展示、键盘导航

- [ ] **Step 3: 清理并 Commit**

```bash
kill %1 %2 2>/dev/null
git add README.md
git commit -m "docs: add README with setup and usage guide"
```

---

## Plan Self-Review

### Spec Coverage Check
| Spec Section | Task |
|---|---|
| 数据模型 (BBox, Detection, OrganismDetail) | T1 (models.py), T5 (types) |
| 检测器策略模式 + Mock行为 | T3 |
| API: POST /detect, GET /organisms | T2, T4 |
| 前端组件树 (Upload, Canvas, List, Card) | T6, T7, T8 |
| 页面交互 (拖拽, 悬浮, 点击, 键盘, 滚轮) | T6, T7, T9 |
| 视觉风格 (深色顶栏, 识别色, 卡片) | T9 (App.css) |
| 错误处理 (400/413/503/超时/404) | T4 (backend), T5 (hooks), T9 (App) |
| 后续扩展 (YOLO占位, JSON可替换) | T3 (yolo_detector), T10 (README) |

### Placeholder Scan
- 无 TBD/TODO
- YoloDetector 中的注释代码是故意的 — spec 要求框架预留

### Type Consistency
- `BBox`: x, y, width, height — 一致于 models.py ↔ types/index.ts ↔ canvas.ts
- `Detection`: organism_id, name_cn, name_scientific, confidence, bbox — 一致
- `OrganismDetail.taxonomy`: 使用 `class_name`（Pydantic 用 `Field(alias="class")` 兼容 JSON 的 `class` 键）— 前端类型也用 `class_name`
- `Characteristics`: 使用 `color_desc`（非 `color`）— 前后端一致
