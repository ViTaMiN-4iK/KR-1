"""Users API routes."""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException

from ..models.events import UserEvent
from ..services.elasticsearch_client import ElasticsearchClient
from ..services.anomaly_detector import AnomalyDetector
from ..api.dependencies import get_elasticsearch, get_anomaly_detector

router = APIRouter(prefix="/users", tags=["users"])


@router.get("")
async def list_users(
    es: ElasticsearchClient = Depends(get_elasticsearch),
):
    """List all unique users in the system."""
    try:
        user_ids = es.get_unique_users()
        return {
            "users": user_ids,
            "total": len(user_ids),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{user_id}")
async def get_user(
    user_id: str,
    es: ElasticsearchClient = Depends(get_elasticsearch),
):
    """Get user details."""
    events = es.get_user_events(user_id, limit=1)
    if not events:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")

    total_events = len(es.get_user_events(user_id, limit=10000))

    return {
        "user_id": user_id,
        "total_events": total_events,
        "recent_events_count": len(events),
    }


@router.get("/{user_id}/profile")
async def get_user_profile(
    user_id: str,
    days: int = 30,
    es: ElasticsearchClient = Depends(get_elasticsearch),
    detector: AnomalyDetector = Depends(get_anomaly_detector),
):
    """Get user behavior profile."""
    from datetime import datetime, timedelta

    end_time = datetime.utcnow()
    start_time = end_time - timedelta(days=days)

    events = es.get_user_events(
        user_id=user_id,
        start_time=start_time,
        end_time=end_time,
        limit=10000,
    )

    if not events:
        raise HTTPException(
            status_code=404,
            detail=f"No events found for user {user_id}"
        )

    profile = detector.build_profile(events)

    return {
        "user_id": user_id,
        "profile": profile,
        "events_analyzed": len(events),
        "time_range": {
            "start": start_time.isoformat(),
            "end": end_time.isoformat(),
        },
    }


@router.get("/{user_id}/events")
async def get_user_events(
    user_id: str,
    limit: int = 100,
    offset: int = 0,
    es: ElasticsearchClient = Depends(get_elasticsearch),
):
    """Get user's events."""
    events = es.get_user_events(user_id, limit=limit)

    return {
        "events": [e.model_dump(mode="json") for e in events],
        "total": len(events),
        "limit": limit,
        "offset": offset,
    }
