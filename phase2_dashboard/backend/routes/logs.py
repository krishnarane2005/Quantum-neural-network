"""
Logs route — GET /logs
"""

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Query

from schemas.anomaly_schema import LogsResponse

router = APIRouter(tags=["Logs"])


@router.get("/logs", response_model=LogsResponse)
async def get_logs(
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    camera_id: Optional[str] = None,
    label: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
):
    """Retrieve paginated anomaly event logs with optional filters."""
    from app import db_get_logs

    skip = (page - 1) * limit
    logs = await db_get_logs(
        skip=skip,
        limit=limit,
        camera_id=camera_id,
        label=label,
        start_date=start_date,
        end_date=end_date,
    )

    return LogsResponse(logs=logs, total=len(logs), page=page, limit=limit)
