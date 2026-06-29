# 底栖生物智能识别系统 — 设计规格

**日期**: 2026-06-29  
**状态**: 已确认  
**版本**: 1.0

---

## 1. 项目概述

构建一个底栖生物（Benthic Organism）智能识别 Web 应用。用户上传水体中采集的底栖生物图片，系统调用 YOLO 目标检测模型识别图片中的生物，并在图片上标注检测框，同时展示每种生物的详细信息（分类、特征、生态习性等）。

**核心目标**：
- 图片上传 → 目标检测 → 标注框渲染 → 详情卡片展示
- 模型暂未训练，当前用 Mock 检测器搭建完整前后端架子，模型训好后即插即用
- Web 优先，架构预留后续桌面端扩展空间

---

## 2. 技术栈

| 层 | 技术 | 说明 |
|---|------|------|
| 前端 | React 18 + TypeScript + Vite | SPA，Canvas 渲染标注框 |
| 后端 | Python FastAPI | REST API，加载检测模型 |
| 检测模型 | Ultralytics YOLOv8 | 目标检测，当前 Mock 占位 |
| 数据存储 | JSON 文件 | 生物信息数据库，后续可迁移到 DB |
| 前后端通信 | Axios + REST JSON | POST 上传图片，GET 获取详情 |

---

## 3. 架构总览

```
┌─────────────────────────────────────────────────┐
│                    Frontend (React + Vite)        │
│  ┌──────────┐ ┌──────────┐ ┌──────────────────┐  │
│  │ 上传组件  │ │ 结果展示  │ │  生物详情卡片     │  │
│  │ (拖拽/选) │ │ (框+画廊) │ │  (分类/习性等)   │  │
│  └──────────┘ └──────────┘ └──────────────────┘  │
│         │            │              │             │
│         └────────────┴──────────────┘             │
│                      │                            │
│              Axios HTTP Client                    │
└──────────────────────┼───────────────────────────┘
                       │  REST API (JSON)
┌──────────────────────┼───────────────────────────┐
│                  FastAPI Backend                   │
│  POST /api/detect     ← 上传图片，返回检测结果      │
│  GET  /api/organism/{id} ← 获取生物详细信息        │
│  GET  /api/organisms  ← 列出所有已知生物            │
│  ┌──────────────┐   ┌────────────────────┐        │
│  │  Mock Detector│   │  Organism Data Store│       │
│  │ (→ YOLO 替换)│   │     (JSON 文件)     │        │
│  └──────────────┘   └────────────────────┘        │
└───────────────────────────────────────────────────┘
```

**数据流**：上传图片 → API 接收 → 检测器推理（Mock）→ 返回检测框+生物 ID → 前端 Canvas 渲染标注框 → 用户点击 → 请求详情 → 展示信息卡片

---

## 4. 数据模型

### 4.1 检测结果（API 响应）

```typescript
{
  "image_id": "uuid",
  "filename": "L123.png",
  "detections": [
    {
      "organism_id": "l1",           // 生物唯一标识
      "name_cn": "扁形动物涡虫",       // 中文名
      "name_scientific": "Planaria gonocephala",
      "confidence": 0.95,             // 置信度
      "bbox": {                       // 归一化坐标 [0,1]
        "x": 0.12, "y": 0.23,
        "width": 0.35, "height": 0.42
      }
    }
  ],
  "image_with_boxes": "base64..."    // 后端渲染的标注图（兜底）
}
```

### 4.2 生物详细信息

```json
{
  "organism_id": "l1",
  "name_cn": "扁形动物涡虫",
  "name_scientific": "Planaria gonocephala",
  "taxonomy": {
    "phylum": "扁形动物门",
    "class": "涡虫纲",
    "order": "三肠目",
    "family": "涡虫科"
  },
  "characteristics": {
    "body_size": "约10-20mm",
    "color": "棕褐色",
    "habitat": "清洁淡水溪流石块下",
    "sensitivity": "耐污值低，清洁水体指示物种"
  },
  "ecology": {
    "feeding": "肉食性，捕食小型水生动物",
    "reproduction": "有性生殖+无性分裂",
    "distribution": "广泛分布于温带淡水水域"
  },
  "image_url": "/static/organisms/l1_detail.jpg",
  "reference": "《淡水底栖动物图谱》P42-45"
}
```

**设计考量**：
- `bbox` 使用归一化坐标（0~1），前端可适配任意显示尺寸
- 检测结果与详情数据松耦合（通过 `organism_id` 关联）
- 详细信息字段固定但均可空，方便按需填充

---

## 5. 前端设计

### 5.1 组件树

