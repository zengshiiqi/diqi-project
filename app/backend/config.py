import os

DETECTOR_TYPE = os.getenv("DETECTOR", "mock")
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
MAX_UPLOAD_SIZE = 10 * 1024 * 1024  # 10MB
ALLOWED_MIME = {"image/jpeg", "image/png"}

# --- L2 细粒度分类配置 ---
L2_MODEL_DIR = os.getenv(
    "L2_MODEL_DIR",
    os.path.join(os.path.dirname(__file__), "..", "..", "l2_species", "outputs"),
)
L2_VARIANT = os.getenv("L2_VARIANT", "dinov2_vits14")
L2_SIMILARITY_THRESHOLD = float(os.getenv("L2_THRESHOLD", "0.72"))
L2_DEVICE = os.getenv("L2_DEVICE", "cpu")
L2_TOP_K = int(os.getenv("L2_TOP_K", "5"))

# --- L3 多模态验证配置 ---
L3_ENABLED = os.getenv("L3_ENABLED", "true").lower() in ("1", "true", "yes")
L3_MODEL_DIR = os.getenv(
    "L3_MODEL_DIR",
    os.path.join(os.path.dirname(__file__), "..", "..", "l3_species", "outputs"),
)
