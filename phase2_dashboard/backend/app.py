"""
QNN Traffic Anomaly Dashboard — FastAPI Application

Run:
    uvicorn app:app --reload --host 0.0.0.0 --port 8000
"""

import sys
import time
from pathlib import Path
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

# Ensure backend package is importable
sys.path.insert(0, str(Path(__file__).resolve().parent))

from config import settings

# ── Global state ──
pipeline = None          # InferencePipeline instance
_start_time = time.time()

# ── Database helpers (abstraction over Mongo / Dynamo) ──

async def db_insert(log: dict) -> str:
    if settings.USE_DYNAMO:
        from database.dynamo import insert_log
        return insert_log(log)
    else:
        from database.mongodb import insert_log
        return await insert_log(log)


async def db_get_logs(**kwargs) -> list:
    if settings.USE_DYNAMO:
        from database.dynamo import get_logs
        return get_logs(**{k: v for k, v in kwargs.items() if k in ("limit", "camera_id", "label")})
    else:
        from database.mongodb import get_logs
        return await get_logs(**kwargs)


async def db_get_stats() -> dict:
    if settings.USE_DYNAMO:
        from database.dynamo import get_stats
        return get_stats()
    else:
        from database.mongodb import get_stats
        return await get_stats()


async def db_get_trend(hours: int = 24) -> list:
    if settings.USE_DYNAMO:
        from database.dynamo import get_trend
        return get_trend(hours)
    else:
        from database.mongodb import get_trend
        return await get_trend(hours)


# ── Lifespan (startup / shutdown) ──

@asynccontextmanager
async def lifespan(app: FastAPI):
    global pipeline

    print("=" * 60)
    print(f"  {settings.APP_NAME} v{settings.APP_VERSION}")
    print("=" * 60)

    # 1. Connect database
    if settings.USE_DYNAMO:
        from database.dynamo import connect_dynamo
        connect_dynamo()
        print("[DB] Using DynamoDB")
    else:
        from database.mongodb import connect_mongo
        await connect_mongo()
        print("[DB] Using MongoDB")

    # 2. Load ML pipeline
    print("[ML] Loading QNN model + YOLO + preprocessors …")
    from model.inference import InferencePipeline

    pipeline = InferencePipeline(
        model_path=str(settings.MODEL_PATH),
        preprocessor_path=str(settings.PREPROCESSOR_PATH),
        yolo_model_path=str(settings.YOLO_MODEL_PATH),
        n_qubits=settings.N_QUBITS,
        num_frames=settings.NUM_FRAMES,
        target_size=settings.TARGET_SIZE,
        threshold=settings.ANOMALY_THRESHOLD,
    )
    print("[ML] Pipeline ready ✓")

    print(f"[Server] Listening on {settings.HOST}:{settings.PORT}")
    print("=" * 60)

    yield  # ── Application runs here ──

    # Shutdown
    if not settings.USE_DYNAMO:
        from database.mongodb import close_mongo
        await close_mongo()
    print("[Server] Shutdown complete")


# ── App factory ──

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Real-time traffic anomaly detection powered by a Hybrid Quantum Neural Network (8 qubits, 5 layers, 94% accuracy).",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routes ──
from routes.predict import router as predict_router
from routes.logs import router as logs_router
from routes.stats import router as stats_router
from routes.ws import router as ws_router

app.include_router(predict_router)
app.include_router(logs_router)
app.include_router(stats_router)
app.include_router(ws_router)


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "version": settings.APP_VERSION,
        "model_loaded": pipeline is not None,
        "database": "dynamo" if settings.USE_DYNAMO else "mongodb",
        "uptime_seconds": round(time.time() - _start_time, 1),
    }


# ── Run directly ──
if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
    )
