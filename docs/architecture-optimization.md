# 底栖生物智能识别平台架构优化方案

> 面向当前“算法调优期”到后续生产化的渐进式方案。核心原则是：前端只连接业务 API；业务后端管理用户、样本、任务、复审和审计；Python 只负责模型推理与训练。

## 1. 结论先行

当前 React → FastAPI → YOLO/DINO/BioCLIP 的直连结构可以保留为本地算法演示，但不应作为生产架构继续扩展。

推荐采用“模块化业务单体 + 独立 Python 推理 Worker”的两类应用架构：

- React 前端：采样信息录入、图片上传、任务进度、结果展示、人工复审。
- Java Spring Boot 业务后端：统一 API、身份权限、样本与任务状态机、阈值策略、复审、数据入库、审计。
- Python 推理 Worker：加载 YOLO/L2/L3 模型，消费推理任务，输出原始预测；不承担用户接口和业务状态。
- PostgreSQL：业务真相源，保存结构化元数据、预测、复审和模型版本。
- MinIO/S3：保存原图、缩略图、裁剪图、可视化图、模型和数据集快照，不把图片二进制塞进数据库或消息队列。
- RabbitMQ：承接耗时推理任务，实现削峰、确认、重试和死信处理。
- Redis：只在确有需要时用于短期缓存、限流或分布式锁；第一阶段不是必选项。

第一阶段不建议拆成很多微服务，也不建议立即上 Kubernetes。用 Docker Compose 在一台业务服务器和一台 GPU 服务器上部署即可；业务量和团队规模达到阈值后再拆分和容器编排。

如果团队不具备 Java 能力，可继续用 FastAPI 做业务 API，但仍必须把推理从 Web 进程中拆出。语言不是根本问题，Web 请求和 GPU 推理共进程才是当前的主要问题。

## 2. 当前实现与主要风险

当前代码已经具备较好的算法原型基础：

- React 通过 `/api/detect`、`/api/analyze` 上传整体图和局部特征图。
- FastAPI 路由内同步执行 L1 YOLO、L2 DINOv2/BioCLIP 和 L3 验证。
- `PipelineDetector` 已抽象出 L1 → L2 → L3 的模型流水线。
- 检测框使用归一化坐标，前端能够展示多级识别结果。

但生产化存在以下问题：

| 问题 | 当前表现 | 影响 |
|---|---|---|
| 前端与算法强耦合 | 前端直接依赖 `/api/analyze` 的 L1/L2 返回结构 | 模型字段变化会直接破坏页面，无法独立演进 |
| Web 与 GPU 推理共进程 | `async` 路由中直接调用同步 `detector.detect()` | 推理阻塞请求；并发、超时、重试和扩缩容困难 |
| 模型在 Web 进程加载 | 模块导入时创建全局 `detector` | 多 Web Worker 会重复占用内存/GPU 显存 |
| 请求即任务 | 30/60 秒 HTTP 请求等待最终结果 | 断网、刷新或代理超时后无法可靠恢复 |
| 本地磁盘存图 | 图片写入 `app/backend/uploads` | 多实例文件不共享，无生命周期、备份和权限控制 |
| Base64 返回标注图 | API 返回 `l1_image_with_boxes` | 响应体膨胀约三分之一，且重复保存原图信息 |
| 无持久化业务模型 | 生物信息来自 JSON，无任务/复审/审计表 | 无法实现多人复审、历史追踪和训练闭环 |
| 无身份与权限 | CORS 全开放，未见认证授权 | 无法区分采样员、复审专家和管理员 |
| 阈值散落 | YOLO、DINO/BioCLIP 阈值由代码/环境变量决定 | 无法按模型版本、类别进行校准和追溯 |
| 坐标语义有偏差 | YOLO `xywhn` 的 x/y 是中心点，现有绘图按左上角使用 | 检测框位置会系统性偏移，复审坐标也会被污染 |
| 大文件处理不一致 | 整体图报错，部分局部图超限时静默跳过 | 用户看到的任务结果不完整且难以发现原因 |
| 模型结果不可追溯 | 结果没有完整记录模型、数据、配置和代码版本 | 无法解释“同一图片为何前后结果不同” |

