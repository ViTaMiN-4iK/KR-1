"""Events API routes."""
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks

from ...models.events import UserEvent, EventType, EventCreate, EventFilter
from ...models.alerts import Alert
from ...services.elasticsearch_client import ElasticsearchClient
from ...services.anomaly_detector import AnomalyDetector
from ...services.alerting import AlertingService
from ..dependencies import get_elasticsearch, get_anomaly_detector, get_alerting_service

router = APIRouter(prefix="/events", tags=["events"])


@router.get("")
async def list_events(
    user_id: Optional[str] = None,
    event_type: Optional[EventType] = None,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    ip_address: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    es: ElasticsearchClient = Depends(get_elasticsearch),
):
    """List events with optional filters."""
    events = es.search_events(
        user_id=user_id,
        event_type=event_type,
        start_time=start_time,
        end_time=end_time,
        ip_address=ip_address,
        limit=limit,
        offset=offset,
    )

    return {
        "events": [e.model_dump(mode="json") for e in events],
        "total": len(events),
        "filters": {
            "user_id": user_id,
            "event_type": event_type.value if event_type else None,
            "start_time": start_time.isoformat() if start_time else None,
            "end_time": end_time.isoformat() if end_time else None,
            "ip_address": ip_address,
        },
        "pagination": {
            "limit": limit,
            "offset": offset,
        },
    }


@router.get("/{event_id}")
async def get_event(
    event_id: str,
    es: ElasticsearchClient = Depends(get_elasticsearch),
):
    """Get a specific event by ID."""
    event = es.get_event(event_id)
    if not event:
        raise HTTPException(status_code=404, detail=f"Event {event_id} not found")

    return event.model_dump(mode="json")


@router.post("")
async def create_event(
    event_data: EventCreate,
    background_tasks: BackgroundTasks,
    es: ElasticsearchClient = Depends(get_elasticsearch),
    detector: AnomalyDetector = Depends(get_anomaly_detector),
    alerting: AlertingService = Depends(get_alerting_service),
):
    """Create a new event and analyze for anomalies."""
    # Create event object
    event = UserEvent(
        user_id=event_data.user_id,
        event_type=event_data.event_type,
        ip_address=event_data.ip_address,
        action=event_data.action,
        resource=event_data.resource,
        data_volume_bytes=event_data.data_volume_bytes,
        success=event_data.success,
        metadata=event_data.metadata,
    )

    # Index the event
    es.index_event(event)

    # Analyze for anomalies in background
    background_tasks.add_task(
        analyze_and_alert,
        event,
        detector,
        alerting,
        es,
    )

    return {
        "event_id": event.event_id,
        "status": "created",
        "message": "Event created and queued for analysis",
    }


async def analyze_and_alert(
    event: UserEvent,
    detector: AnomalyDetector,
    alerting: AlertingService,
    es: ElasticsearchClient,
):
    """Background task to analyze event and create alerts if needed."""
    try:
        # Get historical events for this user
        from datetime import timedelta
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(days=30)

        events = es.get_user_events(
            user_id=event.user_id,
            start_time=start_time,
            end_time=end_time,
            limit=1000,
        )

        if len(events) < 10:
            return  # Not enough data for analysis

        # Build profile
        profile = detector.build_profile(events)

        # Calculate risk score
        risk_score = detector.calculate_risk_score(event, profile)

        # Check if risk is above threshold
        from ...config import settings
        threshold = settings.anomaly_detection.thresholds.medium

        if risk_score >= threshold:
            # Identify anomaly types
            anomaly_types = detector._identify_anomaly_types(event, profile, risk_score)

            if anomaly_types:
                # Create alert
                alert = detector.create_alert(event, risk_score, anomaly_types)
                es.index_alert(alert)

                # Send notifications
                await alerting.send_alert(alert)
    except Exception as e:
        # Log error but don't fail
        import logging
        logging.getLogger(__name__).error(f"Error in analyze_and_alert: {e}")


@router.get("/stats/overview")
async def get_event_stats(
    es: ElasticsearchClient = Depends(get_elasticsearch),
):
    """Get overview statistics of events."""
    try:
        total_events = es.get_event_count()
        unique_users = len(es.get_unique_users())

        return {
            "total_events": total_events,
            "unique_users": unique_users,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
