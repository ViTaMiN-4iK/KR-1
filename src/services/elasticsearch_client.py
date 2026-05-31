"""Elasticsearch client for UEBA system."""
import logging
from datetime import datetime
from typing import Optional, Any

from elasticsearch import Elasticsearch, NotFoundError

from ..models.events import UserEvent, EventType
from ..models.alerts import Alert
from ..config import settings

logger = logging.getLogger(__name__)


class ElasticsearchClient:
    """Client for interacting with Elasticsearch."""

    def __init__(self, hosts: Optional[list[str]] = None):
        """Initialize Elasticsearch client.

        Args:
            hosts: List of Elasticsearch host URLs
        """
        if hosts is None:
            hosts = settings.elasticsearch.hosts

        self.client = Elasticsearch(hosts=hosts)
        self.index_prefix = settings.elasticsearch.index_prefix
        self._events_index = f"{self.index_prefix}_events"
        self._alerts_index = f"{self.index_prefix}_alerts"

    def ensure_indices(self) -> None:
        """Create indices with proper mappings if they don't exist."""
        # Events index mapping
        events_mapping = {
            "mappings": {
                "properties": {
                    "event_id": {"type": "keyword"},
                    "user_id": {"type": "keyword"},
                    "timestamp": {"type": "date"},
                    "event_type": {"type": "keyword"},
                    "ip_address": {"type": "keyword"},
                    "location": {
                        "properties": {
                            "country": {"type": "keyword"},
                            "city": {"type": "keyword"},
                            "latitude": {"type": "float"},
                            "longitude": {"type": "float"},
                        }
                    },
                    "action": {"type": "keyword"},
                    "resource": {"type": "keyword"},
                    "data_volume_bytes": {"type": "long"},
                    "user_agent": {"type": "text"},
                    "session_id": {"type": "keyword"},
                    "success": {"type": "boolean"},
                    "metadata": {"type": "object", "enabled": True},
                }
            },
            "settings": {
                "number_of_shards": 1,
                "number_of_replicas": 0,
            }
        }

        # Alerts index mapping
        alerts_mapping = {
            "mappings": {
                "properties": {
                    "alert_id": {"type": "keyword"},
                    "user_id": {"type": "keyword"},
                    "timestamp": {"type": "date"},
                    "severity": {"type": "keyword"},
                    "anomaly_type": {"type": "keyword"},
                    "risk_score": {"type": "float"},
                    "description": {"type": "text"},
                    "details": {"type": "object", "enabled": True},
                    "acknowledged": {"type": "boolean"},
                    "acknowledged_by": {"type": "keyword"},
                    "acknowledged_at": {"type": "date"},
                    "related_event_ids": {"type": "keyword"},
                }
            },
            "settings": {
                "number_of_shards": 1,
                "number_of_replicas": 0,
            }
        }

        # Create indices
        if not self.client.indices.exists(index=self._events_index):
            self.client.indices.create(index=self._events_index, body=events_mapping)
            logger.info(f"Created index: {self._events_index}")

        if not self.client.indices.exists(index=self._alerts_index):
            self.client.indices.create(index=self._alerts_index, body=alerts_mapping)
            logger.info(f"Created index: {self._alerts_index}")

    def index_event(self, event: UserEvent) -> str:
        """Index a user event.

        Args:
            event: UserEvent to index

        Returns:
            Document ID
        """
        doc = event.model_dump(mode="json")
        result = self.client.index(
            index=self._events_index,
            id=event.event_id,
            document=doc,
        )
        return result["_id"]

    def index_events_bulk(self, events: list[UserEvent]) -> dict[str, Any]:
        """Index multiple events in bulk.

        Args:
            events: List of UserEvent instances

        Returns:
            Bulk operation results
        """
        if not events:
            return {"indexed": 0, "errors": []}

        operations = []
        for event in events:
            operations.append({"index": {"_index": self._events_index, "_id": event.event_id}})
            operations.append(event.model_dump(mode="json"))

        result = self.client.bulk(operations=operations, refresh=True)

        errors = []
        indexed = 0
        for item in result.get("items", []):
            if "error" in item.get("index", {}):
                errors.append(item["index"]["error"])
            else:
                indexed += 1

        return {"indexed": indexed, "errors": errors}

    def get_event(self, event_id: str) -> Optional[UserEvent]:
        """Get an event by ID.

        Args:
            event_id: Event ID

        Returns:
            UserEvent or None if not found
        """
        try:
            result = self.client.get(index=self._events_index, id=event_id)
            return UserEvent(**result["_source"])
        except NotFoundError:
            return None

    def search_events(
        self,
        user_id: Optional[str] = None,
        event_type: Optional[EventType] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        ip_address: Optional[str] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[UserEvent]:
        """Search events with filters.

        Args:
            user_id: Filter by user ID
            event_type: Filter by event type
            start_time: Filter events after this time
            end_time: Filter events before this time
            ip_address: Filter by IP address
            limit: Maximum number of results
            offset: Offset for pagination

        Returns:
            List of matching events
        """
        must_clauses = []

        if user_id:
            must_clauses.append({"term": {"user_id": user_id}})

        if event_type:
            must_clauses.append({"term": {"event_type": event_type.value}})

        if ip_address:
            must_clauses.append({"term": {"ip_address": ip_address}})

        if start_time or end_time:
            range_query = {"timestamp": {}}
            if start_time:
                range_query["timestamp"]["gte"] = start_time.isoformat()
            if end_time:
                range_query["timestamp"]["lte"] = end_time.isoformat()
            must_clauses.append({"range": range_query})

        query = {"match_all": {}} if not must_clauses else {"bool": {"must": must_clauses}}

        result = self.client.search(
            index=self._events_index,
            query=query,
            size=limit,
            from_=offset,
            sort=[{"timestamp": {"order": "desc"}}],
        )

        return [UserEvent(**hit["_source"]) for hit in result["hits"]["hits"]]

    def get_user_events(
        self,
        user_id: str,
        limit: int = 100,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
    ) -> list[UserEvent]:
        """Get all events for a specific user.

        Args:
            user_id: User ID
            limit: Maximum number of results
            start_time: Start of time range
            end_time: End of time range

        Returns:
            List of user events
        """
        return self.search_events(
            user_id=user_id,
            start_time=start_time,
            end_time=end_time,
            limit=limit,
        )

    def get_events_by_time_range(
        self,
        start_time: datetime,
        end_time: datetime,
        limit: int = 10000,
    ) -> list[UserEvent]:
        """Get events within a time range.

        Args:
            start_time: Start of range
            end_time: End of range
            limit: Maximum number of results

        Returns:
            List of events in range
        """
        return self.search_events(
            start_time=start_time,
            end_time=end_time,
            limit=limit,
        )

    def index_alert(self, alert: Alert) -> str:
        """Index an alert.

        Args:
            alert: Alert to index

        Returns:
            Document ID
        """
        doc = alert.model_dump(mode="json")
        result = self.client.index(
            index=self._alerts_index,
            id=alert.alert_id,
            document=doc,
        )
        return result["_id"]

    def get_alert(self, alert_id: str) -> Optional[Alert]:
        """Get an alert by ID.

        Args:
            alert_id: Alert ID

        Returns:
            Alert or None if not found
        """
        try:
            result = self.client.get(index=self._alerts_index, id=alert_id)
            return Alert(**result["_source"])
        except NotFoundError:
            return None

    def search_alerts(
        self,
        user_id: Optional[str] = None,
        severity: Optional[str] = None,
        acknowledged: Optional[bool] = None,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        min_risk_score: Optional[float] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[Alert]:
        """Search alerts with filters.

        Args:
            user_id: Filter by user ID
            severity: Filter by severity
            acknowledged: Filter by acknowledged status
            start_time: Filter alerts after this time
            end_time: Filter alerts before this time
            min_risk_score: Minimum risk score threshold
            limit: Maximum number of results
            offset: Offset for pagination

        Returns:
            List of matching alerts
        """
        must_clauses = []

        if user_id:
            must_clauses.append({"term": {"user_id": user_id}})

        if severity:
            must_clauses.append({"term": {"severity": severity}})

        if acknowledged is not None:
            must_clauses.append({"term": {"acknowledged": acknowledged}})

        if start_time or end_time:
            range_query = {"timestamp": {}}
            if start_time:
                range_query["timestamp"]["gte"] = start_time.isoformat()
            if end_time:
                range_query["timestamp"]["lte"] = end_time.isoformat()
            must_clauses.append({"range": range_query})

        if min_risk_score is not None:
            must_clauses.append({"range": {"risk_score": {"gte": min_risk_score}}})

        query = {"match_all": {}} if not must_clauses else {"bool": {"must": must_clauses}}

        result = self.client.search(
            index=self._alerts_index,
            query=query,
            size=limit,
            from_=offset,
            sort=[{"timestamp": {"order": "desc"}}],
        )

        return [Alert(**hit["_source"]) for hit in result["hits"]["hits"]]

    def update_alert(self, alert_id: str, updates: dict) -> bool:
        """Update an alert.

        Args:
            alert_id: Alert ID
            updates: Fields to update

        Returns:
            True if updated successfully
        """
        try:
            self.client.update(
                index=self._alerts_index,
                id=alert_id,
                doc=updates,
            )
            return True
        except NotFoundError:
            return False

    def get_unique_users(self) -> list[str]:
        """Get list of all unique user IDs.

        Returns:
            List of user IDs
        """
        result = self.client.search(
            index=self._events_index,
            aggs={
                "users": {
                    "terms": {
                        "field": "user_id",
                        "size": 10000,
                    }
                }
            },
            size=0,
        )

        return [bucket["key"] for bucket in result["aggregations"]["users"]["buckets"]]

    def get_event_count(self) -> int:
        """Get total number of events.

        Returns:
            Total event count
        """
        result = self.client.count(index=self._events_index)
        return result["count"]

    def health_check(self) -> dict[str, Any]:
        """Check Elasticsearch cluster health.

        Returns:
            Health status information
        """
        return self.client.cluster.health()

    def close(self) -> None:
        """Close the Elasticsearch client."""
        self.client.close()
