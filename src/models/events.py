"""User event models."""
from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field
import uuid


class EventType(str, Enum):
    """Types of user events."""
    LOGIN = "login"
    LOGOUT = "logout"
    ACTION = "action"
    DATA_ACCESS = "data_access"
    FILE_DOWNLOAD = "file_download"
    FILE_UPLOAD = "file_upload"
    PASSWORD_CHANGE = "password_change"
    PERMISSION_CHANGE = "permission_change"


class Location(BaseModel):
    """Geolocation information."""
    country: str = "Unknown"
    city: str = "Unknown"
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class UserEvent(BaseModel):
    """User activity event."""
    event_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str
    timestamp: datetime = Field(default_factory=datetime.utcnow)
    event_type: EventType
    ip_address: str
    location: Location = Field(default_factory=Location)
    action: str
    resource: Optional[str] = None
    data_volume_bytes: int = 0
    user_agent: Optional[str] = None
    session_id: Optional[str] = None
    success: bool = True
    metadata: dict = Field(default_factory=dict)

    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }


class EventCreate(BaseModel):
    """Model for creating a new event."""
    user_id: str
    event_type: EventType
    ip_address: str
    action: str
    resource: Optional[str] = None
    data_volume_bytes: int = 0
    success: bool = True
    metadata: dict = Field(default_factory=dict)


class EventFilter(BaseModel):
    """Filter criteria for events."""
    user_id: Optional[str] = None
    event_type: Optional[EventType] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None
    ip_address: Optional[str] = None
    limit: int = 100
    offset: int = 0


class EventStats(BaseModel):
    """Statistics about events."""
    total_events: int
    events_by_type: dict[EventType, int]
    unique_users: int
    time_range: tuple[datetime, datetime]
