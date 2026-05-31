"""Anomaly detection module using machine learning."""
import logging
from datetime import datetime, timedelta
from typing import Optional

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler

from ..models.events import UserEvent, EventType
from ..models.alerts import Alert, AlertSeverity, AnomalyType
from ..config import settings

logger = logging.getLogger(__name__)


class AnomalyDetector:
    """Detect anomalies in user behavior using ML."""

    def __init__(self):
        """Initialize anomaly detector."""
        self.config = settings.anomaly_detection
        self.isolation_forest = IsolationForest(
            contamination=self.config.isolation_forest.contamination,
            n_estimators=self.config.isolation_forest.n_estimators,
            max_samples=self.config.isolation_forest.max_samples,
            random_state=self.config.isolation_forest.random_state,
        )
        self.scaler = StandardScaler()
        self.is_trained = False

    def extract_features(self, events: list[UserEvent]) -> pd.DataFrame:
        """Extract features from events for ML model.

        Args:
            events: List of user events

        Returns:
            DataFrame with extracted features
        """
        if not events:
            return pd.DataFrame()

        df = pd.DataFrame([e.model_dump() for e in events])

        # Time-based features
        df["hour"] = pd.to_datetime(df["timestamp"]).dt.hour
        df["day_of_week"] = pd.to_datetime(df["timestamp"]).dt.dayofweek
        df["is_weekend"] = df["day_of_week"].isin([5, 6]).astype(int)
        df["is_working_hours"] = ((df["hour"] >= 9) & (df["hour"] <= 18)).astype(int)

        # Location features (extract from nested dict)
        df["country"] = df["location"].apply(lambda x: x.get("country", "Unknown") if isinstance(x, dict) else "Unknown")
        df["city"] = df["location"].apply(lambda x: x.get("city", "Unknown") if isinstance(x, dict) else "Unknown")

        # Volume features
        df["log_data_volume"] = np.log1p(df["data_volume_bytes"])

        # Action features
        df["action_count"] = 1
        action_dummies = pd.get_dummies(df["action"], prefix="action")
        df = pd.concat([df, action_dummies], axis=1)

        # Event type features
        type_dummies = pd.get_dummies(df["event_type"].apply(lambda x: x.value if isinstance(x, EventType) else x), prefix="type")
        df = pd.concat([df, type_dummies], axis=1)

        # Session features
        df["session_count"] = df.groupby("session_id")["session_id"].transform("count")

        return df

    def extract_event_features(self, event: UserEvent, profile: dict) -> dict:
        """Extract features from a single event relative to user profile.

        Args:
            event: User event
            profile: User behavior profile

        Returns:
            Dictionary of features
        """
        # Time anomaly features
        hour = event.timestamp.hour
        is_working_hours = 9 <= hour <= 18
        is_weekend = event.timestamp.weekday() >= 5

        # Location anomaly feature
        event_city = event.location.city if event.location else "Unknown"
        profile_city = profile.get("primary_location", {}).get("city", "Unknown")
        is_unusual_location = event_city != profile_city

        # Volume anomaly feature
        avg_volume = profile.get("avg_data_volume_bytes", 1024 * 1024)
        volume_ratio = event.data_volume_bytes / max(avg_volume, 1) if avg_volume > 0 else 1

        # Check if hour is unusual for this user
        work_start = profile.get("work_start_hour", 9)
        work_end = profile.get("work_end_hour", 18)
        is_unusual_time = not (work_start <= hour <= work_end)

        return {
            "hour": hour,
            "is_working_hours": int(is_working_hours),
            "is_weekend": int(is_weekend),
            "is_unusual_time": int(is_unusual_time),
            "is_unusual_location": int(is_unusual_location),
            "volume_ratio": volume_ratio,
            "data_volume": event.data_volume_bytes,
            "log_data_volume": np.log1p(event.data_volume_bytes),
        }

    def build_profile(self, events: list[UserEvent]) -> dict:
        """Build behavior profile from events.

        Args:
            events: List of user events

        Returns:
            Behavior profile dictionary
        """
        if not events:
            return {}

        df = self.extract_features(events)

        # Typical working hours
        work_hours_events = df[(df["hour"] >= 9) & (df["hour"] <= 18)]
        typical_hours = (
            work_hours_events["hour"].mode().tolist()
            if len(work_hours_events) > 0
            else [9, 10, 11, 12, 13, 14, 15, 16, 17, 18]
        )

        # Typical locations
        typical_cities = df["city"].value_counts().head(3).index.tolist()

        # Typical actions
        action_cols = [c for c in df.columns if c.startswith("action_")]
        typical_actions = (
            df[action_cols].sum().sort_values(ascending=False).head(5).index.tolist()
        )

        # Volume statistics
        volume_stats = {
            "mean": df["data_volume_bytes"].mean(),
            "std": df["data_volume_bytes"].std(),
            "median": df["data_volume_bytes"].median(),
            "p95": df["data_volume_bytes"].quantile(0.95),
        }

        return {
            "event_count": len(events),
            "typical_hours": typical_hours,
            "typical_cities": typical_cities,
            "typical_actions": typical_actions,
            "volume_stats": volume_stats,
            "work_days": df[~df["is_weekend"].astype(bool)]["day_of_week"].unique().tolist(),
            "session_count_avg": df["session_count"].mean() if "session_count" in df.columns else 1,
        }

    def calculate_risk_score(
        self,
        event: UserEvent,
        profile: dict,
        model_scores: Optional[np.ndarray] = None,
    ) -> float:
        """Calculate risk score for an event.

        Args:
            event: User event
            profile: User behavior profile
            model_scores: Pre-computed model anomaly scores

        Returns:
            Risk score between 0.0 and 1.0
        """
        features = self.extract_event_features(event, profile)

        risk_factors = []

        # Time-based risk
        if features["is_unusual_time"]:
            # Check if very early morning or late night
            hour = features["hour"]
            if hour < 6 or hour > 22:
                risk_factors.append(0.8)
            elif hour < 8 or hour > 20:
                risk_factors.append(0.5)
            else:
                risk_factors.append(0.3)

        # Weekend activity
        if features["is_weekend"]:
            risk_factors.append(0.4)

        # Location-based risk
        if features["is_unusual_location"]:
            risk_factors.append(0.6)

        # Volume-based risk
        if features["volume_ratio"] > 10:
            risk_factors.append(0.9)
        elif features["volume_ratio"] > 5:
            risk_factors.append(0.6)
        elif features["volume_ratio"] > 2:
            risk_factors.append(0.3)

        # Combine with ML model score if available
        if model_scores is not None and len(model_scores) > 0:
            ml_score = float(np.mean(model_scores))
            # Convert Isolation Forest score to risk (higher = more anomalous)
            ml_risk = (1 - (ml_score + 1) / 2)
            risk_factors.append(ml_risk)

        # Calculate final risk score
        if risk_factors:
            # Use weighted average, giving more weight to max risk
            base_risk = np.mean(risk_factors)
            max_risk = max(risk_factors)
            risk_score = 0.3 * base_risk + 0.7 * max_risk
        else:
            risk_score = 0.1

        return min(1.0, max(0.0, risk_score))

    def detect_anomalies(
        self,
        events: list[UserEvent],
        profiles: dict[str, dict],
    ) -> list[tuple[UserEvent, float, list[AnomalyType]]]:
        """Detect anomalies in events.

        Args:
            events: List of events to analyze
            profiles: User behavior profiles

        Returns:
            List of (event, risk_score, anomaly_types) tuples
        """
        if not events:
            return []

        # Extract features
        df = self.extract_features(events)

        # Get numeric features for ML
        numeric_cols = [
            "hour",
            "day_of_week",
            "is_weekend",
            "is_working_hours",
            "log_data_volume",
        ]

        # Add action and type columns
        feature_cols = numeric_cols + [
            c for c in df.columns
            if c.startswith("action_") or c.startswith("type_")
        ]

        # Ensure all columns exist
        for col in feature_cols:
            if col not in df.columns:
                df[col] = 0

        X = df[feature_cols].fillna(0).values

        # Train model
        if not self.is_trained and len(X) > 10:
            X_scaled = self.scaler.fit_transform(X)
            self.isolation_forest.fit(X_scaled)
            self.is_trained = True
            logger.info("Isolation Forest model trained")

        # Get anomaly scores
        if self.is_trained:
            X_scaled = self.scaler.transform(X)
            ml_scores = self.isolation_forest.decision_function(X_scaled)
        else:
            ml_scores = np.zeros(len(X))

        # Calculate risk scores and identify anomaly types
        results = []
        for i, event in enumerate(events):
            user_id = event.user_id
            profile = profiles.get(user_id, {})

            # Get anomaly scores for this event's user group
            user_mask = df["user_id"] == user_id
            user_scores = ml_scores[user_mask] if any(user_mask) else np.array([0.0])

            risk_score = self.calculate_risk_score(event, profile, user_scores)
            anomaly_types = self._identify_anomaly_types(event, profile, risk_score)

            results.append((event, risk_score, anomaly_types))

        return results

    def _identify_anomaly_types(
        self,
        event: UserEvent,
        profile: dict,
        risk_score: float,
    ) -> list[AnomalyType]:
        """Identify types of anomalies present in event.

        Args:
            event: User event
            profile: User behavior profile
            risk_score: Calculated risk score

        Returns:
            List of identified anomaly types
        """
        anomaly_types = []

        # Only check if risk score is significant
        if risk_score < self.config.thresholds.low:
            return anomaly_types

        features = self.extract_event_features(event, profile)

        # Unusual time
        if features["is_unusual_time"]:
            anomaly_types.append(AnomalyType.UNUSUAL_TIME)
            if features["hour"] < 6 or features["hour"] > 22:
                anomaly_types.append(AnomalyType.OFF_HOURS_ACCESS)

        # Unusual location
        if features["is_unusual_location"]:
            anomaly_types.append(AnomalyType.UNUSUAL_LOCATION)
            # Check if this is a completely new location
            if profile.get("typical_cities"):
                if event.location.city not in profile["typical_cities"]:
                    anomaly_types.append(AnomalyType.NEW_LOCATION)

        # Unusual volume
        if features["volume_ratio"] > 5:
            anomaly_types.append(AnomalyType.UNUSUAL_VOLUME)
            if features["volume_ratio"] > 10:
                anomaly_types.append(AnomalyType.MASS_DOWNLOAD)

        # Off hours access
        if features["is_weekend"] and not features["is_working_hours"]:
            if AnomalyType.OFF_HOURS_ACCESS not in anomaly_types:
                anomaly_types.append(AnomalyType.OFF_HOURS_ACCESS)

        return anomaly_types

    def create_alert(
        self,
        event: UserEvent,
        risk_score: float,
        anomaly_types: list[AnomalyType],
    ) -> Alert:
        """Create an alert from detected anomaly.

        Args:
            event: User event
            risk_score: Calculated risk score
            anomaly_types: Identified anomaly types

        Returns:
            Alert instance
        """
        # Determine severity based on risk score
        thresholds = self.config.thresholds
        if risk_score >= thresholds.critical:
            severity = AlertSeverity.CRITICAL
        elif risk_score >= thresholds.high:
            severity = AlertSeverity.HIGH
        elif risk_score >= thresholds.medium:
            severity = AlertSeverity.MEDIUM
        else:
            severity = AlertSeverity.LOW

        # Generate description
        anomaly_names = [a.value for a in anomaly_types]
        description = f"User {event.user_id} exhibited anomalous behavior: {', '.join(anomaly_names)}. Risk score: {risk_score:.2f}"

        # Additional details
        details = {
            "ip_address": event.ip_address,
            "location": event.location.model_dump() if event.location else {},
            "action": event.action,
            "resource": event.resource,
            "data_volume_bytes": event.data_volume_bytes,
            "timestamp": event.timestamp.isoformat(),
            "anomaly_types": anomaly_names,
        }

        return Alert(
            user_id=event.user_id,
            severity=severity,
            anomaly_type=anomaly_types[0] if anomaly_types else AnomalyType.UNUSUAL_BEHAVIOR,
            risk_score=risk_score,
            description=description,
            details=details,
            related_event_ids=[event.event_id],
        )
