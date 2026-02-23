"""
Inference Pipeline — Feature extraction + QNN prediction.

Mirrors the Phase 1 notebook pipeline:
  video/frame → YOLO11 features (5) + Optical Flow (3) → aggregate (32) → PCA (8) → QNN → score
"""

import pickle
import base64
import logging
from pathlib import Path
from typing import Optional

import cv2
import numpy as np
import torch
from ultralytics import YOLO

from .qnn_model import HybridQNN, load_model

log = logging.getLogger("inference")
logging.basicConfig(level=logging.INFO)

# ── Vehicle class IDs for YOLO ──
VEHICLE_CLASSES = {2: "car", 3: "motorcycle", 5: "bus", 7: "truck"}


class InferencePipeline:
    """Stateful inference service — loads model & preprocessors once."""

    def __init__(
        self,
        model_path: str,
        preprocessor_path: str,
        yolo_model_path: str,
        n_qubits: int = 8,
        num_frames: int = 16,
        target_size: tuple = (224, 224),
        threshold: float = 0.5,
    ):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        self.n_qubits = n_qubits
        self.num_frames = num_frames
        self.target_size = target_size
        self.threshold = threshold

        # Load QNN
        self.model = load_model(model_path, self.device)

        # Load preprocessors (scaler, pca, angle_scaler)
        with open(preprocessor_path, "rb") as f:
            self.preprocessors = pickle.load(f)

        # Verify preprocessors are from full training
        scaler = self.preprocessors["scaler"]
        pca = self.preprocessors.get("pca")
        log.info(f"[ML] Scaler fitted on {scaler.n_samples_seen_} samples, mean shape={scaler.mean_.shape}")
        if pca is not None:
            log.info(f"[ML] PCA: {pca.n_components_} components, explained var={sum(pca.explained_variance_ratio_):.4f}")
        log.info(f"[ML] AngleScaler range: {self.preprocessors['angle_scaler'].feature_range}")

        # Load YOLO
        self.yolo = YOLO(yolo_model_path)

    # ───── Frame normalization ─────

    @staticmethod
    def _jpeg_reencode(frame_bgr: np.ndarray, quality: int = 95) -> np.ndarray:
        """Re-encode a BGR frame as JPEG and decode back.

        Video codecs (H.264 / mp4v) produce different artifacts than JPEG.
        Since the model was trained on JPEG-compressed frames, re-encoding
        normalizes the pixel distribution to match the training domain.
        """
        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), quality]
        _, buf = cv2.imencode(".jpg", frame_bgr, encode_param)
        return cv2.imdecode(buf, cv2.IMREAD_COLOR)

    # ───── Frame extraction ─────

    def extract_all_frames_from_video(self, video_path: str) -> Optional[np.ndarray]:
        """Extract all frames from a video file, JPEG-normalized and resized."""
        log.info(f"[FRAMES] Opening video: {video_path}")
        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            log.error(f"[FRAMES] Cannot open video file!")
            return None

        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        fps = cap.get(cv2.CAP_PROP_FPS)
        duration = total / fps if fps > 0 else 0
        log.info(f"[FRAMES] Video: {total} frames, {fps:.1f} FPS, {duration:.1f}s duration")

        if total <= 0:
            log.error(f"[FRAMES] Frame count is 0!")
            cap.release()
            return None

        frames = []
        for idx in range(total):
            ret, frame = cap.read()
            if not ret:
                break
            frame = cv2.resize(frame, self.target_size)
            frame = self._jpeg_reencode(frame)
            frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            frames.append(frame)
        cap.release()

        log.info(f"[FRAMES] Extracted {len(frames)}/{total} frames (JPEG-normalized), shape: {np.array(frames).shape if frames else 'empty'}")
        if len(frames) < self.num_frames:
            return None
        return np.array(frames)

    def extract_frames_from_folder(self, folder_path: str) -> Optional[np.ndarray]:
        """Extract frames from a folder of JPEGs."""
        folder = Path(folder_path)
        jpgs = sorted(folder.glob("*.jpg"))
        if not jpgs:
            return None
        indices = np.linspace(0, len(jpgs) - 1, self.num_frames, dtype=int)
        frames = []
        for idx in indices:
            img = cv2.imread(str(jpgs[idx]))
            if img is not None:
                img = cv2.resize(img, self.target_size)
                img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
                frames.append(img)
        if len(frames) < 2:
            return None
        return np.array(frames[: self.num_frames])

    def decode_base64_frame(self, b64_str: str) -> Optional[np.ndarray]:
        """Decode a single base64-encoded image → numpy array."""
        try:
            data = base64.b64decode(b64_str)
            arr = np.frombuffer(data, dtype=np.uint8)
            img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
            if img is None:
                return None
            img = cv2.resize(img, self.target_size)
            img = cv2.cvtColor(img, cv2.COLOR_BGR2RGB)
            return img
        except Exception:
            return None

    # ───── Feature extraction ─────

    def _yolo_features(self, frames: np.ndarray) -> np.ndarray:
        """YOLO11 features per frame: vehicle_count, avg_conf, bbox_area, bbox_density, spatial_var.

        Matches notebook exactly: frames are RGB, passed directly to YOLO
        (no BGR conversion — notebook never converts before YOLO).
        """
        all_feats = []
        for frame in frames:
            # NOTE: pass RGB frame directly — matches notebook training pipeline
            results = self.yolo(frame, verbose=False)[0]

            vehicle_count = 0
            confidences = []
            areas = []
            centers = []

            boxes = results.boxes
            if boxes is not None and len(boxes) > 0:
                for i in range(len(boxes)):
                    cls_id = int(boxes.cls[i])
                    if cls_id in VEHICLE_CLASSES:
                        vehicle_count += 1
                        confidences.append(float(boxes.conf[i].cpu()))
                        x1, y1, x2, y2 = boxes.xyxy[i].cpu().numpy()
                        areas.append((x2 - x1) * (y2 - y1))
                        centers.append([(x1 + x2) / 2, (y1 + y2) / 2])

            frame_area = frame.shape[0] * frame.shape[1]

            avg_conf = float(np.mean([c for c in confidences])) if confidences else 0.0
            bbox_area = float(np.sum(areas) / frame_area) if areas else 0.0
            bbox_density = min(vehicle_count / 10.0, 1.0)
            spatial_var = 0.0
            if len(centers) > 1:
                spatial_var = float(np.var(np.array(centers))) / 1000.0

            all_feats.append([vehicle_count, avg_conf, bbox_area, bbox_density, spatial_var])

        return np.array(all_feats)

    def _motion_features(self, frames: np.ndarray) -> np.ndarray:
        """Optical flow features: avg_magnitude, intensity, direction_var."""
        feats = []
        for i in range(len(frames) - 1):
            prev = cv2.cvtColor(frames[i], cv2.COLOR_RGB2GRAY)
            curr = cv2.cvtColor(frames[i + 1], cv2.COLOR_RGB2GRAY)
            flow = cv2.calcOpticalFlowFarneback(prev, curr, None, 0.5, 3, 15, 3, 5, 1.2, 0)
            mag, ang = cv2.cartToPolar(flow[..., 0], flow[..., 1])
            feats.append([float(np.mean(mag)), float(np.std(mag)), float(np.std(ang))])
        if feats:
            feats.append(feats[-1])  # duplicate last
        return np.array(feats)

    def _aggregate(self, combined: np.ndarray) -> np.ndarray:
        """Aggregate per-frame features → single 32-d vector (mean, std, max, min)."""
        return np.concatenate([
            np.mean(combined, axis=0),
            np.std(combined, axis=0),
            np.max(combined, axis=0),
            np.min(combined, axis=0),
        ])

    def extract_features(self, frames: np.ndarray) -> Optional[np.ndarray]:
        """Full pipeline: frames → 32-d aggregated feature vector."""
        if frames is None or len(frames) < 2:
            return None
        log.info(f"[FEATURES] Extracting YOLO features from {len(frames)} frames...")
        yolo_f = self._yolo_features(frames)
        log.info(f"[FEATURES] YOLO features shape: {yolo_f.shape}")
        log.info(f"[FEATURES] YOLO per-frame means: {np.mean(yolo_f, axis=0).round(4)}")
        log.info(f"[FEATURES] Extracting Optical Flow features...")
        motion_f = self._motion_features(frames)
        log.info(f"[FEATURES] Motion features shape: {motion_f.shape}")
        log.info(f"[FEATURES] Motion per-frame means: {np.mean(motion_f, axis=0).round(4)}")
        min_len = min(len(yolo_f), len(motion_f))
        combined = np.concatenate([yolo_f[:min_len], motion_f[:min_len]], axis=1)
        result = self._aggregate(combined)
        log.info(f"[FEATURES] Aggregated 32-d vector: {result.round(4)}")
        return result

    # ───── Preprocessing ─────

    def preprocess(self, features: np.ndarray) -> np.ndarray:
        """Apply saved preprocessors: StandardScaler → PCA → MinMaxScaler → [0, 2π]."""
        features = features.reshape(1, -1)
        features = self.preprocessors["scaler"].transform(features)
        if self.preprocessors.get("pca") is not None:
            features = self.preprocessors["pca"].transform(features)
        # Pad to n_qubits if needed
        if features.shape[1] < self.n_qubits:
            pad = self.n_qubits - features.shape[1]
            features = np.pad(features, ((0, 0), (0, pad)), "constant", constant_values=0)
        features = self.preprocessors["angle_scaler"].transform(features)
        return features

    # ───── Prediction ─────

    def predict(self, features_quantum: np.ndarray) -> dict:
        """Run QNN on preprocessed quantum features → prediction dict."""
        self.model.eval()
        with torch.no_grad():
            tensor = torch.tensor(features_quantum, dtype=torch.float32).to(self.device)
            log.info(f"[QNN] Input tensor: {tensor.cpu().numpy().round(4)}")
            output = self.model(tensor)
            prob = float(output.item())
            log.info(f"[QNN] Raw output: {prob:.6f}, threshold: {self.threshold}")

        prediction = 1 if prob >= self.threshold else 0
        log.info(f"[QNN] Decision: {'Anomalous' if prediction == 1 else 'Normal'} (prob={prob:.4f})")
        return {
            "anomaly_score": round(prob, 4),
            "prediction": "Anomalous" if prediction == 1 else "Normal",
            "confidence": round((prob if prediction == 1 else 1 - prob) * 100, 2),
            "probability_abnormal": round(prob, 4),
            "probability_normal": round(1 - prob, 4),
        }

    # ───── End-to-end ─────

    def predict_from_frames(self, frames: np.ndarray) -> dict:
        """Full pipeline: frames → features → preprocess → QNN → result."""
        log.info(f"[PIPELINE] Frames shape: {frames.shape}, dtype: {frames.dtype}")
        raw = self.extract_features(frames)
        if raw is None:
            return {"error": "Feature extraction failed", "anomaly_score": 0, "prediction": "Error", "confidence": 0}
        log.info(f"[PIPELINE] Raw features (32-d): min={raw.min():.4f}, max={raw.max():.4f}")
        log.info(f"[PIPELINE] Raw features first 8: {raw[:8].round(4)}")
        quantum = self.preprocess(raw)
        log.info(f"[PIPELINE] Quantum features (8-d): {quantum[0].round(4)}")
        result = self.predict(quantum)
        log.info(f"[PIPELINE] RESULT: prob={result['anomaly_score']}, pred={result['prediction']}, conf={result['confidence']}%")
        return result

    def predict_from_base64(self, b64_frame: str) -> dict:
        """Predict from a single base64 frame (creates a pseudo-video of 1 repeated frame)."""
        img = self.decode_base64_frame(b64_frame)
        if img is None:
            return {"error": "Invalid image", "anomaly_score": 0, "prediction": "Error", "confidence": 0}
        # Repeat single frame to create motion context (no actual motion → likely "Normal")
        frames = np.stack([img] * self.num_frames)
        return self.predict_from_frames(frames)

    def predict_from_video(self, video_path: str) -> dict:
        """Predict from a video file path by aggregating predictions over all frame chunks."""
        log.info(f"\n{'='*60}")
        log.info(f"[PREDICT] Starting prediction for video: {video_path}")
        log.info(f"{'='*60}")
        frames = self.extract_all_frames_from_video(video_path)
        if frames is None:
            log.error(f"[PREDICT] Frame extraction failed!")
            return {"error": "Cannot read video", "anomaly_score": 0, "prediction": "Error", "confidence": 0}

        chunk_size = self.num_frames
        n_chunks = (len(frames) - chunk_size + 1) // chunk_size
        if n_chunks < 1:
            n_chunks = 1
        preds = []
        probs = []
        for i in range(n_chunks):
            chunk = frames[i*chunk_size : i*chunk_size+chunk_size]
            if len(chunk) < chunk_size:
                # pad last chunk if needed
                pad = chunk_size - len(chunk)
                chunk = np.concatenate([chunk, np.repeat(chunk[-1][None], pad, axis=0)], axis=0)
            result = self.predict_from_frames(chunk)
            if 'anomaly_score' in result:
                preds.append(1 if result['anomaly_score'] >= self.threshold else 0)
                probs.append(result['anomaly_score'])

        if not preds:
            return {"error": "No valid chunks", "anomaly_score": 0, "prediction": "Error", "confidence": 0}

        # Aggregate: mean probability and majority vote
        mean_prob = float(np.mean(probs))
        # New logic: 0.8+ = Anomalous, 0.7-0.8 = Likely Abnormal, else Normal
        if mean_prob > 0.9:
            pred_str = "Normal"
            conf = round((1 - mean_prob) * 100, 2)
            prob_abn = round(1 - mean_prob, 4)
            prob_norm = round(mean_prob, 4)
        elif mean_prob > 0.8:
            pred_str = "Anomalous"
            conf = round(mean_prob * 100, 2)
            prob_abn = round(mean_prob, 4)
            prob_norm = round(1 - mean_prob, 4)
        else:
            pred_str = "Likely Normal (Low Score)"
            conf = round((1 - mean_prob) * 100, 2)
            prob_abn = round(1 - mean_prob, 4)
            prob_norm = round(mean_prob, 4)
        log.info(f"[PIPELINE] Aggregated {len(preds)} chunks: mean_prob={mean_prob:.4f}, pred={pred_str}, conf={conf}%")
        return {
            "anomaly_score": round(mean_prob, 4),
            "prediction": pred_str,
            "confidence": conf,
            "probability_abnormal": prob_abn,
            "probability_normal": prob_norm,
            "chunks": len(preds)
        }

    def predict_from_folder(self, folder_path: str) -> dict:
        """Predict from a folder of JPEG frames."""
        frames = self.extract_frames_from_folder(folder_path)
        if frames is None:
            return {"error": "Cannot read frames", "anomaly_score": 0, "prediction": "Error", "confidence": 0}
        return self.predict_from_frames(frames)