```
App
├── UploadZone          # 拖拽/选择上传区，预览缩略图
├── ResultView           # 结果页（双栏布局）
│   ├── ImageCanvas      # 图片 + 标注框 Canvas 绘制
│   │                    # 交互：悬浮高亮、点击选中、滚轮缩放
│   └── SidePanel        # 右侧面板
│       ├── DetectionList # 检测结果列表（每项含颜色标签+名称+置信度）
│       └── OrganismCard  # 选中生物的详细信息卡片
```

### 5.2 页面交互

| 操作 | 反馈 |
|------|------|
| 拖拽/选择图片 | 预览缩略图，显示文件名和大小 |
| 点击「开始识别」 | 加载骨架屏动画，显示推理进度 |
| 鼠标悬浮检测框 | 框高亮，对应列表项高亮 |
| 点击检测框/列表项 | 展开该生物的详细信息卡片 |
| 键盘 ← → | 切换选中的生物 |
| 滚轮 | 图片缩放，标注框同步变换 |

### 5.3 视觉风格

- 深色顶栏 + 浅色内容区，科学/专业感
- 每种生物类分配一种识别色（L1 绿、L2 蓝、L3 橙），用于检测框和列表标签
- 信息卡片使用分区布局（分类、特征、生态），图标辅助

---

## 6. 后端设计

### 6.1 API 端点

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/detect` | 上传图片（multipart/form-data），返回检测结果 JSON |
| GET | `/api/organisms` | 列出所有已知生物（ID+名称） |
| GET | `/api/organisms/{id}` | 获取指定生物的详细信息 |

### 6.2 检测器策略模式

```python
class BaseDetector(ABC):
    @abstractmethod
    def detect(self, image_path: str) -> list[Detection]:
        """输入图片路径，返回检测结果列表"""
        ...

class MockDetector(BaseDetector):
    """Mock 实现：返回预设生物 + 随机位置，置信度 0.85~0.98"""
    ...

class YoloDetector(BaseDetector):
    """YOLOv8 实现：加载 .pt 模型推理（训练好后实现）"""
    ...
```

通过配置文件或环境变量切换 `DETECTOR=mock` / `DETECTOR=yolo`。

### 6.3 Mock 检测器行为

- 从 `organisms.json` 中随机选取 1~3 种生物
- 为每种生物生成合理但不重叠的 bbox
- 置信度随机范围 0.85~0.98
- 确保所有已知生物类型都有机会被测试到

---

## 7. 项目文件结构

```
project5/
├── backend/
│   ├── main.py
│   ├── config.py                  # 配置（检测器类型、CORS等）
│   ├── routers/
│   │   ├── detection.py
│   │   └── organisms.py
│   ├── detectors/
│   │   ├── base.py
│   │   ├── mock_detector.py
│   │   └── yolo_detector.py
│   ├── data/
│   │   └── organisms.json
│   ├── static/
│   │   └── organisms/
│   ├── uploads/                   # 上传暂存，定期清理
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── main.tsx
│   │   ├── components/
│   │   │   ├── UploadZone.tsx
│   │   │   ├── ImageCanvas.tsx
│   │   │   ├── DetectionList.tsx
│   │   │   └── OrganismCard.tsx
│   │   ├── hooks/
│   │   │   ├── useDetection.ts
│   │   │   └── useOrganism.ts
│   │   ├── types/
│   │   │   └── index.ts
│   │   └── utils/
│   │       └── canvas.ts
│   ├── package.json
│   ├── vite.config.ts
│   ├── tsconfig.json
│   └── index.html
└── README.md
```

---

## 8. 错误处理

| 场景 | 处理 |
|------|------|
| 文件非图片 | 前端校验 MIME，后端校验格式，返回 400 |
| 文件过大（>10MB） | 前端+后端双重限制，返回 413 |
| 图片中未检测到生物 | 返回空 detection 列表 + 提示"未识别到底栖生物" |
| 模型加载失败 | 后端返回 503，前端显示服务不可用 |
| 网络超时（30s） | 前端显示超时提示，可重试 |
| organism_id 不存在 | 返回 404 |

---

## 9. 后续扩展预留

- **检测器替换**：实现 `YoloDetector` 类，修改配置一行切换
- **桌面端**：FastAPI API 可直接被 Electron/PyQt 调用
- **数据迁移**：`organisms.json` → SQLite/PostgreSQL，修改 data store 层即可
- **批量上传**：API 改为接受多文件，前端增加批量模式
- **历史记录**：增加检测记录表，用户可回溯
- **模型热更新**：增加模型版本管理，支持在线切换
