# UEBA System Specification

## 1. Overview

**Project Name**: UEBA (User and Entity Behavior Analytics)

**Core Functionality**: System for detecting anomalies in user behavior by analyzing event logs (logins, actions, data access). Builds profiles of normal behavior and identifies deviations.

**Target Users**: Security analysts, SOC teams, IT administrators

## 2. Technology Stack

| Component | Technology | Purpose |
|-----------|------------|---------|
| API | FastAPI + Pydantic V2 | REST API endpoints |
| Database | Elasticsearch | Event storage and search |
| Analytics | pandas + scikit-learn | Data processing and ML |
| Visualization | Kibana | Dashboards |
| Containerization | Docker + Docker Compose | Deployment |
| Notifications | Telegram, Slack, Webhooks | Alerts |
| Testing | pytest | Unit tests |
| Security | Bandit, Safety | SAST and dependency checks |

## 3. Functionality Specification

### 3.1 Data Generation Module

- [x] Generate synthetic user events with realistic patterns
- [x] Simulate normal behavior (working hours, typical actions)
- [x] Inject anomalies:
  - Unusual time access (late night, early morning)
  - Unusual location (different IP ranges)
  - Unusual data volume (large downloads)
  - Unusual action sequences

**Event Model**:
```python
{
    "event_id": "uuid",
    "user_id": "string",
    "timestamp": "datetime",
    "event_type": "login|action|logout|data_access",
    "ip_address": "string",
    "location": {"country": "string", "city": "string"},
    "action": "string",
    "resource": "string",
    "data_volume_bytes": "int",
    "metadata": {}
}
```

### 3.2 Anomaly Detection Module

- [x] Build user behavior profiles (baseline)
- [x] Calculate anomaly scores using Isolation Forest
- [x] Detect anomalies by category:
  - Time-based anomalies
  - Location-based anomalies
  - Volume-based anomalies
  - Behavioral anomalies
- [x] Calculate overall risk score (0.0 - 1.0)

**ML Pipeline**:
1. Feature extraction from events
2. Profile building per user
3. Anomaly scoring with Isolation Forest
4. Risk score calculation
5. Alert generation

### 3.3 Alerting Module

- [x] Telegram Bot notifications
- [x] Slack Webhook integration
- [x] Custom Webhooks (POST to arbitrary URLs)
- [x] Configurable alert thresholds
- [x] Alert deduplication

**Alert Model**:
```python
{
    "alert_id": "uuid",
    "user_id": "string",
    "timestamp": "datetime",
    "severity": "low|medium|high|critical",
    "anomaly_type": "string",
    "risk_score": "float",
    "description": "string",
    "details": {}
}
```

### 3.4 API Endpoints

#### Users
- `GET /api/v1/users` - List all users
- `GET /api/v1/users/{user_id}` - Get user profile
- `GET /api/v1/users/{user_id}/profile` - Get behavior profile

#### Events
- `GET /api/v1/events` - List events (with filters)
- `POST /api/v1/events` - Ingest new event
- `GET /api/v1/events/{event_id}` - Get event details

#### Alerts
- `GET /api/v1/alerts` - List alerts (with filters)
- `GET /api/v1/alerts/{alert_id}` - Get alert details
- `PUT /api/v1/alerts/{alert_id}/acknowledge` - Acknowledge alert

#### Webhooks
- `GET /api/v1/webhooks` - List configured webhooks
- `POST /api/v1/webhooks` - Create webhook
- `DELETE /api/v1/webhooks/{webhook_id}` - Delete webhook

#### System
- `GET /api/v1/health` - Health check
- `GET /api/v1/stats` - System statistics

## 4. Architecture

### 4.1 Component Diagram

```mermaid
flowchart TB
    subgraph DataSources["Data Sources"]
        Generator[Data Generator]
        External[External Systems]
    end

    subgraph Core["Core System"]
        ES[Elasticsearch]
        ML[ML Engine]
        Processor[Processor]
    end

    subgraph API["API Layer"]
        REST[REST API]
        Webhook[Webhook Service]
    end

    subgraph Alerting["Alerting"]
        Telegram[Telegram Bot]
        Slack[Slack]
        Custom[Custom Webhooks]
    end

    subgraph Viz["Visualization"]
        Kibana[Kibana]
    end

    Generator --> ES
    External --> ES
    ES --> Processor
    Processor --> ML
    ML --> REST
    REST --> Webhook
    Webhook --> Telegram
    Webhook --> Slack
    Webhook --> Custom
    ES --> Kibana
```

### 4.2 Data Flow

```mermaid
sequenceDiagram
    participant User as User/External
    participant API as FastAPI
    participant ES as Elasticsearch
    participant ML as ML Engine
    participant Alert as Alerting

    User->>API: POST /events
    API->>ES: Index event
    ML->>ES: Query events
    ML->>ML: Calculate risk score
    alt Risk > threshold
        ML->>Alert: Create alert
        Alert->>Alert: Telegram/Slack/Webhook
    end
    User->>API: GET /alerts
    API->>ES: Query alerts
    ES->>API: Return alerts
```

## 5. Configuration

Configuration via `config.yaml`:

```yaml
elasticsearch:
  hosts: ["http://localhost:9200"]
  index_prefix: "ueba"

app:
  host: "0.0.0.0"
  port: 8000
  debug: false

anomaly_detection:
  isolation_forest:
    contamination: 0.1
    n_estimators: 100
  thresholds:
    low: 0.3
    medium: 0.5
    high: 0.7
    critical: 0.9

alerting:
  telegram:
    enabled: false
    bot_token: ""
    chat_id: ""
  slack:
    enabled: false
    webhook_url: ""
  webhooks: []

data_generator:
  num_users: 50
  events_per_day: 1000
  anomaly_ratio: 0.05
```

## 6. Acceptance Criteria

- [x] System generates synthetic user events
- [x] Events are stored in Elasticsearch
- [x] ML model detects anomalies with risk score
- [x] Alerts are generated for high-risk events
- [x] Telegram notifications work
- [x] Slack webhook notifications work
- [x] Custom webhooks can be configured
- [x] Kibana dashboards display data
- [x] REST API returns correct data
- [x] Unit tests pass
- [x] Code passes SAST analysis
- [x] Dependencies have no known vulnerabilities

## 7. Project Structure

```
ueba-system/
├── docker-compose.yml      # ELK Stack
├── Dockerfile              # Python app
├── requirements.txt        # Dependencies
├── config.yaml            # Configuration
├── SPEC.md                # This file
├── README.md              # Documentation
├── src/
│   ├── __init__.py
│   ├── main.py            # FastAPI app
│   ├── config.py          # Config loader
│   ├── models/
│   │   ├── events.py      # Event models
│   │   └── alerts.py      # Alert models
│   ├── services/
│   │   ├── data_generator.py
│   │   ├── elasticsearch_client.py
│   │   ├── anomaly_detector.py
│   │   └── alerting.py
│   ├── api/
│   │   └── routes/
│   │       ├── users.py
│   │       ├── events.py
│   │       ├── alerts.py
│   │       └── webhooks.py
│   └── utils/
│       └── telemetry.py
├── tests/
│   ├── test_data_generator.py
│   ├── test_anomaly_detector.py
│   └── test_api.py
└── kibana/
    └── dashboards/
```
