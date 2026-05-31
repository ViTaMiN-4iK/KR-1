"""Alerts API routes."""
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

from ..models.alerts import Alert, AlertSeverity, AlertFilter, AlertAcknowledge
from ..services.elasticsearch_client import ElasticsearchClient
from ..api.dependencies import get_elasticsearch

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("")
async def list_alerts(
    user_id: Optional[str] = None,
    severity: Optional[AlertSeverity] = None,
    acknowledged: Optional[bool] = None,
    start_time: Optional[datetime] = None,
    end_time: Optional[datetime] = None,
    min_risk_score: Optional[float] = None,
    limit: int = 100,
    offset: int = 0,
    es: ElasticsearchClient = Depends(get_elasticsearch),
):
    """List alerts with optional filters."""
    alerts = es.search_alerts(
        user_id=user_id,
        severity=severity.value if severity else None,
        acknowledged=acknowledged,
        start_time=start_time,
        end_time=end_time,
        min_risk_score=min_risk_score,
        limit=limit,
        offset=offset,
    )

    return {
        "alerts": [a.model_dump(mode="json") for a in alerts],
        "total": len(alerts),
        "filters": {
            "user_id": user_id,
            "severity": severity.value if severity else None,
            "acknowledged": acknowledged,
            "start_time": start_time.isoformat() if start_time else None,
            "end_time": end_time.isoformat() if end_time else None,
            "min_risk_score": min_risk_score,
        },
        "pagination": {
            "limit": limit,
            "offset": offset,
        },
    }


@router.get("/{alert_id}")
async def get_alert(
    alert_id: str,
    es: ElasticsearchClient = Depends(get_elasticsearch),
):
    """Get a specific alert by ID."""
    alert = es.get_alert(alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail=f"Alert {alert_id} not found")

    return alert.model_dump(mode="json")


@router.put("/{alert_id}/acknowledge")
async def acknowledge_alert(
    alert_id: str,
    ack: AlertAcknowledge,
    es: ElasticsearchClient = Depends(get_elasticsearch),
):
    """Acknowledge an alert."""
    alert = es.get_alert(alert_id)
    if not alert:
        raise HTTPException(status_code=404, detail=f"Alert {alert_id} not found")

    if alert.acknowledged:
        raise HTTPException(
            status_code=400,
            detail="Alert is already acknowledged"
        )

    success = es.update_alert(alert_id, {
        "acknowledged": True,
        "acknowledged_by": ack.acknowledged_by,
        "acknowledged_at": datetime.utcnow().isoformat(),
    })

    if not success:
        raise HTTPException(status_code=500, detail="Failed to acknowledge alert")

    return {
        "alert_id": alert_id,
        "status": "acknowledged",
        "acknowledged_by": ack.acknowledged_by,
        "acknowledged_at": datetime.utcnow().isoformat(),
    }


@router.get("/stats/summary")
async def get_alert_summary(
    es: ElasticsearchClient = Depends(get_elasticsearch),
):
    """Get summary statistics of alerts."""
    # Get all alerts for summary
    all_alerts = es.search_alerts(limit=10000)

    # Count by severity
    by_severity = {
        "critical": 0,
        "high": 0,
        "medium": 0,
        "low": 0,
    }

    acknowledged_count = 0

    for alert in all_alerts:
        by_severity[alert.severity.value] = by_severity.get(alert.severity.value, 0) + 1
        if alert.acknowledged:
            acknowledged_count += 1

    return {
        "total_alerts": len(all_alerts),
        "by_severity": by_severity,
        "acknowledged": acknowledged_count,
        "unacknowledged": len(all_alerts) - acknowledged_count,
    }
