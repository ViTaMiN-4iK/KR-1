"""Alert models."""
from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field
import uuid


class AlertSeverity(str, Enum):
    """Alert severity levels."""
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class AnomalyType(str, Enum):
    """Types of detected anomalies."""
    UNUSUAL_TIME = "unusual_time"
    UNUSUAL_LOCATION = "unusual_location"
    UNUSUAL_VOLUME = "unusual_volume"
    UNUSUAL_BEHAVIOR = "unusual_behavior"
    RAPID_ACTION = "rapid_action"
    MASS_DOWNLOAD = "mass_download"
    OFF_HOURS_ACCESS = "off_hours_access"
    MULTIPLE_FAILED_LOGINS = "multiple_failed_logins"
    NEW_LOCATION = "new_location"


class Alert(BaseModel):
    """Security alert."""
    alert_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    severity: AlertSeverity
    anomaly_type: AnomalyType
    risk_score: float = Field(ge=0.0, le=1.0)
    description: str
    details: dict = Field(default_factory=dict)
    acknowledged: bool = False
    acknowledged_by: Optional[str] = None
    acknowledged_at: Optional[datetime] = None
    related_event_ids: list[str] = Field(default_factory=list)

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class AlertCreate(BaseModel):
    """Model for creating a new alert."""
    user_id: str
    severity: AlertSeverity
    anomaly_type: AnomalyType
    risk_score: float
    description: str
    details: dict = Field(default_factory=dict)
    related_event_ids: list[str] = Field(default_factory=list)


class AlertFilter(BaseModel):
    """Filter criteria for alerts."""
    user_id: Optional[str] = None
    severity: Optional[AlertSeverity] = None
    anomaly_type: Optional[AnomalyType] = None
    acknowledged: Optional[bool] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    min_risk_score: Optional[float] = None
    limit: int = 100
    offset: int = 0


class AlertAcknowledge(BaseModel):
    """Model for acknowledging an alert."""
    acknowledged_by: str


class WebhookConfig(BaseModel):
    """Webhook configuration."""
    webhook_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str
    url: str
    enabled: bool = True
    secret: Optional[str] = None
    headers: dict[str, str] = Field(default_factory=dict)
    events: list[str] = Field(default_factory=lambda: ["anomaly_detected"])
    created_at: datetime = Field(default_factory=datetime.utcnow)


class WebhookCreate(BaseModel):
    """Model for creating a webhook."""
    name: str
    url: str
    secret: Optional[str] = None
    headers: dict[str, str] = Field(default_factory=dict)
    events: list[str] = Field(default_factory=lambda: ["anomaly_detected"])


class WebhookPayload(BaseModel):
    """Payload sent to webhook."""
    event: str
    timestamp: datetime
    data: dict

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
