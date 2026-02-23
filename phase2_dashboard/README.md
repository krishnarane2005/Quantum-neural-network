# 🚀 Phase 2: QNN Traffic Anomaly — Production Dashboard System

## Architecture Overview

```
Camera / Video Upload
        ↓
Frame Extractor (OpenCV)
        ↓
Feature Extractor (YOLO11 + Optical Flow)
        ↓
QNN Model (94% accuracy, 8 qubits, 5 layers)
        ↓
Anomaly Score Generator
        ↓
Backend API (FastAPI + WebSockets)
        ↓
Database (MongoDB via motor / boto3 DynamoDB)
        ↓
React Dashboard (Live Monitoring)
```

## Tech Stack

| Layer      | Technology                                    |
|------------|-----------------------------------------------|
| Backend    | FastAPI, Uvicorn, WebSockets                  |
| ML         | PyTorch, PennyLane, YOLO11, OpenCV            |
| Database   | MongoDB (motor async driver) / DynamoDB       |
| Frontend   | React 18, Tailwind CSS, Recharts, Axios       |
| Real-time  | WebSockets (FastAPI native)                   |
| DevOps     | Docker, Nginx, AWS EC2                        |

## Folder Structure

```
phase2_dashboard/
├── backend/
│   ├── app.py                  # FastAPI entrypoint
│   ├── config.py               # Settings & env vars
│   ├── requirements.txt        # Python dependencies
│   ├── model/
│   │   ├── __init__.py
│   │   ├── qnn_model.py        # HybridQNN class + quantum circuit
│   │   └── inference.py        # Feature extraction + prediction pipeline
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── predict.py          # POST /predict
│   │   ├── logs.py             # GET /logs
│   │   ├── stats.py            # GET /stats
│   │   └── ws.py               # WebSocket /ws/live
│   ├── database/
│   │   ├── __init__.py
│   │   ├── mongodb.py          # MongoDB async connection (motor)
│   │   └── dynamo.py           # DynamoDB adapter (boto3)
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── anomaly_schema.py   # Pydantic models
│   └── utils/
│       ├── __init__.py
│       ├── frame_extractor.py  # Video → frames
│       └── alerts.py           # Email / SMS notifications
├── frontend/
│   ├── package.json
│   ├── tailwind.config.js
│   ├── postcss.config.js
│   ├── public/
│   │   └── index.html
│   └── src/
│       ├── index.js
│       ├── App.js
│       ├── components/
│       │   ├── Sidebar.jsx
│       │   ├── Navbar.jsx
│       │   ├── SummaryCards.jsx
│       │   ├── AnomalyTrendChart.jsx
│       │   ├── PieChart.jsx
│       │   ├── ConfidenceBarChart.jsx
│       │   ├── HeatmapChart.jsx
│       │   ├── LiveFeedPanel.jsx
│       │   ├── EventLogsTable.jsx
│       │   └── AlertBanner.jsx
│       ├── hooks/
│       │   └── useWebSocket.js
│       ├── services/
│       │   └── api.js
│       └── styles/
│           └── index.css
├── docker-compose.yml
├── Dockerfile.backend
├── Dockerfile.frontend
└── nginx.conf
```

## API Endpoints

| Method | Endpoint        | Description                     |
|--------|-----------------|---------------------------------|
| POST   | `/predict`      | Predict anomaly from video frame|
| GET    | `/logs`         | Get anomaly event logs          |
| GET    | `/stats`        | Dashboard summary statistics    |
| WS     | `/ws/live`      | Real-time anomaly stream        |
| GET    | `/health`       | Health check                    |

## Database Schema (MongoDB: `anomaly_logs`)

```json
{
  "_id": "ObjectId",
  "timestamp": "ISODate",
  "camera_id": "string",
  "anomaly_score": "float (0-1)",
  "label": "string (Normal/Anomalous)",
  "confidence": "float (0-100)",
  "prediction_raw": "float",
  "frame_thumbnail": "base64 string (optional)",
  "action_taken": "string",
  "model_version": "string"
}
```

## Getting Started

### Backend
```bash
cd backend
pip install -r requirements.txt
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

### Frontend
```bash
cd frontend
npm install
npm start
```

### Docker (Full Stack)
```bash
docker-compose up --build
```
