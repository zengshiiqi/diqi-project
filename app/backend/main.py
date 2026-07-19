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