## 3. 目标架构

```mermaid
flowchart LR
    U["采样员 / 复审专家"] --> FE["React Web"]
    FE --> GW["Nginx / API Gateway"]
    GW --> API["业务 API<br/>Spring Boot 模块化单体"]

    FE -. "短时预签名上传" .-> OBJ["MinIO / S3 对象存储"]
    API --> PG["PostgreSQL"]
    API --> OBJ
    API --> MQ["RabbitMQ<br/>inference.jobs"]
    API -. "SSE / 轮询" .-> FE

    MQ --> PY["Python 推理 Worker<br/>YOLO + L2 + L3"]
    PY --> OBJ
    PY --> MR["模型注册表 / 模型对象"]
    PY --> RMQ["RabbitMQ<br/>inference.results"]
    RMQ --> API

    API --> REVIEW["复审与标注模块"]
    REVIEW --> PG
    REVIEW --> DS["已审核样本 / 数据集版本"]
    DS --> TRAIN["离线训练与评估"]
    TRAIN --> MR
    MR --> PY
```

### 3.1 只保留两个核心应用边界

#### 业务 API

负责：

- 用户、角色、河段、采样批次、样本和图片元数据。
- 生成短时上传凭证，并在上传后校验对象。
- 创建推理任务，维护状态机，保证幂等。
- 置信度决策、自动通过、人工复审派单。
- 对外返回稳定的业务 DTO，不暴露模型内部对象。
- 记录审计、复审版本、最终结果和模型版本。
- 通过 SSE 推送状态；不要求前端一直保持长请求。

不负责：

- 导入 PyTorch、Ultralytics、FAISS 或加载权重。
- 在 HTTP 请求线程里执行推理。
- 直接修改模型输出或训练数据文件。

#### Python 推理 Worker

负责：

- 启动时预加载指定模型版本并通过 readiness 检查。
- 从消息队列获取任务，从对象存储读取图片。
- 执行解码、预处理、YOLO、裁剪、L2/L3 推理和后处理。
- 将大结果或派生图片写入对象存储，消息中只放 ID、对象键和小型 JSON。
- 输出原始分数、候选项、耗时、模型版本和配置哈希。

不负责：

- 用户登录、业务权限、最终结果审批和复审任务分配。
- 直接把预测当成最终真值。
- 接收浏览器公开请求。

## 4. 完整业务流程

### 4.1 采样与上传

1. 采样员创建采样批次，填写闽江河段、采样点、经纬度、时间、方法、设备和备注。
2. 每个实体标本建立 `specimen`；同一标本可关联整体图和多张局部特征图。
3. 前端向业务 API 申请短时预签名上传信息。
4. 前端把原图直接上传 MinIO，完成后通知业务 API。
5. 业务 API 校验对象大小、内容类型、图片魔数、像素尺寸和 SHA-256，创建图片资产记录。
6. 原图设置为只读；旋转、压缩、缩略图等都生成派生对象，不能覆盖原图。

小规模 MVP 也可先由业务 API 代理上传，但对象最终仍应进入 MinIO，避免本地目录成为事实存储。

### 4.2 异步识别

1. 业务 API 在同一数据库事务中创建 `inference_job` 和 `outbox_event`。
2. Outbox 发布器向 `inference.jobs` 发送消息，API 立即返回 `202 Accepted + task_id`。
3. Python Worker 获取任务，通过 `task_id + model_version` 幂等锁避免重复推理。
4. Worker 执行 L1 → L2 → L3，保存原始结果和派生图，发布 `inference.completed` 或 `inference.failed`。
5. 业务 API 消费结果事件，持久化预测，并运行置信度策略。
6. 前端通过 SSE 接收状态；SSE 不可用时退化为指数退避轮询。

### 4.3 置信度决策

