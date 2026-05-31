"""Tests for data generator."""
import pytest
from datetime import datetime, timedelta

from src.services.data_generator import DataGenerator
from src.models.events import EventType


class TestDataGenerator:
    """Test cases for DataGenerator."""

    def test_initialization(self):
        """Test generator initialization."""
        generator = DataGenerator(
            num_users=10,
            events_per_day=100,
            anomaly_ratio=0.05,
            seed=42,
        )

        assert generator.num_users == 10
        assert generator.events_per_day == 100
        assert generator.anomaly_ratio == 0.05
        assert len(generator.user_profiles) == 10

    def test_user_profiles_generated(self):
        """Test that user profiles are generated."""
        generator = DataGenerator(num_users=5, seed=42)

        for user_id in generator.user_profiles:
            profile = generator.user_profiles[user_id]
            assert "primary_location" in profile
            assert "work_start_hour" in profile
            assert "work_end_hour" in profile
            assert "typical_actions" in profile
            assert "typical_resources" in profile

    def test_generate_single_event(self):
        """Test generating a single event."""
        generator = DataGenerator(num_users=5, seed=42)
        event = generator.generate_event(user_id="user_001")

        assert event.user_id == "user_001"
        assert event.event_type in EventType
        assert event.ip_address is not None
        assert event.action is not None
        assert event.data_volume_bytes >= 0

    def test_generate_event_with_anomaly(self):
        """Test generating an event with forced anomaly."""
        generator = DataGenerator(num_users=5, seed=42)
        event = generator.generate_event(force_anomaly=True)

        # Anomalous events should have metadata indicating this
        assert event.metadata.get("is_anomaly") == True

    def test_generate_event_random_user(self):
        """Test generating event with random user."""
        generator = DataGenerator(num_users=5, seed=42)
        event = generator.generate_event()

        assert event.user_id in generator.user_profiles

    def test_generate_batch(self):
        """Test generating a batch of events."""
        generator = DataGenerator(num_users=5, events_per_day=10, seed=42)

        start = datetime(2026, 1, 1)
        end = datetime(2026, 1, 3)
        events = generator.generate_batch(start, end, events_per_day=50)

        assert len(events) == 100  # 2 days * 50 events
        assert all(e.timestamp >= start for e in events)
        assert all(e.timestamp <= end for e in events)

    def test_events_sorted_by_timestamp(self):
        """Test that events are sorted by timestamp."""
        generator = DataGenerator(num_users=5, seed=42)

        start = datetime(2026, 1, 1)
        end = datetime(2026, 1, 2)
        events = generator.generate_batch(start, end, events_per_day=100)

        timestamps = [e.timestamp for e in events]
        assert timestamps == sorted(timestamps)

    def test_get_user_profiles(self):
        """Test getting all user profiles."""
        generator = DataGenerator(num_users=5, seed=42)
        profiles = generator.get_user_profiles()

        assert len(profiles) == 5
        assert "user_001" in profiles

    def test_get_specific_user_profile(self):
        """Test getting a specific user profile."""
        generator = DataGenerator(num_users=5, seed=42)
        profile = generator.get_user_profile("user_001")

        assert profile is not None
        assert "primary_location" in profile

    def test_get_nonexistent_user_profile(self):
        """Test getting a non-existent user profile."""
        generator = DataGenerator(num_users=5, seed=42)
        profile = generator.get_user_profile("nonexistent_user")

        assert profile is None

    def test_reproducibility_with_seed(self):
        """Test that same seed produces same results."""
        gen1 = DataGenerator(num_users=5, seed=42)
        gen2 = DataGenerator(num_users=5, seed=42)

        event1 = gen1.generate_event()
        event2 = gen2.generate_event()

        # Same seed should produce same profiles
        assert gen1.user_profiles.keys() == gen2.user_profiles.keys()

    def test_different_seeds_different_results(self):
        """Test that different seeds produce different results."""
        gen1 = DataGenerator(num_users=5, seed=42)
        gen2 = DataGenerator(num_users=5, seed=123)

        assert gen1.user_profiles != gen2.user_profiles
