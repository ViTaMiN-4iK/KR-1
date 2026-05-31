"""UEBA System - Main FastAPI Application."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .api.routes import users_router, events_router, alerts_router, webhooks_router
from .api.dependencies import (
    set_elasticsearch,
    set_anomaly_detector,
    set_alerting_service,
)
from .services.elasticsearch_client import ElasticsearchClient
from .services.anomaly_detector import AnomalyDetector
from .services.alerting import AlertingService
from .services.data_generator import DataGenerator

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager."""
    # Startup
    logger.info("Starting UEBA System...")

    # Initialize Elasticsearch client
    es_client = ElasticsearchClient()
    try:
        es_client.ensure_indices()
        set_elasticsearch(es_client)
        logger.info("Elasticsearch client initialized")
    except Exception as e:
        logger.warning(f"Elasticsearch not available: {e}. Running in demo mode.")

    # Initialize anomaly detector
    detector = AnomalyDetector()
    set_anomaly_detector(detector)
    logger.info("Anomaly detector initialized")

    # Initialize alerting service
    alerting_service = AlertingService()
    set_alerting_service(alerting_service)
    logger.info("Alerting service initialized")

    yield

    # Shutdown
    logger.info("Shutting down UEBA System...")
    if es_client:
        es_client.close()


# Create FastAPI application
app = FastAPI(
    title=settings.app.title,
    version=settings.app.version,
    description="User and Entity Behavior Analytics (UEBA) System for detecting anomalies in user behavior",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(users_router, prefix="/api/v1")
app.include_router(events_router, prefix="/api/v1")
app.include_router(alerts_router, prefix="/api/v1")
app.include_router(webhooks_router, prefix="/api/v1")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "name": "UEBA System",
        "version": settings.app.version,
        "description": "User and Entity Behavior Analytics",
    }


@app.get("/api/v1/health")
async def health_check():
    """Health check endpoint."""
    health = {"status": "healthy", "version": settings.app.version}

    # Check Elasticsearch
    try:
        es_client = ElasticsearchClient()
        es_health = es_client.health_check()
        health["elasticsearch"] = {
            "status": es_health.get("status", "unknown"),
            "cluster_name": es_health.get("cluster_name", "unknown"),
        }
        es_client.close()
    except Exception as e:
        health["elasticsearch"] = {"status": "unavailable", "error": str(e)}

    return health


@app.get("/api/v1/stats")
async def get_stats():
    """Get system statistics."""
    try:
        es_client = ElasticsearchClient()
        total_events = es_client.get_event_count()
        unique_users = len(es_client.get_unique_users())
        es_client.close()
    except Exception:
        total_events = 0
        unique_users = 0

    return {
        "total_events": total_events,
        "unique_users": unique_users,
        "version": settings.app.version,
    }


@app.post("/api/v1/demo/generate")
async def generate_demo_data(num_events: int = 1000):
    """Generate demo data for testing.

    This endpoint generates synthetic events and indexes them in Elasticsearch.
    """
    try:
        from datetime import datetime, timedelta

        es_client = ElasticsearchClient()

        # Initialize data generator
        generator = DataGenerator(
            num_users=20,
            events_per_day=num_events,
            anomaly_ratio=0.1,
            seed=42,
        )

        # Generate events
        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=7)
        events = generator.generate_batch(start_date, end_date)

        # Index events
        result = es_client.index_events_bulk(events)

        es_client.close()

        return {
            "status": "success",
            "generated_events": len(events),
            "indexed_events": result.get("indexed", 0),
            "errors": len(result.get("errors", [])),
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e),
        }


@app.post("/api/v1/demo/detect")
async def run_detection():
    """Run anomaly detection on existing events."""
    from datetime import datetime, timedelta

    try:
        es_client = ElasticsearchClient()
        detector = AnomalyDetector()
        alerting = AlertingService()

        # Get events from last 24 hours
        end_time = datetime.utcnow()
        start_time = end_time - timedelta(hours=24)

        events = es_client.get_events_by_time_range(start_time, end_time, limit=10000)

        if len(events) < 10:
            return {
                "status": "error",
                "message": "Not enough events for analysis. Please generate demo data first.",
            }

        # Get unique users
        users = list(set(e.user_id for e in events))

        # Build profiles for each user
        profiles = {}
        for user_id in users:
            user_events = [e for e in events if e.user_id == user_id]
            profiles[user_id] = detector.build_profile(user_events)

        # Detect anomalies
        anomalies = detector.detect_anomalies(events, profiles)

        # Create alerts for high-risk events
        alerts_created = 0
        for event, risk_score, anomaly_types in anomalies:
            threshold = settings.anomaly_detection.thresholds.medium
            if risk_score >= threshold and anomaly_types:
                alert = detector.create_alert(event, risk_score, anomaly_types)
                es_client.index_alert(alert)
                alerting.send_alert_sync(alert)
                alerts_created += 1

        es_client.close()

        return {
            "status": "success",
            "events_analyzed": len(events),
            "anomalies_detected": len([a for a in anomalies if a[1] >= 0.3]),
            "alerts_created": alerts_created,
        }
    except Exception as e:
        return {
            "status": "error",
            "message": str(e),
        }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.main:app",
        host=settings.app.host,
        port=settings.app.port,
        reload=settings.app.debug,
    )