按当前业务规则，85% 是自动通过线，但必须作为可配置策略保存，不能写死在前端或算法代码中。

建议决策逻辑：

```text
若图片质量不合格、没有检出目标、模型异常或发现未知类：转人工复审
否则对每个 detection：
  若 YOLO 定位/分类分数满足当前模型与类别阈值
     且 L2/L3 的一致性规则满足
     且 top-1 与 top-2 差值满足最小 margin
     且未命中分布外/OOD 规则：自动通过
  否则：转人工复审
只要同一标本存在待复审 detection，标本结果整体为 WAITING_REVIEW
全部 detection 完成决策后，才生成最终报告
```

注意：YOLO confidence、FAISS cosine similarity 和 L3 confidence 含义不同，不能直接求平均。85% 应先作用于明确的分数，再用门控规则组合。上线前要在独立验证集上做分数校准，并至少按模型版本和类别记录：

- 自动通过阈值 `accept_threshold`，初始可设 0.85。
- 低分复审阈值和未知类策略。
- top-1/top-2 最小差值。
- 图片质量阈值。
- 策略版本和生效时间。

### 4.4 人工复审

1. 低置信度结果自动创建 `review_task`，记录优先级和原因。
2. 专家领取任务；领取使用租约或乐观锁，避免两人同时覆盖。
3. 复审页面同时展示原图、模型框、候选类别、模型版本、置信度和相似历史样本。
4. 专家可执行：确认、改类别、移动/缩放框、新增框、删除误检框、标记图片不可用、标记未知种。
5. 每次提交都新增不可变的 `annotation_revision`，保留修改前后内容、人员、时间和原因。
6. 对新增类别、高风险类别或争议结果，可配置二次复核；普通纠错可一次复核完成。
7. 业务 API 根据已批准复审生成最终结果，记录 `source=HUMAN_REVIEW`。

### 4.5 复审数据如何用于“下次识别”

需要区分三种能力：

| 场景 | 使用方式 | 是否可直接输出 |
|---|---|---|
| 完全相同的图片再次上传 | 用 SHA-256 + 模型/策略版本查询已批准结果 | 可以，命中后仍记录一次新的业务引用 |
| 内容近似或重新压缩的图片 | 感知哈希/向量相似检索，展示历史标注作为候选证据 | 不应单独自动确认为真值 |
| 新拍摄的同类生物图片 | 已审核标注进入数据集快照，经训练、评估、审批和发布后改善模型 | 由新模型按置信度策略判断 |

单纯把 bbox 坐标写入数据库，无法让一张新图直接识别，因为新图中的位置、比例、角度和数量都会变化。

已审核标注进入训练闭环时必须：

- 同时保存原始像素坐标、归一化坐标、原图宽高和坐标格式。
- 明确 bbox 语义，例如统一使用 `x_min/y_min/x_max/y_max`，对外展示层再转换。
- 记录 `taxonomy_version`、审核状态和标注版本。
- 只有 `APPROVED` 数据能进入数据集；删除、争议、未审核数据不能自动训练。
- 按采样批次、河段和时间划分 train/validation/test，避免同一标本近似图泄漏到不同集合。
- 数据集快照不可变，模型必须关联数据集版本、代码提交、超参数和指标。
- 新模型通过离线指标、重点类别回归集和小流量验证后才能替换生产模型。

## 5. 状态机设计

### 5.1 推理任务状态

```mermaid
stateDiagram-v2
    [*] --> CREATED
    CREATED --> UPLOAD_VERIFIED
    UPLOAD_VERIFIED --> QUEUED
    QUEUED --> RUNNING
    RUNNING --> DECIDING
    RUNNING --> RETRY_WAIT: 可重试失败
    RETRY_WAIT --> QUEUED
    RUNNING --> FAILED: 超过重试次数
    DECIDING --> AUTO_ACCEPTED: 全部满足策略
    DECIDING --> WAITING_REVIEW: 任一项不确定
    WAITING_REVIEW --> REVIEWING
    REVIEWING --> WAITING_REVIEW: 退回/争议
    REVIEWING --> HUMAN_ACCEPTED
    AUTO_ACCEPTED --> COMPLETED
    HUMAN_ACCEPTED --> COMPLETED
    FAILED --> [*]
    COMPLETED --> [*]
```

