"""
Stats route — GET /stats, GET /trend
"""

from fastapi import APIRouter, Query

from schemas.anomaly_schema import StatsResponse

router = APIRouter(tags=["Statistics"])


@router.get("/stats", response_model=StatsResponse)
async def get_stats():
    """Get dashboard summary statistics."""
    from app import db_get_stats
    return await db_get_stats()


@router.get("/trend")
async def get_trend(hours: int = Query(24, ge=1, le=720)):
    """Get anomaly trend (per-hour counts) for the last N hours."""
    from app import db_get_trend
    return await db_get_trend(hours)
