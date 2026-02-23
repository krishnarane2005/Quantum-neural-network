# ── Phase 2 Backend Configuration ──
import os
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # ── App ──
    APP_NAME: str = "QNN Traffic Anomaly Dashboard"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = True

    # ── Paths (relative to project root) ──
    PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent.parent  # d:\QNN\QNN
    MODEL_PATH: Path = Path("")
    PREPROCESSOR_PATH: Path = Path("")
    YOLO_MODEL_PATH: Path = Path("")

    # ── DynamoDB (PRIMARY database) ──
    USE_DYNAMO: bool = True
    AWS_REGION: str = "us-east-1"
    AWS_ACCESS_KEY: str = "AKIA3NX4D4HKPX5RBWX5"       # Your AWS Access Key ID
    AWS_SECRET_KEY: str = "fjS5BhHnUHtzXZNFo283GGANrW8xHoxp628yxfeB"       # Your AWS Secret Access Key
    DYNAMO_TABLE: str = "qnn_anomaly_logs"
    DYNAMO_ENDPOINT: str = ""      # Leave empty for real AWS; set for local testing

    # ── MongoDB (optional fallback, set USE_DYNAMO=false to switch) ──
    MONGO_URI: str = "mongodb://localhost:27017"
    MONGO_DB_NAME: str = "qnn_traffic"
    MONGO_COLLECTION: str = "anomaly_logs"

    # ── Model ──
    N_QUBITS: int = 8
    N_LAYERS: int = 5
    ANOMALY_THRESHOLD: float = 0.5
    NUM_FRAMES: int = 16
    TARGET_SIZE: tuple = (224, 224)

    # ── Server ──
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    CORS_ORIGINS: list = ["http://localhost:3000", "http://localhost:5173"]

    # ── Alerts ──
    ALERT_EMAIL_ENABLED: bool = False
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    ALERT_RECIPIENTS: list = []

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

    def model_post_init(self, __context):
        """Set derived paths after initialization."""
        if not self.MODEL_PATH or str(self.MODEL_PATH) == ".":
            self.MODEL_PATH = self.PROJECT_ROOT / "qnn_traffic_model.pth"
        if not self.PREPROCESSOR_PATH or str(self.PREPROCESSOR_PATH) == ".":
            self.PREPROCESSOR_PATH = self.PROJECT_ROOT / "preprocessors.pkl"
        if not self.YOLO_MODEL_PATH or str(self.YOLO_MODEL_PATH) == ".":
            self.YOLO_MODEL_PATH = self.PROJECT_ROOT / "yolo11n.pt"


settings = Settings()
