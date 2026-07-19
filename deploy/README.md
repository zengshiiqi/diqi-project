# 底栖生物智能识别系统

淡水底栖动物多模态辅助鉴定系统。输入显微镜下的整体图 + 局部特征图，自动识别界门纲目科属种。

## 系统架构

```
整体图 → L1 YOLO 检测 → 界·门·纲·目 (粗分类)
局部图 → L2 FAISS检索 → 科·属·种 (细粒度分类)
                 ├── DINOv2 (通用视觉)
                 └── BioCLIP (生物专用)
```

## 环境要求

- Python 3.10+
- Node.js 18+
- 内存 8GB+

## 快速开始

### 1. 安装后端依赖

```bash
cd app/backend
pip install -r requirements.txt
pip install faiss-cpu open_clip_torch
```

### 2. 启动后端

```bash
cd app/backend
set DETECTOR=yolo
python -c "import uvicorn; uvicorn.run('main:app', host='0.0.0.0', port=8001)"
```

后端运行在 http://localhost:8001

### 3. 安装前端依赖

```bash
cd app/frontend
npm install
```

### 4. 启动前端

```bash
cd app/frontend
npx vite --host 0.0.0.0
```

前端运行在 http://localhost:5173

### 5. 打开浏览器

访问 http://localhost:5173 开始使用。

## 使用流程

1. **上传整体图** — 标本完整照片（必需）
2. **上传局部特征图** — 口器/触角/尾鳃等（可选，1-4张）
3. **点击"开始分析"** — 自动执行 L1 + L2
4. **查看结果** — L1 界门纲目 + L2 双模型科属种对比
5. **点击"查看详情介绍"** — 完整生物信息（分类/分布/习性/形态/危害）

## API 接口

| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/health` | GET | 健康检查 |
| `/api/detect` | POST | 单图检测 (L1 only) |
| `/api/analyze` | POST | 多图分析 (L1 + DINOv2 + BioCLIP) |
| `/api/organisms` | GET | 生物列表 |
| `/api/organisms/{id}` | GET | 生物详情 |

## 模型文件

| 文件 | 说明 | 大小 |
|------|------|------|
| `app/backend/best.pt` | L1 YOLO 模型 (3类) | 5.3MB |
| `l2_species/outputs/l2_diptera/` | DINOv2 FAISS索引 (11类) | 109KB |
| `l2_species/outputs/l2_bioclip/` | BioCLIP FAISS索引 (11类) | 145KB |

## 目录结构

```
deploy/
├── README.md
├── app/
│   ├── frontend/          # React + Vite 前端
│   └── backend/           # FastAPI 后端
│       ├── best.pt        # YOLO 模型
│       ├── data/          # 生物详情数据
│       ├── detectors/     # L1 检测器
│       ├── l2_classifier/ # L2 分类器
│       └── routers/       # API 路由
└── l2_species/
    ├── build_index.py     # FAISS索引构建
    └── outputs/           # L2索引文件
```