状态必须由后端校验合法迁移，前端不能直接传任意状态。每次迁移写入 `job_status_history`。

### 5.2 结果层次

- `model_prediction`：模型原始输出，不可覆盖。
- `review_decision`：人工复审意见，可有多个版本。
- `final_identification`：业务最终结果，明确引用哪次预测或哪次复审。

这样可以同时回答：模型当时说了什么、专家改了什么、最终系统输出了什么。

## 6. 核心数据模型

建议 PostgreSQL 首期至少包含以下表：

| 表 | 关键字段 | 说明 |
|---|---|---|
| `sampling_batch` | river_section, site, latitude, longitude, sampled_at, collector_id | 线下采样批次 |
| `specimen` | batch_id, specimen_code, collection_method, status | 单个标本业务实体 |
| `image_asset` | specimen_id, role, object_key, sha256, phash, width, height, mime, captured_at | 原图和局部图元数据 |
| `inference_job` | specimen_id, status, requested_pipeline, model_set_id, idempotency_key, attempts | 异步任务 |
| `model_run` | job_id, model_version, config_hash, started_at, latency_ms, device | 一次可追溯推理 |
| `detection_prediction` | run_id, image_id, class_id, bbox, raw_confidence, top_k, raw_payload | 原始检测结果 |
| `decision_policy` | version, model_version, class_id, thresholds, effective_at | 阈值与门控策略 |
| `review_task` | job_id, reason, priority, assignee, lease_until, status, version | 复审工作项 |
| `annotation_revision` | review_task_id, revision, boxes, taxonomy_id, action, reviewer_id, approved | 不可变标注版本 |
| `final_identification` | specimen_id, detection_id, taxonomy_id, confidence, source, finalized_at | 最终业务结果 |
| `taxonomy` | stable_id, parent_id, rank, cn_name, scientific_name, version | 分类学主数据 |
| `dataset_version` | version, query_snapshot, manifest_key, approved_by | 不可变数据集快照 |
| `model_version` | name, artifact_key, sha256, dataset_version, metrics, stage | 模型注册信息 |
| `outbox_event` | aggregate_id, event_type, payload, published_at | 保证 DB 与消息最终一致 |
| `audit_log` | actor, action, resource, before, after, trace_id, created_at | 安全与业务审计 |

设计约束：

- 主键使用 UUID/ULID；面向用户另设可读业务编号。
- bbox 建议存 PostgreSQL `jsonb`，但用 JSON Schema/应用校验固定格式；查询频繁的类别、置信度单独列出。
- `image_asset.sha256 + model_set_id + pipeline_config_hash` 建唯一索引，作为精确结果缓存键。
- 推理消息和结果消息都有 `event_id` 唯一约束，支持“至少一次投递”下的重复消费。
- 所有业务表包含 `created_at/created_by/updated_at/version`，复审表使用乐观锁。
- 分类学 ID 使用稳定内部 ID，不把 YOLO 类别序号当业务 ID。

## 7. API 边界

对前端只暴露业务语义，不暴露 Python 模块名或 FAISS 索引号。

```text
POST /api/v1/sampling-batches
POST /api/v1/specimens
POST /api/v1/assets/upload-intents
POST /api/v1/assets/{assetId}/complete

POST /api/v1/inference-jobs
  Header: Idempotency-Key
  Response: 202 { jobId, status, statusUrl, eventUrl }

GET  /api/v1/inference-jobs/{jobId}
GET  /api/v1/inference-jobs/{jobId}/events       # SSE
GET  /api/v1/specimens/{specimenId}/result

GET  /api/v1/review-tasks?status=PENDING
POST /api/v1/review-tasks/{taskId}/claim
POST /api/v1/review-tasks/{taskId}/decisions
POST /api/v1/review-tasks/{taskId}/release

GET  /api/v1/taxonomy/search?q=...
GET  /api/v1/model-versions
GET  /api/v1/decision-policies/active
```

