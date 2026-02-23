"""
Prediction routes — video upload + processing
"""

import os
import tempfile
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, UploadFile, File, Form

from schemas.anomaly_schema import (
    PredictFrameRequest,
    PredictVideoRequest,
    PredictFolderRequest,
    PredictionResponse,
)

router = APIRouter(tags=["Prediction"])


# ─────────────────────────────────────────────
# POST /predict/upload  — DRAG & DROP VIDEO
# ─────────────────────────────────────────────

@router.post("/predict/upload", response_model=PredictionResponse)
async def predict_upload(
    file: UploadFile = File(..., description="Video file (.mp4, .avi, .mov, .mkv)"),
    camera_id: str = Form(default="upload"),
):
    """
    Accept a video file upload, run the full QNN pipeline, return prediction.

    Flow:
      Upload → save temp file → extract frames → YOLO + OpticalFlow
      → aggregate → PCA → QNN → anomaly score + confidence
      → store log in DynamoDB → broadcast via WebSocket → return result
    """
    from app import pipeline, db_insert

    # Validate file type
    allowed = {".mp4", ".avi", ".mov", ".mkv", ".webm", ".wmv", ".flv"}
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in allowed:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type: {ext}. Allowed: {', '.join(allowed)}",
        )

    # Save to temp file
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=ext)
    try:
        contents = await file.read()
        tmp.write(contents)
        tmp.flush()
        tmp.close()

        # Run QNN inference pipeline
        result = pipeline.predict_from_video(tmp.name)
        if result.get("error"):
            raise HTTPException(status_code=422, detail=result["error"])

        # Enrich result
        now = datetime.now(timezone.utc)
        result["filename"] = file.filename
        result["file_size_mb"] = round(len(contents) / (1024 * 1024), 2)

        # Store in DynamoDB
        log = {
            "camera_id": camera_id,
            "anomaly_score": result["anomaly_score"],
            "label": result["prediction"],
            "confidence": result["confidence"],
            "timestamp": now,
            "filename": file.filename,
            "action_taken": "alert_sent" if result["prediction"] == "Anomalous" else "none",
        }
        await db_insert(log)

        # Broadcast via WebSocket
        from routes.ws import broadcast
        await broadcast({
            **result,
            "camera_id": camera_id,
            "timestamp": now.isoformat(),
        })

        return PredictionResponse(
            anomaly_score=result["anomaly_score"],
            prediction=result["prediction"],
            confidence=result["confidence"],
            probability_abnormal=result.get("probability_abnormal"),
            probability_normal=result.get("probability_normal"),
            camera_id=camera_id,
            timestamp=now,
            filename=file.filename,
        )

    finally:
        # Clean up temp file
        try:
            os.unlink(tmp.name)
        except OSError:
            pass


@router.post("/predict", response_model=PredictionResponse)
async def predict_frame(req: PredictFrameRequest):
    """Predict anomaly from a single base64-encoded video frame."""
    from app import pipeline, db_insert

    result = pipeline.predict_from_base64(req.video_frame)
    if result.get("error"):
        raise HTTPException(status_code=400, detail=result["error"])

    # Log to database
    log = {
        "camera_id": req.camera_id,
        "anomaly_score": result["anomaly_score"],
        "label": result["prediction"],
        "confidence": result["confidence"],
        "timestamp": datetime.now(timezone.utc),
        "action_taken": "alert_sent" if result["prediction"] == "Anomalous" else "none",
    }
    await db_insert(log)

    # Broadcast via WebSocket
    from routes.ws import broadcast
    await broadcast({**result, "camera_id": req.camera_id, "timestamp": log["timestamp"].isoformat()})

    return PredictionResponse(
        **result,
        camera_id=req.camera_id,
        timestamp=log["timestamp"],
    )


@router.post("/predict/video", response_model=PredictionResponse)
async def predict_video(req: PredictVideoRequest):
    """Predict anomaly from a video file on the server."""
    from app import pipeline, db_insert

    result = pipeline.predict_from_video(req.video_path)
    if result.get("error"):
        raise HTTPException(status_code=400, detail=result["error"])

    log = {
        "camera_id": req.camera_id,
        "anomaly_score": result["anomaly_score"],
        "label": result["prediction"],
        "confidence": result["confidence"],
        "timestamp": datetime.now(timezone.utc),
        "action_taken": "alert_sent" if result["prediction"] == "Anomalous" else "none",
    }
    await db_insert(log)

    from routes.ws import broadcast
    await broadcast({**result, "camera_id": req.camera_id, "timestamp": log["timestamp"].isoformat()})

    return PredictionResponse(**result, camera_id=req.camera_id, timestamp=log["timestamp"])


@router.post("/predict/folder", response_model=PredictionResponse)
async def predict_folder(req: PredictFolderRequest):
    """Predict anomaly from a folder of JPEG frames."""
    from app import pipeline, db_insert

    result = pipeline.predict_from_folder(req.folder_path)
    if result.get("error"):
        raise HTTPException(status_code=400, detail=result["error"])

    log = {
        "camera_id": req.camera_id,
        "anomaly_score": result["anomaly_score"],
        "label": result["prediction"],
        "confidence": result["confidence"],
        "timestamp": datetime.now(timezone.utc),
        "action_taken": "alert_sent" if result["prediction"] == "Anomalous" else "none",
    }
    await db_insert(log)

    from routes.ws import broadcast
    await broadcast({**result, "camera_id": req.camera_id, "timestamp": log["timestamp"].isoformat()})

    return PredictionResponse(**result, camera_id=req.camera_id, timestamp=log["timestamp"])
