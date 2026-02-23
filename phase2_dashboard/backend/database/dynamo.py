"""
DynamoDB adapter — PRIMARY database for QNN Traffic Dashboard.

Uses boto3 to interact with AWS DynamoDB.

Table: qnn_anomaly_logs
  Partition key: camera_id (S)
  Sort key: timestamp (S) — ISO-8601 string

GSI: timestamp-index
  Partition key: date_partition (S) — YYYY-MM-DD
  Sort key: timestamp (S)
  → Enables efficient time-range queries across all cameras
"""

from datetime import datetime, timezone, timedelta
from typing import Optional
from collections import defaultdict
import uuid

import boto3
from boto3.dynamodb.conditions import Key, Attr
from botocore.exceptions import ClientError
from decimal import Decimal

from config import settings

_table = None
_dynamodb = None
_client = None


def connect_dynamo():
    """Initialize DynamoDB resource and create table + GSI if needed."""
    global _table, _dynamodb, _client

    kwargs = {"region_name": settings.AWS_REGION}
    if settings.DYNAMO_ENDPOINT:
        kwargs["endpoint_url"] = settings.DYNAMO_ENDPOINT
    if settings.AWS_ACCESS_KEY:
        kwargs["aws_access_key_id"] = settings.AWS_ACCESS_KEY
        kwargs["aws_secret_access_key"] = settings.AWS_SECRET_KEY

    _dynamodb = boto3.resource("dynamodb", **kwargs)
    _client = boto3.client("dynamodb", **kwargs)

    # Check if table exists
    try:
        _table = _dynamodb.Table(settings.DYNAMO_TABLE)
        _table.load()
        print(f"[DynamoDB] Connected to table: {settings.DYNAMO_TABLE}")
    except ClientError as e:
        if e.response["Error"]["Code"] == "ResourceNotFoundException":
            print(f"[DynamoDB] Creating table: {settings.DYNAMO_TABLE}")
            _table = _dynamodb.create_table(
                TableName=settings.DYNAMO_TABLE,
                KeySchema=[
                    {"AttributeName": "camera_id", "KeyType": "HASH"},
                    {"AttributeName": "timestamp", "KeyType": "RANGE"},
                ],
                AttributeDefinitions=[
                    {"AttributeName": "camera_id", "AttributeType": "S"},
                    {"AttributeName": "timestamp", "AttributeType": "S"},
                    {"AttributeName": "date_partition", "AttributeType": "S"},
                ],
                GlobalSecondaryIndexes=[
                    {
                        "IndexName": "timestamp-index",
                        "KeySchema": [
                            {"AttributeName": "date_partition", "KeyType": "HASH"},
                            {"AttributeName": "timestamp", "KeyType": "RANGE"},
                        ],
                        "Projection": {"ProjectionType": "ALL"},
                        "ProvisionedThroughput": {
                            "ReadCapacityUnits": 5,
                            "WriteCapacityUnits": 5,
                        },
                    }
                ],
                # PROVISIONED mode → stays within AWS Free Tier
                # Free Tier: 25 RCU + 25 WCU + 25 GB storage (always free)
                # Table: 5 RCU + 5 WCU, GSI: 5 RCU + 5 WCU = 10+10 total (under 25 limit)
                BillingMode="PROVISIONED",
                ProvisionedThroughput={
                    "ReadCapacityUnits": 5,
                    "WriteCapacityUnits": 5,
                },
            )
            _table.wait_until_exists()
            print(f"[DynamoDB] Table created with GSI: {settings.DYNAMO_TABLE}")
        else:
            raise


def _to_decimal(val):
    """Convert float → Decimal (DynamoDB doesn't accept float)."""
    if isinstance(val, float):
        return Decimal(str(round(val, 6)))
    return val


def _from_decimal(item: dict) -> dict:
    """Convert all Decimal values back to float for JSON serialization."""
    return {k: (float(v) if isinstance(v, Decimal) else v) for k, v in item.items()}


# ──────────────────────────────────────────────
# INSERT
# ──────────────────────────────────────────────

def insert_log(log: dict) -> str:
    """Insert an anomaly event into DynamoDB."""
    now = datetime.now(timezone.utc)

    log.setdefault("timestamp", now.isoformat())
    if isinstance(log["timestamp"], datetime):
        log["timestamp"] = log["timestamp"].isoformat()

    log.setdefault("camera_id", "cam_default")
    log.setdefault("model_version", settings.APP_VERSION)
    log["log_id"] = str(uuid.uuid4())

    # Add date_partition for GSI (YYYY-MM-DD)
    ts = log["timestamp"]
    log["date_partition"] = ts[:10]  # "2026-02-12"

    # Convert floats to Decimal
    item = {k: _to_decimal(v) for k, v in log.items()}
    _table.put_item(Item=item)
    return log["log_id"]


