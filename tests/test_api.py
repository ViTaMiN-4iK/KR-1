"""Tests for API endpoints."""
import pytest
from fastapi.testclient import TestClient
from unittest.mock import MagicMock, patch

from src.main import app


@pytest.fixture
def client():
    """Create test client."""
    return TestClient(app)


class TestRootEndpoints:
    """Test root API endpoints."""

    def test_root(self, client):
        """Test root endpoint."""
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert "name" in data
        assert "version" in data

    def test_health_check(self, client):
        """Test health check endpoint."""
        response = client.get("/api/v1/health")
        assert response.status_code == 200
        data = response.json()
        assert "status" in data
        assert "version" in data


class TestEventModels:
    """Test event models."""

    def test_user_event_creation(self):
        """Test creating a user event."""
        from src.models.events import UserEvent, EventType, Location

        event = UserEvent(
            user_id="test_user",
            event_type=EventType.LOGIN,
            ip_address="192.168.1.1",
            action="login",
        )

        assert event.user_id == "test_user"
        assert event.event_type == EventType.LOGIN
        assert event.ip_address == "192.168.1.1"

    def test_user_event_serialization(self):
        """Test event serialization to JSON."""
        from src.models.events import UserEvent, EventType

        event = UserEvent(
            user_id="test_user",
            event_type=EventType.LOGIN,
            ip_address="192.168.1.1",
            action="login",
        )

        json_data = event.model_dump(mode="json")
        assert json_data["user_id"] == "test_user"
        assert "timestamp" in json_data

    def test_event_type_enum(self):
        """Test event type enum values."""
        from src.models.events import EventType

        assert EventType.LOGIN.value == "login"
        assert EventType.LOGOUT.value == "logout"
        assert EventType.ACTION.value == "action"
        assert EventType.DATA_ACCESS.value == "data_access"


class TestAlertModels:
    """Test alert models."""

    def test_alert_creation(self):
        """Test creating an alert."""
        from src.models.alerts import Alert, AlertSeverity, AnomalyType

        alert = Alert(
            user_id="test_user",
            severity=AlertSeverity.HIGH,
            anomaly_type=AnomalyType.UNUSUAL_TIME,
            risk_score=0.75,
            description="Test alert",
        )

        assert alert.user_id == "test_user"
        assert alert.severity == AlertSeverity.HIGH
        assert alert.risk_score == 0.75

    def test_alert_severity_enum(self):
        """Test alert severity enum values."""
        from src.models.alerts import AlertSeverity

        assert AlertSeverity.LOW.value == "low"
        assert AlertSeverity.MEDIUM.value == "medium"
        assert AlertSeverity.HIGH.value == "high"
        assert AlertSeverity.CRITICAL.value == "critical"

    def test_webhook_config(self):
        """Test webhook configuration."""
        from src.models.alerts import WebhookConfig

        webhook = WebhookConfig(
            name="Test Webhook",
            url="https://example.com/webhook",
        )

        assert webhook.name == "Test Webhook"
        assert webhook.enabled is True
        assert "anomaly_detected" in webhook.events


class TestAlertingService:
    """Test alerting service."""

    def test_severity_emoji(self):
        """Test severity emoji mapping."""
        from src.services.alerting import AlertingService
        from src.models.alerts import AlertSeverity

        service = AlertingService()

        emoji = service._get_severity_emoji(AlertSeverity.LOW)
        assert emoji == "\U0001F7E2"

        emoji = service._get_severity_emoji(AlertSeverity.CRITICAL)
        assert emoji == "\U0001F534"

    def test_severity_color(self):
        """Test severity color mapping."""
        from src.services.alerting import AlertingService
        from src.models.alerts import AlertSeverity

        service = AlertingService()

        color = service._get_severity_color(AlertSeverity.LOW)
        assert color == "#36a64f"

        color = service._get_severity_color(AlertSeverity.CRITICAL)
        assert color == "#ff0000"

    def test_webhook_management(self):
        """Test webhook add/remove."""
        from src.services.alerting import AlertingService
        from src.models.alerts import WebhookConfig

        service = AlertingService()

        webhook = WebhookConfig(
            name="Test",
            url="https://example.com",
        )

        service.add_webhook(webhook)
        assert service.get_webhook(webhook.webhook_id) is not None

        success = service.remove_webhook(webhook.webhook_id)
        assert success is True
        assert service.get_webhook(webhook.webhook_id) is None

    def test_remove_nonexistent_webhook(self):
        """Test removing non-existent webhook."""
        from src.services.alerting import AlertingService

        service = AlertingService()
        success = service.remove_webhook("nonexistent")
        assert success is False


class TestConfig:
    """Test configuration."""

    def test_default_settings(self):
        """Test default settings are loaded."""
        from src.config import settings

        assert settings.app.port == 8000
        assert settings.app.host == "0.0.0.0"
        assert settings.elasticsearch.hosts == ["http://localhost:9200"]

    def test_anomaly_thresholds(self):
        """Test anomaly detection thresholds."""
        from src.config import settings

        thresholds = settings.anomaly_detection.thresholds
        assert thresholds.low < thresholds.medium
        assert thresholds.medium < thresholds.high
        assert thresholds.high < thresholds.critical