推理任务消息建议只携带：

```json
{
  "eventId": "01...",
  "taskId": "01...",
  "specimenId": "01...",
  "assets": [
    {"assetId": "01...", "role": "FULL_BODY", "objectKey": "raw/...jpg", "sha256": "..."}
  ],
  "modelSetVersion": "benthic-pipeline-2026.07.1",
  "pipelineConfigHash": "sha256:...",
  "traceId": "..."
}
```

不要在消息中放图片 Base64，也不要让 Python Worker持有业务数据库账号。Worker 输出结果事件，业务 API 是写入业务数据库的唯一入口。

## 8. 可靠性与并发

- RabbitMQ 使用持久化队列和 publisher confirm。
- Worker 在结果对象和结果事件准备完成后再 ACK；进程崩溃时消息可重新投递。
- 消费端必须幂等，不能假设消息只来一次。
- 重试采用指数退避并限制次数；图片损坏、模型版本不存在等不可重试错误直接进入死信队列。
- 使用 Transactional Outbox，避免“数据库已建任务但消息未发出”或相反。
- 同一个 `taskId + modelVersion` 只允许一个有效运行实例。
- GPU Worker 并发数按显存实测配置，通常一个 GPU 先从单进程/有限批处理开始，不跟随 Web 并发盲目增加。
- Worker 支持优雅停机：停止拉新任务，完成或释放当前任务后退出。
- 超时分为上传超时、排队超时、单阶段推理超时和总任务超时，不能只靠浏览器 60 秒超时。

## 9. 安全与数据治理

### 9.1 身份权限

首期角色：

- `SAMPLER`：创建本人采样批次、上传和查看结果。
- `REVIEWER`：领取和提交复审任务。
- `REVIEW_ADMIN`：处理争议、二次审批和复审规则。
- `MODEL_OPERATOR`：登记、评估、灰度和回滚模型。
- `SYSTEM_ADMIN`：用户、字典和系统配置。

采用 OIDC/OAuth2；所有写操作记录操作者和 trace ID。短时对象 URL 设置最小权限、固定对象键、内容类型、大小限制和较短有效期。

### 9.2 图片安全

- 不信任浏览器 MIME，服务端检查文件签名并用安全图像解码器验证。
- 限制压缩后大小、解码后像素数、宽高和帧数，防止解压炸弹。
- 原始 EXIF 是否保留由数据政策决定；对外展示使用去 EXIF 的派生图。
- 原图、模型、数据集分别使用不同 bucket 和访问策略。
- 全链路 TLS；数据库和对象存储按组织要求加密、备份和恢复演练。
- 明确原图、失败任务、审计日志和训练数据的保留周期。

## 10. 可观测性与质量指标

所有组件贯穿 `trace_id、task_id、specimen_id、model_version`，接入 OpenTelemetry 的 traces、metrics、logs。

### 系统指标

- API p50/p95/p99 延迟和错误率。
- RabbitMQ ready/unacked 数量、最老任务等待时间、重试和死信数量。
- 每模型推理时延、图片解码时延、GPU 利用率/显存、OOM 次数。
- MinIO 和 PostgreSQL 容量、连接池、慢查询、备份状态。

### 算法与业务指标

- 每模型/类别的 precision、recall、mAP、校准误差。
- 自动通过率、人工复审率、专家改判率、误自动通过率。
- 未知类比例、无目标比例、图片质量不合格率。
- 复审积压、平均领取时间、平均完成时间、专家一致率。
- 按河段、设备、时间和采样人员切片的数据漂移。

阈值优化的目标不应只是提高“自动通过率”，而应在可接受的误自动通过上限下尽量减少复审量。

## 11. 部署拓扑

### 11.1 算法调优期 / MVP

