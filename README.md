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
cd app/backend
pip install -r requirements.txt
python main.py
# API: http://localhost:8000
# 文档: http://localhost:8000/docs
```

### 2. 启动前端

```bash
cd app/frontend
npm install
npm run dev
# 浏览器打开 http://localhost:5173
```

## 替换为真实模型

1. 训练好 YOLOv8 模型，获得 `best.pt`
2. 放入 `app/backend/` 目录
3. 编辑 `app/backend/detectors/yolo_detector.py`，取消注释推理代码
4. 启动: `DETECTOR=yolo python main.py`

## 自定义生物数据

编辑 `app/backend/data/organisms.json`，按模板添加/修改生物信息。

## 项目结构

```
project5/
├── L1_yolo/                    # L1: YOLO 目标检测训练
│   └── ultralytics/            # YOLO 核心框架
├── l2_species/                 # L2: DINOv2+ArcFace 细粒度识别训练
├── app/                        # Web 应用
│   ├── backend/
│   │   ├── main.py             # FastAPI 入口
│   │   ├── config.py           # 配置
│   │   ├── models.py           # Pydantic 数据模型
│   │   ├── routers/            # API 路由
│   │   ├── detectors/          # 检测器（Mock + YOLO + Pipeline）
│   │   ├── l2_classifier/      # L2 推理服务
│   │   └── data/organisms.json # 生物信息数据库
│   └── frontend/
│       └── src/
│           ├── components/     # React 组件
│           ├── hooks/          # API hooks
│           ├── types/          # TS 类型定义
│           └── utils/          # Canvas 工具
├── datasets/                   # 数据集存放
└── docs/                       # 设计+计划文档
```
