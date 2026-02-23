<div align="center">

# Quantum Neural Network for Traffic Anomaly Detection

**A hybrid quantum-classical system for real-time traffic surveillance anomaly detection**

[![Accuracy](https://img.shields.io/badge/Accuracy-92.9%25-success)](step16_results.json)
[![F1 Score](https://img.shields.io/badge/F1--Score-93.2%25-blue)](step16_results.json)
[![Qubits](https://img.shields.io/badge/Qubits-8-purple)](#architecture)
[![Python](https://img.shields.io/badge/Python-3.8%2B-yellow)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-Frontend-61DAFB)](https://react.dev)
[![License](https://img.shields.io/badge/License-Research-lightgrey)](#license)

</div>

---

## Overview

This project combines **classical computer vision** (YOLO11 + optical flow) with a **parameterized quantum circuit** (8-qubit, 5-layer PQC via PennyLane) to classify traffic surveillance videos as **Normal** or **Anomalous** — detecting accidents, illegal maneuvers, pedestrians on roadways, road spills, and more.

### Highlights

- **92.9% accuracy** on 85-sample held-out test set (93.2% F1, 0.93 ROC-AUC)
- **~350 trainable parameters** (120 quantum + ~230 classical) — orders of magnitude smaller than CNNs
- **Full-stack dashboard** — drag-and-drop video upload with instant predictions
- **Dual database support** — MongoDB or AWS DynamoDB
- **Real-time WebSocket streaming** for live anomaly monitoring

---

## Table of Contents

- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Results](#results)
- [Project Structure](#project-structure)
- [Getting Started](#getting-started)
- [Phase 1: Training](#phase-1-training)
- [Phase 2: Dashboard](#phase-2-dashboard)
- [API Reference](#api-reference)
- [How It Works](#how-it-works)
- [Roadmap](#roadmap)
- [References](#references)
- [License](#license)

---

## Architecture

### ML Pipeline

```
Video → Frame Extraction (16 frames, 224×224)
           ↓
    ┌──────┴──────┐
    │             │
 YOLO11        Optical Flow
 (5 feat)      (3 feat)
    │             │
    └──────┬──────┘
           ↓
  Feature Aggregation (mean/std/max/min → 32-d)
           ↓
  StandardScaler → PCA (32→8) → MinMaxScaler [0, 2π]
           ↓
  Quantum Circuit (8 qubits, 5 layers)
  RY encoding → [Rot + CNOT ring] × 5 → ⟨Z₀⟩
           ↓
  Dense(1→16) → ReLU → Dropout → Dense(16→1) → Sigmoid
           ↓
  Prediction: Normal / Anomalous (0–100% confidence)
```

### Dashboard Stack

```
React Frontend (Vite + Tailwind) ⟷ FastAPI Backend (port 8000) ⟷ MongoDB / DynamoDB
                                         ↕
                                    QNN Inference
                                    + YOLO11 + OpenCV
```

---

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| **Quantum ML** | PennyLane · Qiskit · Qiskit Aer |
| **Deep Learning** | PyTorch |
| **Object Detection** | YOLO11 (Ultralytics) |
| **Computer Vision** | OpenCV (dense optical flow) |
| **Backend** | FastAPI · Uvicorn · WebSockets · Pydantic |
| **Frontend** | React 18 · Vite · Tailwind CSS · Recharts |
| **Database** | MongoDB (motor async) · AWS DynamoDB (boto3) |
| **ML Tools** | scikit-learn · NumPy · Pandas · Matplotlib |

---

## Results

Evaluated on an 85-sample stratified test set:

| Metric | Score |
|--------|------:|
| **Accuracy** | 92.94% |
| **Precision** | 91.11% |
| **Recall** | 95.35% |
| **F1-Score** | 93.18% |
| **ROC-AUC** | 93.08% |
| **Cohen's κ** | 0.859 |
| **MCC** | 0.860 |

| Confusion Matrix | Pred Normal | Pred Anomalous |
|:---|:---:|:---:|
| **Actual Normal** | 38 (TN) | 4 (FP) |
| **Actual Anomalous** | 2 (FN) | 41 (TP) |

---

## Project Structure

```
QNN/
├── README.md
├── qnn_setup_test.ipynb           # Phase 1: full training pipeline (16 steps)
├── retrain_qnn.ipynb              # Enhanced retraining with augmentation
├── test_api.py                    # API integration test
│
├── qnn_traffic_model.pth          # Trained QNN checkpoint
├── preprocessors.pkl              # Scaler + PCA + MinMaxScaler
├── yolo11n.pt                     # YOLO11-nano weights
│
├── train_split.csv                # Training set paths & labels
├── val_split.csv                  # Validation set paths & labels
├── test_split.csv                 # Test set paths & labels
├── {train,val,test}_features.npz  # Extracted feature arrays
├── step16_results.json            # Final evaluation metrics
├── step16_evaluation.png          # Confusion matrix & ROC curve
├── step16_threshold_analysis.png  # Threshold optimization plot
│
├── test_normal.mp4                # Sample normal test video
├── test_abnormal.mp4              # Sample abnormal test video
│
├── normal/normal/                 # 36 normal traffic videos
├── abnormal (3)/abnormal/         # 177 abnormal videos
├── extra abnormal video/          # Additional abnormal videos
├── normal (2)/                    # Roboflow normal images (train/val/test)
├── normal & accident/             # Additional accident images
│
└── phase2_dashboard/
    ├── README.md
    ├── backend/
    │   ├── app.py                 # FastAPI application
    │   ├── config.py              # Pydantic settings
    │   ├── requirements.txt
    │   ├── model/
    │   │   ├── qnn_model.py       # HybridQNN module
    │   │   └── inference.py       # Feature extraction + prediction
    │   ├── routes/
    │   │   ├── predict.py         # POST /predict/upload
    │   │   ├── logs.py            # GET /logs
    │   │   ├── stats.py           # GET /stats
    │   │   └── ws.py              # WebSocket /ws/live
    │   ├── database/
    │   │   ├── mongodb.py         # MongoDB async (motor)
    │   │   └── dynamo.py          # DynamoDB adapter (boto3)
    │   ├── schemas/
    │   │   └── anomaly_schema.py
    │   └── utils/
    │       ├── frame_extractor.py
    │       └── alerts.py
    └── frontend/
        ├── package.json           # React 18 + Vite + Tailwind
        └── src/
            ├── App.jsx
            ├── components/
            │   ├── VideoUploadPanel.jsx
            │   ├── LiveFeedPanel.jsx
            │   ├── EventLogsTable.jsx
            │   ├── AnomalyTrendChart.jsx
            │   ├── SummaryCards.jsx
            │   ├── ConfidenceBarChart.jsx
            │   ├── PieChart.jsx
            │   ├── HeatmapChart.jsx
            │   ├── Sidebar.jsx
            │   ├── Navbar.jsx
            │   └── AlertBanner.jsx
            ├── hooks/useWebSocket.js
            ├── services/api.js
            └── styles/index.css
```

---

## Getting Started

### Prerequisites

| Requirement | Minimum |
|-------------|---------|
| Python | 3.8+ |
| Node.js | 18+ (for dashboard frontend) |
| RAM | 16 GB recommended |
| GPU | Optional (speeds up YOLO11) |
| Database | MongoDB **or** AWS credentials for DynamoDB |

### Installation

```bash
# Clone
git clone https://github.com/<your-username>/QNN.git
cd QNN

# Quantum computing
pip install pennylane pennylane-qiskit qiskit qiskit-aer

# Deep learning & CV
pip install torch torchvision torchaudio
pip install opencv-python ultralytics

# ML tools
pip install scikit-learn numpy pandas matplotlib seaborn tqdm pillow

# Verify
python -c "import pennylane, torch, cv2, ultralytics; print('✓ All imports OK')"
```

---

## Phase 1: Training

The training pipeline lives in `qnn_setup_test.ipynb` with 16 sequential steps:

| Steps | Stage |
|-------|-------|
| 1–4 | Setup, data loading, anomaly categorization, visualization |
| 5–6 | Stratified train/val/test split, frame extraction |
| 7–9 | YOLO11 features + optical flow + aggregation → 32-d vectors |
| 10 | Quantum preprocessing (StandardScaler → PCA → MinMax [0, 2π]) |
| 11–12 | Quantum circuit design + HybridQNN model definition |
| 13–14 | Training (Adam, lr=0.01, BCELoss) + checkpoint saving |
| 15–16 | Inference pipeline + final evaluation |

### Running Training

```bash
# Jupyter
jupyter notebook qnn_setup_test.ipynb

# Or VS Code with Jupyter extension
```

> **Full dataset training**: ~30–60 min. The `retrain_qnn.ipynb` notebook adds JPEG compression augmentation and multi-source data for improved robustness.

---

## Phase 2: Dashboard

### Backend

```bash
cd phase2_dashboard/backend
pip install -r requirements.txt
cp .env.example .env    # configure database, paths
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

### Frontend

```bash
cd phase2_dashboard/frontend
npm install
npm run dev             # http://localhost:5173
```

### Database

| Setting | Database |
|---------|----------|
| `USE_DYNAMO=true` | AWS DynamoDB (requires AWS credentials) |
| `USE_DYNAMO=false` | Local MongoDB |

### Dashboard Features

- **Video Upload** — drag-and-drop `.mp4` with instant prediction
- **Live Feed** — real-time WebSocket anomaly stream
- **Event Logs** — filterable, searchable prediction history
- **Analytics** — trend charts, confidence distribution, pie charts, temporal heatmap
- **Alerts** — real-time banner for high-confidence anomalies

---

## API Reference

**Base URL**: `http://localhost:8000`

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/predict/upload` | Upload video for anomaly prediction |
| `GET` | `/logs` | Event logs (filter: `camera_id`, `label`, `limit`) |
| `GET` | `/stats` | Dashboard summary statistics |
| `WS` | `/ws/live` | Real-time event stream |
| `GET` | `/health` | Health check |

### Example

```bash
curl -X POST http://localhost:8000/predict/upload \
  -F "file=@test_abnormal.mp4" \
  -F "camera_id=cam_01"
```

```json
{
  "prediction": "Anomalous",
  "anomaly_score": 0.9008,
  "confidence": 90.08,
  "probability_abnormal": 0.9008,
  "probability_normal": 0.0992
}
```

---

## How It Works

### 1. Feature Extraction (Classical)

- **YOLO11** detects vehicles per frame → 5 features (count, confidence, bbox area, density, spatial variance)
- **Farnebäck optical flow** captures motion → 3 features (magnitude, intensity, direction variance)
- **Aggregation**: 8 features × 16 frames → (mean, std, max, min) → **32-d vector**

### 2. Quantum Encoding

```
32-d → StandardScaler → PCA (8 components, ~91% variance) → MinMaxScaler [0, 2π]
```

### 3. Quantum Circuit

- **8 qubits**, **5 variational layers**
- Per layer: `RY(θᵢ)` angle encoding → `Rot(α,β,γ)` rotations → `CNOT` ring entanglement
- Measurement: `⟨Z₀⟩` expectation → scaled to [0, 1]
- **120 trainable quantum parameters** + ~230 classical (post-processing layers)

### 4. Training

| Parameter | Value |
|-----------|-------|
| Loss | BCELoss |
| Optimizer | Adam (lr=0.01, weight_decay=1e-4) |
| Batch size | 4 |
| Epochs | 20–50 |
| Simulator | PennyLane `default.qubit` |

---

## Roadmap

- [ ] Multi-class anomaly subtype classification
- [ ] Quantum circuit explainability module
- [ ] Real quantum hardware integration (IBM Quantum / AWS Braket)
- [ ] Real-time video stream processing
- [ ] Classical model benchmarks (ResNet, ViT)
- [ ] Docker Compose full-stack deployment
- [ ] CI/CD with GitHub Actions
- [ ] Email/SMS alerting system

---

## References

- **PennyLane** — [pennylane.ai](https://pennylane.ai/)
- **Qiskit** — [qiskit.org](https://qiskit.org/)
- **Ultralytics YOLO** — [docs.ultralytics.com](https://docs.ultralytics.com/)
- **OpenCV** — [docs.opencv.org](https://docs.opencv.org/)
- Benedetti et al., *Parameterized quantum circuits as machine learning models*, Quantum Sci. Technol. (2019)
- Farnebäck, *Two-Frame Motion Estimation Based on Polynomial Expansion*, SCIA (2003)

---

## License

This project is developed for **research and educational purposes**.

---

## Acknowledgments

[PennyLane](https://pennylane.ai/) · [Ultralytics](https://ultralytics.com/) · [OpenCV](https://opencv.org/) · [PyTorch](https://pytorch.org/) · [FastAPI](https://fastapi.tiangolo.com/) · [React](https://react.dev/)

---

<p align="center">
  <sub>Last Updated: February 2026 · Version 2.0.0 · Active Development</sub>
</p>