```text
业务服务器（Docker Compose）
  - Nginx + React 静态文件
  - Spring Boot 业务 API（1~2 实例）
  - PostgreSQL
  - RabbitMQ
  - MinIO
  - OpenTelemetry Collector（可第二阶段加入）

GPU 工作站
  - Python inference-worker
  - NVIDIA runtime
  - 只访问 RabbitMQ、MinIO 和模型对象存储
```

若目前只有一台机器，以上容器也可先同机运行，但仍保持进程和数据边界，方便之后移动 GPU Worker。

### 11.2 生产扩展条件

只有出现以下情况再考虑 Kubernetes 或进一步拆服务：

- 需要多台 GPU 动态调度或多模型独立扩缩容。
- 单业务应用团队冲突严重、发布频率不同。
- 单机恢复时间和可用性已不能满足 SLA。
- RabbitMQ、PostgreSQL、MinIO 需要高可用集群。

业务 API 按无状态实例扩容；Python Worker 按 GPU 和模型版本独立扩容。二者绝不能使用同一扩容策略。

## 12. 推荐技术选型及取舍

| 能力 | 首选 | 暂不建议 | 理由 |
|---|---|---|---|
| 业务后端 | Spring Boot 模块化单体 | 一开始拆十几个微服务 | 事务、权限、审计和团队维护边界更清楚 |
| 推理执行 | Python Worker | 浏览器直连 Python | 保留算法生态，隔离公开接口和 GPU 生命周期 |
| 任务队列 | RabbitMQ | 一开始上 Kafka | 当前是任务分发和重试场景，不是超大规模事件流 |
| 业务数据 | PostgreSQL | JSON 文件 / SQLite 生产化 | 支持事务、约束、索引和审计查询 |
| 图片/模型 | MinIO/S3 | 本地 uploads、数据库 BLOB | 多实例共享、生命周期和大对象能力更合适 |
| 在线向量检索 | 先保留版本化 FAISS；共享检索可用 pgvector | 立刻引入大型向量数据库 | 当前数据规模下运维成本更低 |
| 状态通知 | SSE + 轮询兜底 | 长 HTTP 等待推理完成 | 单向任务进度场景简单可靠 |
| 部署 | Docker Compose 起步 | 立即上 Kubernetes | 与当前阶段和团队认知匹配 |

## 13. 对当前仓库的落地映射

### 保留并重构

- `app/frontend`：保留 React UI，增加 API client、任务状态和复审页面；不再理解 DINO/BioCLIP 内部字段。
- `app/backend/detectors`：迁入 `services/inference-worker`，保持 `BaseDetector` 和流水线抽象。
- `app/backend/l2_classifier`、`l3_verifier`：迁入 Worker，并统一为版本化 pipeline stage。
- `app/backend/data/organisms.json`：作为 taxonomy 初始导入数据，不再作为线上数据库。

### 新增

```text
services/
  business-api/                 # Spring Boot
    modules/
      sampling/
      asset/
      inference/
      review/
      taxonomy/
      modelregistry/
      audit/
  inference-worker/             # Python，来自现有 backend 算法代码
    pipeline/
    consumers/
    storage/
    contracts/
  frontend/                     # 可在迁移后移动现有 app/frontend
contracts/
  inference-job.schema.json
  inference-result.schema.json
deploy/
  compose.yaml
  env.example
```

### 立即修复但不改变架构的事项

1. 将 YOLO `xywhn` 中心坐标转换为统一的 `x_min/y_min/x_max/y_max`，补边界和单元测试。
2. 不在 `async` 路由中直接运行同步推理；迁移完成前至少放到受控线程池并限制并发。
3. 前端取消 60 秒“等待最终结果”，先返回任务 ID。
4. 停止返回 Base64 标注图，前端基于原图 URL 和 bbox 绘制；需要导出时生成对象存储文件。
5. CORS 改为明确域名；上线前加入认证、限流、文件魔数/像素限制。
6. 所有推理结果增加 `model_version、pipeline_config_hash、taxonomy_version、latency_ms`。
7. 局部图片超限或解析失败必须明确返回逐文件错误，不能静默跳过。

