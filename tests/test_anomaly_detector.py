"""Tests for anomaly detector."""
import pytest
from datetime import datetime

from src.services.anomaly_detector import AnomalyDetector
from src.services.data_generator import DataGenerator
from src.models.events import UserEvent, EventType, Location
from src.models.alerts import AlertSeverity, AnomalyType


class TestAnomalyDetector:
    """Test cases for AnomalyDetector."""

    @pytest.fixture
    def detector(self):
        """Create detector instance."""
        return AnomalyDetector()

    @pytest.fixture
    def sample_events(self):
        """Create sample events for testing."""
        generator = DataGenerator(num_users=2, seed=42)
        return generator.generate_batch(
            start_date=datetime(2026, 1, 1),
            end_date=datetime(2026, 1, 2),
        )

    def test_extract_features(self, detector, sample_events):
        """Test feature extraction from events."""
        features = detector.extract_features(sample_events[:10])

        assert len(features) == 10
        assert "hour" in features.columns
        assert "day_of_week" in features.columns
        assert "is_weekend" in features.columns
        assert "log_data_volume" in features.columns

    def test_extract_features_empty(self, detector):
        """Test feature extraction with empty events."""
        features = detector.extract_features([])
        assert len(features) == 0

    def test_build_profile(self, detector, sample_events):
        """Test building user behavior profile."""
        profile = detector.build_profile(sample_events)

        assert "event_count" in profile
        assert "typical_hours" in profile
        assert "typical_cities" in profile
        assert "typical_actions" in profile
        assert "volume_stats" in profile
        assert profile["event_count"] == len(sample_events)

    def test_build_profile_empty(self, detector):
        """Test building profile with empty events."""
        profile = detector.build_profile([])
        assert profile == {}

    def test_extract_event_features(self, detector):
        """Test extracting features from single event."""
        event = UserEvent(
            user_id="user_001",
            event_type=EventType.LOGIN,
            ip_address="192.168.1.100",
            action="login",
            location=Location(country="Russia", city="Moscow"),
            data_volume_bytes=1024,
        )

        profile = {
            "primary_location": {"city": "Moscow"},
            "work_start_hour": 9,
            "work_end_hour": 18,
            "avg_data_volume_bytes": 1024,
        }

        features = detector.extract_event_features(event, profile)

        assert "hour" in features
        assert "is_working_hours" in features
        assert "is_unusual_time" in features
        assert "is_unusual_location" in features
        assert "volume_ratio" in features

    def test_calculate_risk_score_normal(self, detector):
        """Test risk score for normal behavior."""
        event = UserEvent(
            user_id="user_001",
            event_type=EventType.LOGIN,
            ip_address="192.168.1.100",
            action="login",
            timestamp=datetime(2026, 1, 15, 10, 0),  # Normal working hours
            location=Location(country="Russia", city="Moscow"),
            data_volume_bytes=1024,
        )

        profile = {
            "primary_location": {"city": "Moscow"},
            "work_start_hour": 9,
            "work_end_hour": 18,
            "avg_data_volume_bytes": 1024,
        }

        risk_score = detector.calculate_risk_score(event, profile)
        assert 0.0 <= risk_score <= 1.0
        assert risk_score < 0.3  # Normal behavior should have low risk

    def test_calculate_risk_score_anomaly_time(self, detector):
        """Test risk score for unusual time."""
        event = UserEvent(
            user_id="user_001",
            event_type=EventType.LOGIN,
            ip_address="192.168.1.100",
            action="login",
            timestamp=datetime(2026, 1, 15, 3, 0),  # Unusual hour
            location=Location(country="Russia", city="Moscow"),
            data_volume_bytes=1024,
        )

        profile = {
            "primary_location": {"city": "Moscow"},
            "work_start_hour": 9,
            "work_end_hour": 18,
            "avg_data_volume_bytes": 1024,
        }

        risk_score = detector.calculate_risk_score(event, profile)
        assert risk_score >= 0.3  # Unusual time should increase risk

    def test_calculate_risk_score_anomaly_location(self, detector):
        """Test risk score for unusual location."""
        event = UserEvent(
            user_id="user_001",
            event_type=EventType.LOGIN,
            ip_address="10.0.1.100",
            action="login",
            timestamp=datetime(2026, 1, 15, 10, 0),
            location=Location(country="USA", city="New York"),  # Different location
            data_volume_bytes=1024,
        )

        profile = {
            "primary_location": {"city": "Moscow"},
            "work_start_hour": 9,
            "work_end_hour": 18,
            "avg_data_volume_bytes": 1024,
        }

        risk_score = detector.calculate_risk_score(event, profile)
        assert risk_score >= 0.3  # Unusual location should increase risk

    def test_calculate_risk_score_anomaly_volume(self, detector):
        """Test risk score for unusual volume."""
        event = UserEvent(
            user_id="user_001",
            event_type=EventType.DATA_ACCESS,
            ip_address="192.168.1.100",
            action="download_file",
            timestamp=datetime(2026, 1, 15, 10, 0),
            location=Location(country="Russia", city="Moscow"),
            data_volume_bytes=100 * 1024 * 1024,  # 100 MB - much larger than normal
        )

        profile = {
            "primary_location": {"city": "Moscow"},
            "work_start_hour": 9,
            "work_end_hour": 18,
            "avg_data_volume_bytes": 1024,  # Normal is 1 KB
        }

        risk_score = detector.calculate_risk_score(event, profile)
        assert risk_score >= 0.5  # Large volume should significantly increase risk

    def test_identify_anomaly_types(self, detector):
        """Test identifying anomaly types."""
        # Test unusual time
        event = UserEvent(
            user_id="user_001",
            event_type=EventType.LOGIN,
            ip_address="192.168.1.100",
            action="login",
            timestamp=datetime(2026, 1, 15, 3, 0),  # 3 AM
            location=Location(country="Russia", city="Moscow"),
            data_volume_bytes=1024,
        )

        profile = {
            "typical_cities": ["Moscow"],
            "primary_location": {"city": "Moscow"},
            "work_start_hour": 9,
            "work_end_hour": 18,
            "avg_data_volume_bytes": 1024,
        }

        anomaly_types = detector._identify_anomaly_types(event, profile, 0.5)
        assert AnomalyType.UNUSUAL_TIME in anomaly_types
        assert AnomalyType.OFF_HOURS_ACCESS in anomaly_types

    def test_identify_anomaly_types_low_risk(self, detector):
        """Test that low risk events don't get anomaly types."""
        event = UserEvent(
            user_id="user_001",
            event_type=EventType.LOGIN,
            ip_address="192.168.1.100",
            action="login",
            timestamp=datetime(2026, 1, 15, 10, 0),
            location=Location(country="Russia", city="Moscow"),
            data_volume_bytes=1024,
        )

        profile = {
            "typical_cities": ["Moscow"],
        }

        anomaly_types = detector._identify_anomaly_types(event, profile, 0.1)
        assert len(anomaly_types) == 0

    def test_create_alert(self, detector):
        """Test creating alert from anomaly."""
        event = UserEvent(
            user_id="user_001",
            event_type=EventType.LOGIN,
            ip_address="10.0.1.100",
            action="login",
            timestamp=datetime(2026, 1, 15, 3, 0),
            location=Location(country="USA", city="New York"),
            data_volume_bytes=50 * 1024 * 1024,
        )

        alert = detector.create_alert(
            event,
            risk_score=0.85,
            anomaly_types=[AnomalyType.UNUSUAL_TIME, AnomalyType.UNUSUAL_LOCATION],
        )

        assert alert.user_id == "user_001"
        assert alert.risk_score == 0.85
        assert alert.severity == AlertSeverity.HIGH
        assert AnomalyType.UNUSUAL_TIME in [a for a in alert.details.get("anomaly_types", [])]

    def test_create_alert_severity_mapping(self, detector):
        """Test alert severity based on risk score."""
        event = UserEvent(
            user_id="user_001",
            event_type=EventType.LOGIN,
            ip_address="192.168.1.100",
            action="login",
            timestamp=datetime(2026, 1, 15, 10, 0),
            location=Location(country="Russia", city="Moscow"),
            data_volume_bytes=1024,
        )

        # Test different risk scores
        test_cases = [
            (0.2, AlertSeverity.LOW),
            (0.4, AlertSeverity.MEDIUM),
            (0.75, AlertSeverity.HIGH),
            (0.95, AlertSeverity.CRITICAL),
        ]

        for risk_score, expected_severity in test_cases:
            alert = detector.create_alert(
                event,
                risk_score=risk_score,
                anomaly_types=[AnomalyType.UNUSUAL_BEHAVIOR],
            )
            assert alert.severity == expected_severity, f"Risk {risk_score} should be {expected_severity}"

    def test_detect_anomalies(self, detector, sample_events):
        """Test detecting anomalies in a batch."""
        profiles = {}
        for user_id in set(e.user_id for e in sample_events):
            user_events = [e for e in sample_events if e.user_id == user_id]
            profiles[user_id] = detector.build_profile(user_events)

        results = detector.detect_anomalies(sample_events, profiles)

        assert len(results) == len(sample_events)
        for event, risk_score, anomaly_types in results:
            assert 0.0 <= risk_score <= 1.0
            assert isinstance(anomaly_types, list)

    def test_detect_anomalies_empty(self, detector):
        """Test detecting anomalies with empty events."""
        results = detector.detect_anomalies([], {})
        assert len(results) == 0
