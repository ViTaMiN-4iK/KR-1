"""Webhooks API routes."""
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException

from ..models.alerts import WebhookConfig, WebhookCreate
from ..services.alerting import AlertingService
from ..api.dependencies import get_alerting_service

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.get("")
async def list_webhooks(
    alerting: AlertingService = Depends(get_alerting_service),
):
    """List all configured webhooks."""
    webhooks = alerting.get_webhooks()

    return {
        "webhooks": [w.model_dump(mode="json") for w in webhooks],
        "total": len(webhooks),
    }


@router.post("")
async def create_webhook(
    webhook_data: WebhookCreate,
    alerting: AlertingService = Depends(get_alerting_service),
):
    """Create a new webhook."""
    webhook = WebhookConfig(
        name=webhook_data.name,
        url=webhook_data.url,
        secret=webhook_data.secret,
        headers=webhook_data.headers,
        events=webhook_data.events,
    )

    alerting.add_webhook(webhook)

    return {
        "webhook_id": webhook.webhook_id,
        "status": "created",
        "webhook": webhook.model_dump(mode="json"),
    }


@router.get("/{webhook_id}")
async def get_webhook(
    webhook_id: str,
    alerting: AlertingService = Depends(get_alerting_service),
):
    """Get a specific webhook by ID."""
    webhook = alerting.get_webhook(webhook_id)
    if not webhook:
        raise HTTPException(status_code=404, detail=f"Webhook {webhook_id} not found")

    return webhook.model_dump(mode="json")


@router.delete("/{webhook_id}")
async def delete_webhook(
    webhook_id: str,
    alerting: AlertingService = Depends(get_alerting_service),
):
    """Delete a webhook."""
    success = alerting.remove_webhook(webhook_id)
    if not success:
        raise HTTPException(status_code=404, detail=f"Webhook {webhook_id} not found")

    return {
        "webhook_id": webhook_id,
        "status": "deleted",
    }


@router.put("/{webhook_id}/enable")
async def enable_webhook(
    webhook_id: str,
    alerting: AlertingService = Depends(get_alerting_service),
):
    """Enable a webhook."""
    webhook = alerting.get_webhook(webhook_id)
    if not webhook:
        raise HTTPException(status_code=404, detail=f"Webhook {webhook_id} not found")

    webhook.enabled = True
    alerting.add_webhook(webhook)

    return {
        "webhook_id": webhook_id,
        "status": "enabled",
    }


@router.put("/{webhook_id}/disable")
async def disable_webhook(
    webhook_id: str,
    alerting: AlertingService = Depends(get_alerting_service),
):
    """Disable a webhook."""
    webhook = alerting.get_webhook(webhook_id)
    if not webhook:
        raise HTTPException(status_code=404, detail=f"Webhook {webhook_id} not found")

    webhook.enabled = False
    alerting.add_webhook(webhook)

    return {
        "webhook_id": webhook_id,
        "status": "disabled",
    }


@router.post("/test")
async def test_webhook(
    webhook_data: WebhookCreate,
):
    """Test a webhook configuration (send test payload)."""
    import httpx
    from datetime import datetime

    test_payload = {
        "event": "test",
        "timestamp": datetime.utcnow().isoformat(),
        "data": {
            "test": True,
            "message": "This is a test webhook payload from UEBA system",
        },
    }

    headers = {"Content-Type": "application/json"}
    headers.update(webhook_data.headers)

    try:
        response = httpx.post(
            webhook_data.url,
            json=test_payload,
            headers=headers,
            timeout=10.0,
        )

        return {
            "status": "success" if response.status_code < 400 else "failed",
            "status_code": response.status_code,
            "response": response.text[:500] if response.text else None,
        }
    except Exception as e:
        raise HTTPException(
            status_code=400,
            detail=f"Failed to send test webhook: {str(e)}"
        )
