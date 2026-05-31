"""Synthetic data generator for UEBA system."""
import random
import uuid
from datetime import datetime, timedelta
from typing import Optional

from ..models.events import UserEvent, EventType, Location


class DataGenerator:
    """Generate synthetic user events with realistic patterns and anomalies."""

    # Realistic locations for simulation
    LOCATIONS = [
        {"country": "Russia", "city": "Moscow", "lat": 55.7558, "lon": 37.6173},
        {"country": "Russia", "city": "Saint Petersburg", "lat": 59.9343, "lon": 30.3351},
        {"country": "Russia", "city": "Novosibirsk", "lat": 55.0084, "lon": 82.9357},
        {"country": "USA", "city": "New York", "lat": 40.7128, "lon": -74.0060},
        {"country": "USA", "city": "Los Angeles", "lat": 34.0522, "lon": -118.2437},
        {"country": "Germany", "city": "Berlin", "lat": 52.5200, "lon": 13.4050},
        {"country": "UK", "city": "London", "lat": 51.5074, "lon": -0.1278},
        {"country": "China", "city": "Beijing", "lat": 39.9042, "lon": 116.4074},
    ]

    # IP address ranges by location
    IP_RANGES = {
        "Moscow": "192.168.1.",
        "Saint Petersburg": "192.168.2.",
        "Novosibirsk": "192.168.3.",
        "New York": "10.0.1.",
        "Los Angeles": "10.0.2.",
        "Berlin": "10.0.3.",
        "London": "10.0.4.",
        "Beijing": "172.16.1.",
    }

    # Normal working hours patterns
    WORKING_HOURS = [(9, 18)]  # 9 AM to 6 PM
    ANOMALY_HOURS = [(0, 6)]  # Midnight to 6 AM

    # Typical actions
    ACTIONS = [
        "view_document",
        "edit_document",
        "download_file",
        "upload_file",
        "create_folder",
        "delete_file",
        "send_email",
        "view_report",
        "export_data",
        "print_document",
        "share_file",
        "update_profile",
    ]

    # Resources that can be accessed
    RESOURCES = [
        "confidential/reports/q1_2026.pdf",
        "confidential/reports/q2_2026.pdf",
        "projects/alpha/documents/",
        "projects/beta/documents/",
        "hr/salaries_2026.xlsx",
        "customers/database.csv",
        "finances/budget.xlsx",
        "shared/presentations/",
        "archive/2024/",
        "archive/2025/",
    ]

    # User agents
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) Safari/605.1.15",
        "Mozilla/5.0 (X11; Linux x86_64) Firefox/121.0",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Edge/120.0",
    ]

    def __init__(
        self,
        num_users: int = 50,
        events_per_day: int = 1000,
        anomaly_ratio: float = 0.05,
        seed: Optional[int] = None,
    ):
        """Initialize data generator.

        Args:
            num_users: Number of unique users to generate
            events_per_day: Average events per day
            anomaly_ratio: Ratio of anomalous events (0.0 to 1.0)
            seed: Random seed for reproducibility
        """
        self.num_users = num_users
        self.events_per_day = events_per_day
        self.anomaly_ratio = anomaly_ratio

        if seed is not None:
            random.seed(seed)

        self._generate_user_profiles()

    def _generate_user_profiles(self) -> None:
        """Generate realistic user behavior profiles."""
        self.user_profiles = {}

        for i in range(self.num_users):
            user_id = f"user_{i+1:03d}"

            # Each user has a primary location
            primary_loc = random.choice(self.LOCATIONS)
            secondary_loc = random.choice(
                [l for l in self.LOCATIONS if l["city"] != primary_loc["city"]]
            )

            # Working hours with some variation
            work_start = random.randint(8, 10)
            work_end = work_start + random.randint(7, 9)

            self.user_profiles[user_id] = {
                "primary_location": primary_loc,
                "secondary_location": secondary_loc,
                "work_start_hour": work_start,
                "work_end_hour": work_end,
                "typical_actions": random.sample(self.ACTIONS, k=random.randint(4, 8)),
                "typical_resources": random.sample(
                    self.RESOURCES, k=random.randint(3, 6)
                ),
                "avg_session_duration_minutes": random.randint(30, 180),
                "avg_data_volume_bytes": random.randint(1024 * 100, 1024 * 1024 * 10),
            }

    def _get_normal_timestamp(
        self, base_date: datetime, user_id: str
    ) -> datetime:
        """Generate timestamp during normal working hours."""
        profile = self.user_profiles[user_id]

        # Generate date within range
        hour = random.randint(profile["work_start_hour"], profile["work_end_hour"])
        minute = random.randint(0, 59)
        second = random.randint(0, 59)

        return base_date.replace(
            hour=hour, minute=minute, second=second
        )

    def _get_anomaly_timestamp(
        self, base_date: datetime, user_id: str
    ) -> datetime:
        """Generate timestamp during unusual hours (anomaly)."""
        hour = random.randint(0, 5)  # Very early morning
        minute = random.randint(0, 59)
        second = random.randint(0, 59)

        return base_date.replace(
            hour=hour, minute=minute, second=second
        )

    def _get_normal_ip(self, user_id: str) -> str:
        """Get IP from user's typical location."""
        profile = self.user_profiles[user_id]
        city = profile["primary_location"]["city"]
        prefix = self.IP_RANGES.get(city, "192.168.0.")
        return f"{prefix}{random.randint(1, 254)}"

    def _get_anomaly_ip(self, user_id: str) -> str:
        """Get IP from unusual location (anomaly)."""
        profile = self.user_profiles[user_id]
        # Use secondary location or random
        other_loc = random.choice(
            [l for l in self.LOCATIONS if l["city"] != profile["primary_location"]["city"]]
        )
        city = other_loc["city"]
        prefix = self.IP_RANGES.get(city, "10.0.0.")
        return f"{prefix}{random.randint(1, 254)}"

    def _get_normal_volume(self, user_id: str) -> int:
        """Get normal data volume."""
        profile = self.user_profiles[user_id]
        # Normal volume is within 50-150% of average
        base = profile["avg_data_volume_bytes"]
        return int(base * random.uniform(0.5, 1.5))

    def _get_anomaly_volume(self, user_id: str) -> int:
        """Get anomalous data volume (very large)."""
        profile = self.user_profiles[user_id]
        # Anomalous volume is 10x or more of normal
        base = profile["avg_data_volume_bytes"]
        return int(base * random.uniform(10, 50))

    def generate_event(
        self,
        user_id: Optional[str] = None,
        base_date: Optional[datetime] = None,
        force_anomaly: bool = False,
    ) -> UserEvent:
        """Generate a single user event.

        Args:
            user_id: Specific user ID (random if not provided)
            base_date: Base date for event (now if not provided)
            force_anomaly: Force generation of anomalous event

        Returns:
            UserEvent instance
        """
        # Determine if this should be an anomaly
        is_anomaly = force_anomaly or random.random() < self.anomaly_ratio

        # Select user
        if user_id is None:
            user_id = random.choice(list(self.user_profiles.keys()))

        # Select timestamp
        if base_date is None:
            base_date = datetime.utcnow()

        if is_anomaly:
            # Randomly select anomaly type
            anomaly_type = random.choice(["time", "location", "volume"])
            if anomaly_type == "time":
                timestamp = self._get_anomaly_timestamp(base_date, user_id)
            else:
                timestamp = self._get_normal_timestamp(base_date, user_id)
        else:
            timestamp = self._get_normal_timestamp(base_date, user_id)

        # Select IP
        if is_anomaly and random.random() < 0.5:
            ip_address = self._get_anomaly_ip(user_id)
        else:
            ip_address = self._get_normal_ip(user_id)

        # Select action and resource
        profile = self.user_profiles[user_id]
        action = random.choice(profile["typical_actions"])
        resource = random.choice(profile["typical_resources"])

        # Select data volume
        if is_anomaly and random.random() < 0.3:
            data_volume = self._get_anomaly_volume(user_id)
        else:
            data_volume = self._get_normal_volume(user_id)

        # Determine location from IP
        location = self._find_location_by_ip(ip_address)

        # Determine event type
        if action == "login":
            event_type = EventType.LOGIN
        elif action == "logout":
            event_type = EventType.LOGOUT
        elif action in ["download_file", "export_data"]:
            event_type = EventType.DATA_ACCESS
        else:
            event_type = EventType.ACTION

        return UserEvent(
            event_id=str(uuid.uuid4()),
            user_id=user_id,
            timestamp=timestamp,
            event_type=event_type,
            ip_address=ip_address,
            location=location,
            action=action,
            resource=resource,
            data_volume_bytes=data_volume,
            user_agent=random.choice(self.USER_AGENTS),
            session_id=str(uuid.uuid4()),
            success=True,
            metadata={
                "is_anomaly": is_anomaly,
                "generated_by": "data_generator",
            },
        )

    def _find_location_by_ip(self, ip: str) -> Location:
        """Find location based on IP prefix."""
        for city, prefix in self.IP_RANGES.items():
            if ip.startswith(prefix):
                for loc in self.LOCATIONS:
                    if loc["city"] == city:
                        return Location(
                            country=loc["country"],
                            city=loc["city"],
                            latitude=loc["lat"],
                            longitude=loc["lon"],
                        )
        # Default location
        loc = random.choice(self.LOCATIONS)
        return Location(
            country=loc["country"],
            city=loc["city"],
            latitude=loc["lat"],
            longitude=loc["lon"],
        )

    def generate_batch(
        self,
        start_date: datetime,
        end_date: datetime,
        events_per_day: Optional[int] = None,
    ) -> list[UserEvent]:
        """Generate a batch of events over a date range.

        Args:
            start_date: Start of date range
            end_date: End of date range
            events_per_day: Override default events per day

        Returns:
            List of UserEvent instances
        """
        if events_per_day is None:
            events_per_day = self.events_per_day

        events = []
        current_date = start_date

        delta = end_date - start_date
        total_days = delta.days if delta.days > 0 else 1

        # Distribute events across days
        total_events = events_per_day * total_days

        for _ in range(total_events):
            # Random time within range
            random_delta = timedelta(
                days=random.randint(0, total_days - 1),
                hours=random.randint(0, 23),
                minutes=random.randint(0, 59),
                seconds=random.randint(0, 59),
            )
            event_time = start_date + random_delta

            event = self.generate_event(base_date=event_time)
            events.append(event)

        # Sort by timestamp
        events.sort(key=lambda e: e.timestamp)

        return events

    def get_user_profiles(self) -> dict:
        """Get all user profiles."""
        return self.user_profiles

    def get_user_profile(self, user_id: str) -> Optional[dict]:
        """Get specific user profile."""
        return self.user_profiles.get(user_id)
