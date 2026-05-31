"""API dependencies."""
from typing import Optional

from fastapi import Depends, HTTPException, Header

from ..services.elasticsearch_client import ElasticsearchClient
from ..services.anomaly_detector import AnomalyDetector
from ..services.alerting import AlertingService


# Global instances (will be replaced with proper DI in main.py)
_es_client: Optional[ElasticsearchClient] = None
_anomaly_detector: Optional[AnomalyDetector] = None
_alerting_service: Optional[AlertingService] = None


def get_elasticsearch() -> ElasticsearchClient:
    """Get Elasticsearch client dependency."""
    if _es_client is None:
        raise HTTPException(status_code=503, detail="Elasticsearch not initialized")
    return _es_client


def get_anomaly_detector() -> AnomalyDetector:
    """Get anomaly detector dependency."""
    if _anomaly_detector is None:
        raise HTTPException(status_code=503, detail="Anomaly detector not initialized")
    return _anomaly_detector


def get_alerting_service() -> AlertingService:
    """Get alerting service dependency."""
    if _alerting_service is None:
        raise HTTPException(status_code=503, detail="Alerting service not initialized")
    return _alerting_service


def set_elasticsearch(client: ElasticsearchClient) -> None:
    """Set global Elasticsearch client."""
    global _es_client
    _es_client = client


def set_anomaly_detector(detector: AnomalyDetector) -> None:
    """Set global anomaly detector."""
    global _anomaly_detector
    _anomaly_detector = detector


def set_alerting_service(service: AlertingService) -> None:
    """Set global alerting service."""
    global _alerting_service
    _alerting_service = service
