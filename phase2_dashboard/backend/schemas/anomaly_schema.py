"""
Pydantic schemas for request / response validation.
"""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


# ── Request Schemas ──

class PredictFrameRequest(BaseModel):
    """Single base64-encoded video frame."""
    video_frame: str = Field(..., description="Base64-encoded JPEG/PNG image")
    camera_id: str = Field(default="cam_01", description="Camera identifier")


class PredictVideoRequest(BaseModel):
    """Video file path on server."""
    video_path: str = Field(..., description="Absolute path to video file")
    camera_id: str = Field(default="cam_01")


class PredictFolderRequest(BaseModel):
    """Folder of JPEG frames."""
    folder_path: str = Field(..., description="Absolute path to frame folder")
    camera_id: str = Field(default="cam_01")


# ── Response Schemas ──

class PredictionResponse(BaseModel):
    anomaly_score: float = Field(..., ge=0, le=1)
    prediction: str  # "Normal" or "Anomalous"
    confidence: float = Field(..., ge=0, le=100)
    probability_abnormal: Optional[float] = None
    probability_normal: Optional[float] = None
    camera_id: Optional[str] = None
    timestamp: Optional[datetime] = None
    filename: Optional[str] = None
    file_size_mb: Optional[float] = None
    error: Optional[str] = None


class LogEntry(BaseModel):
    timestamp: datetime
    camera_id: str
    anomaly_score: float
    label: str
    confidence: float
    action_taken: Optional[str] = None
    model_version: Optional[str] = None


class LogsResponse(BaseModel):
    logs: list[LogEntry]
    total: int
    page: int
    limit: int


class StatsResponse(BaseModel):
    total_events: int
    anomalies_detected: int
    normal_events: int
    accuracy: float
    avg_confidence: float
    camera_stats: Optional[list] = None


class TrendPoint(BaseModel):
    hour: str
    total: int
    anomalies: int


class HealthResponse(BaseModel):
    status: str
    version: str
    model_loaded: bool
    database: str
    uptime_seconds: float
