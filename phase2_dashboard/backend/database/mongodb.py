"""
MongoDB async layer using motor.

Collection: anomaly_logs
Indexes: timestamp (descending), camera_id, label
"""

from datetime import datetime, timezone
from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import DESCENDING

from config import settings

_client: Optional[AsyncIOMotorClient] = None
_db: Optional[AsyncIOMotorDatabase] = None


async def connect_mongo():
    """Open MongoDB connection and create indexes."""
    global _client, _db
    _client = AsyncIOMotorClient(settings.MONGO_URI)
    _db = _client[settings.MONGO_DB_NAME]

    # Create indexes
    col = _db[settings.MONGO_COLLECTION]
    await col.create_index([("timestamp", DESCENDING)])
    await col.create_index("camera_id")
    await col.create_index("label")
    print(f"[MongoDB] Connected to {settings.MONGO_URI}/{settings.MONGO_DB_NAME}")


async def close_mongo():
    global _client
    if _client:
        _client.close()
        print("[MongoDB] Connection closed")


def get_db() -> AsyncIOMotorDatabase:
    return _db


def get_collection():
    return _db[settings.MONGO_COLLECTION]


# ── CRUD helpers ──

async def insert_log(log: dict) -> str:
    """Insert an anomaly log and return its ID."""
    log.setdefault("timestamp", datetime.now(timezone.utc))
    log.setdefault("model_version", settings.APP_VERSION)
    result = await get_collection().insert_one(log)
    return str(result.inserted_id)


async def get_logs(
    skip: int = 0,
    limit: int = 50,
    camera_id: Optional[str] = None,
    label: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
) -> list[dict]:
    """Fetch anomaly logs with optional filters."""
    query = {}
    if camera_id:
        query["camera_id"] = camera_id
    if label:
        query["label"] = label
    if start_date or end_date:
        query["timestamp"] = {}
        if start_date:
            query["timestamp"]["$gte"] = start_date
        if end_date:
            query["timestamp"]["$lte"] = end_date

    cursor = (
        get_collection()
        .find(query, {"_id": 0})
        .sort("timestamp", DESCENDING)
        .skip(skip)
        .limit(limit)
    )
    return await cursor.to_list(length=limit)


async def get_stats() -> dict:
    """Aggregate dashboard statistics."""
    col = get_collection()
    total = await col.count_documents({})
    anomalies = await col.count_documents({"label": "Anomalous"})
    normal = await col.count_documents({"label": "Normal"})

    # Average confidence
    pipeline = [{"$group": {"_id": None, "avg_confidence": {"$avg": "$confidence"}}}]
    agg = await col.aggregate(pipeline).to_list(1)
    avg_conf = round(agg[0]["avg_confidence"], 2) if agg and agg[0].get("avg_confidence") else 0

    # Camera-wise breakdown
    cam_pipeline = [
        {"$group": {"_id": "$camera_id", "count": {"$sum": 1}, "anomalies": {"$sum": {"$cond": [{"$eq": ["$label", "Anomalous"]}, 1, 0]}}}},
        {"$sort": {"count": -1}},
    ]
    cam_stats = await col.aggregate(cam_pipeline).to_list(100)

    return {
        "total_events": total,
        "anomalies_detected": anomalies,
        "normal_events": normal,
        "accuracy": 94,  # From Phase 1 evaluation
        "avg_confidence": avg_conf,
        "camera_stats": cam_stats,
    }


async def get_trend(hours: int = 24) -> list[dict]:
    """Get anomaly count per hour for the last N hours."""
    from datetime import timedelta

    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    pipeline = [
        {"$match": {"timestamp": {"$gte": cutoff}}},
        {
            "$group": {
                "_id": {
                    "$dateToString": {"format": "%Y-%m-%dT%H:00:00Z", "date": "$timestamp"}
                },
                "total": {"$sum": 1},
                "anomalies": {
                    "$sum": {"$cond": [{"$eq": ["$label", "Anomalous"]}, 1, 0]}
                },
            }
        },
        {"$sort": {"_id": 1}},
    ]
    return await col.aggregate(pipeline).to_list(500)