# ──────────────────────────────────────────────
# QUERY LOGS
# ──────────────────────────────────────────────

def get_logs(
    limit: int = 50,
    camera_id: Optional[str] = None,
    label: Optional[str] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> list[dict]:
    """
    Fetch anomaly logs.

    If camera_id provided → query by partition key (fast).
    Otherwise → query GSI on date_partition (recent first).
    """
    if camera_id:
        # Direct query on main table
        kce = Key("camera_id").eq(camera_id)
        if start_date:
            kce &= Key("timestamp").gte(start_date)
        if end_date:
            kce &= Key("timestamp").lte(end_date)

        kwargs = {
            "KeyConditionExpression": kce,
            "ScanIndexForward": False,
            "Limit": limit,
        }
        if label:
            kwargs["FilterExpression"] = Attr("label").eq(label)

        resp = _table.query(**kwargs)
        return [_from_decimal(i) for i in resp.get("Items", [])]
    else:
        # Use GSI: query recent days
        today = datetime.now(timezone.utc).date()
        dates_to_query = [today - timedelta(days=d) for d in range(7)]

        all_items = []
        for dt in dates_to_query:
            kwargs = {
                "IndexName": "timestamp-index",
                "KeyConditionExpression": Key("date_partition").eq(dt.isoformat()),
                "ScanIndexForward": False,
            }
            if label:
                kwargs["FilterExpression"] = Attr("label").eq(label)

            resp = _table.query(**kwargs)
            all_items.extend(resp.get("Items", []))

            if len(all_items) >= limit:
                break

        all_items.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        return [_from_decimal(i) for i in all_items[:limit]]


# ──────────────────────────────────────────────
# STATS
# ──────────────────────────────────────────────

def get_stats() -> dict:
    """Aggregate dashboard statistics."""
    items = _scan_all()

    total = len(items)
    anomalies = sum(1 for i in items if i.get("label") == "Anomalous")
    normal = total - anomalies
    confs = [float(i["confidence"]) for i in items if "confidence" in i]
    avg_conf = round(sum(confs) / len(confs), 2) if confs else 0

    # Camera-wise breakdown
    camera_map = defaultdict(lambda: {"count": 0, "anomalies": 0})
    for item in items:
        cam = item.get("camera_id", "unknown")
        camera_map[cam]["count"] += 1
        if item.get("label") == "Anomalous":
            camera_map[cam]["anomalies"] += 1

    camera_stats = [
        {"_id": cam, "count": data["count"], "anomalies": data["anomalies"]}
        for cam, data in sorted(camera_map.items(), key=lambda x: -x[1]["count"])
    ]

    return {
        "total_events": total,
        "anomalies_detected": anomalies,
        "normal_events": normal,
        "accuracy": 94,
        "avg_confidence": avg_conf,
        "camera_stats": camera_stats,
    }


# ──────────────────────────────────────────────
# TREND (hourly aggregation)
# ──────────────────────────────────────────────

def get_trend(hours: int = 24) -> list[dict]:
    """Anomaly count per hour for the last N hours via GSI."""
    cutoff = datetime.now(timezone.utc) - timedelta(hours=hours)
    cutoff_iso = cutoff.isoformat()

    dates = set()
    for h in range(hours + 1):
        dt = (cutoff + timedelta(hours=h)).date()
        dates.add(dt.isoformat())

    all_items = []
    for date_str in dates:
        try:
            resp = _table.query(
                IndexName="timestamp-index",
                KeyConditionExpression=(
                    Key("date_partition").eq(date_str)
                    & Key("timestamp").gte(cutoff_iso)
                ),
            )
            all_items.extend(resp.get("Items", []))
        except Exception:
            pass

    hourly = defaultdict(lambda: {"total": 0, "anomalies": 0})
    for item in all_items:
        ts = item.get("timestamp", "")
        hour_key = ts[:13] + ":00:00Z"
        hourly[hour_key]["total"] += 1
        if item.get("label") == "Anomalous":
            hourly[hour_key]["anomalies"] += 1

    return [
        {"_id": hour, "hour": hour, "total": data["total"], "anomalies": data["anomalies"]}
        for hour, data in sorted(hourly.items())
    ]


# ──────────────────────────────────────────────
# HELPERS
# ──────────────────────────────────────────────

def _scan_all() -> list[dict]:
    """Full table scan with pagination (handles >1MB responses)."""
    items = []
    kwargs = {}
    while True:
        resp = _table.scan(**kwargs)
        for item in resp.get("Items", []):
            items.append(_from_decimal(item))
        if "LastEvaluatedKey" not in resp:
            break
        kwargs["ExclusiveStartKey"] = resp["LastEvaluatedKey"]
    return items
