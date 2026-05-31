"""Configuration management."""
from pathlib import Path
from typing import Optional
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings
import yaml


class ElasticsearchConfig(BaseModel):
    """Elasticsearch configuration."""
    hosts: list[str] = ["http://localhost:9200"]
    index_prefix: str = "ueba"
    username: Optional[str] = None
    password: Optional[str] = None
    timeout: int = 30


class AppConfig(BaseModel):
    """Application configuration."""
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False
    title: str = "UEBA System"
    version: str = "1.0.0"


class IsolationForestConfig(BaseModel):
    """Isolation Forest configuration."""
    contamination: float = 0.1
    n_estimators: int = 100
    max_samples: str = "auto"
    random_state: int = 42


class ThresholdsConfig(BaseModel):
    """Alert threshold configuration."""
    low: float = 0.3
    medium: float = 0.5
    high: float = 0.7
    critical: float = 0.9


class AnomalyDetectionConfig(BaseModel):
    """Anomaly detection configuration."""
    isolation_forest: IsolationForestConfig = Field(default_factory=IsolationForestConfig)
    thresholds: ThresholdsConfig = Field(default_factory=ThresholdsConfig)
    profile_window_days: int = 30
    min_events_for_profile: int = 50


class TelegramConfig(BaseModel):
    """Telegram configuration."""
    enabled: bool = False
    bot_token: Optional[str] = None
    chat_id: Optional[str] = None


class SlackConfig(BaseModel):
    """Slack configuration."""
    enabled: bool = False
    webhook_url: Optional[str] = None


class DataGeneratorConfig(BaseModel):
    """Data generator configuration."""
    num_users: int = 50
    events_per_day: int = 1000
    anomaly_ratio: float = 0.05
    start_date: str = "2026-01-01"
    end_date: str = "2026-05-31"


class AlertingConfig(BaseModel):
    """Alerting configuration."""
    telegram: TelegramConfig = Field(default_factory=TelegramConfig)
    slack: SlackConfig = Field(default_factory=SlackConfig)
    webhooks: list[dict] = []


class Settings(BaseSettings):
    """Application settings."""
    elasticsearch: ElasticsearchConfig = Field(default_factory=ElasticsearchConfig)
    app: AppConfig = Field(default_factory=AppConfig)
    anomaly_detection: AnomalyDetectionConfig = Field(default_factory=AnomalyDetectionConfig)
    alerting: AlertingConfig = Field(default_factory=AlertingConfig)
    data_generator: DataGeneratorConfig = Field(default_factory=DataGeneratorConfig)


def load_config(config_path: str = "config.yaml") -> Settings:
    """Load configuration from YAML file."""
    path = Path(config_path)
    if path.exists():
        with open(path) as f:
            data = yaml.safe_load(f)
        return Settings(**data)
    return Settings()


# Global settings instance
settings = load_config()