## 14. 分阶段迁移路线

### P0：1 周，先把结果做对

- 修复 bbox 坐标语义并为坐标转换增加测试。
- 定义稳定的推理任务/结果 JSON Schema。
- 每次结果记录模型版本、配置哈希、图片 SHA-256。
- 明确 85% 的字段定义和当前决策规则。
- 停止新增 FastAPI 业务功能，避免迁移面继续扩大。

验收：同一张图的框在后端、前端和导出标注中一致；任意结果能定位到图片与模型版本。

### P1：2~3 周，拆开 Web 与推理

- 引入 PostgreSQL、MinIO、RabbitMQ。
- 新建 Spring Boot 业务 API 的样本、图片、任务三个模块。
- Python 改造成队列 Worker；保留现有检测流水线。
- 前端改为创建任务 + SSE/轮询查看状态。
- 使用幂等键、Outbox、ACK/重试/死信。

验收：刷新页面、业务 API 重启或 Worker 重启后，任务不会丢失、不会重复生成最终结果。

### P2：2~4 周，完成人工复审闭环

- 增加复审队列、领取、框编辑、类别纠正、审计和最终结果。
- 复审数据保存为不可变 revision。
- 精确图片哈希复用已批准结果。
- 增加角色权限和操作审计。

验收：低于策略阈值的结果全部进入复审；两位专家不会相互覆盖；最终报告能追踪到审批证据。

### P3：持续，建立 MLOps 闭环

- 数据集版本化、质量门禁、训练/验证/测试隔离。
- 模型注册、离线评估、灰度、回滚。
- 阈值按类别校准，监控漂移和人工改判率。
- 有足够数据后再引入相似样本检索和主动学习。

验收：任一生产模型都能复现其数据集、代码、配置和指标；回滚不影响历史结果。

## 15. 架构验收清单

- [ ] 浏览器只访问业务 API 和短时对象上传地址，不能公开访问 Python Worker。
- [ ] Web 服务不加载模型、不占 GPU、不因推理阻塞请求线程。
- [ ] 上传、任务、预测、复审、最终结果均有稳定 ID 和状态历史。
- [ ] 85% 阈值由版本化策略管理，并明确对应哪一种分数。
- [ ] 原始预测、人工意见和最终结果三者分离且不可篡改历史。
- [ ] 同图复用使用内容哈希；相似图不会被误当成完全相同图片直接输出。
- [ ] 只有批准标注能进入不可变数据集版本。
- [ ] 每个结果包含模型、数据/分类学、配置和代码版本。
- [ ] 队列重复投递不会产生重复最终结果，失败任务可重试和追踪。
- [ ] 图片不经 Base64 塞入 JSON/消息；原图不被派生处理覆盖。
- [ ] 坐标格式统一并经过前后端、训练导出和可视化的一致性测试。
- [ ] 权限、审计、备份、恢复和观测指标在上线前完成演练。

## 16. 技术依据

- FastAPI 官方部署文档说明，多进程通常不共享内存；每个 Web Worker 都会各自加载内存中的机器学习模型。因此模型与 Web 进程共存时，简单增加 Web Worker 可能成倍占用内存或显存：<https://fastapi.tiangolo.com/deployment/concepts/>。
- RabbitMQ Work Queues 文档说明，消费者在任务完成后确认消息，进程异常时未确认任务可以重新投递；本方案在此基础上增加业务幂等和死信处理：<https://www.rabbitmq.com/tutorials/tutorial-two-java>。
- MinIO 支持 S3 SDK 上传、分片上传和预签名表单，可让浏览器在受限条件下直传对象存储：<https://min.io/docs/minio/windows/operations/concepts.html>、<https://docs.min.io/aistor/developers/sdk/java/api/>。
- OpenTelemetry 提供跨语言的 traces、metrics、logs 统一采集能力，适合串联 Java 业务 API、RabbitMQ 和 Python Worker：<https://opentelemetry.io/docs/>。
