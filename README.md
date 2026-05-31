# UEBA System - User and Entity Behavior Analytics

Система обнаружения аномалий в поведении пользователей (UEBA).

## Overview

UEBA - это система для обнаружения аномалий в поведении пользователей, которая анализирует логи событий и выявляет подозрительную активность с помощью машинного обучения.

### Key Features

- **Синтетическая генерация данных** - создание реалистичных профилей пользователей и событий
- **ML-обнаружение аномалий** - использование Isolation Forest для выявления отклонений
- **Гибкая система оповещений** - Telegram, Slack, веб-хуки
- **Визуализация в Kibana** - готовые дашборды для анализа

## Architecture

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

## Quick Start

### 1. Start Infrastructure

```bash
# Start ELK Stack
docker-compose up -d elasticsearch kibana

# Wait for services to be ready
docker-compose ps
```

### 2. Install Dependencies

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
.\venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt
```

### 3. Run the Application

```bash
# Start FastAPI server
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

### 4. Access Services

- **API**: http://localhost:8000
- **Swagger Docs**: http://localhost:8000/docs
- **Kibana**: http://localhost:5601

## API Endpoints

### Events

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/events` | List events with filters |
| GET | `/api/v1/events/{event_id}` | Get event by ID |
| POST | `/api/v1/events` | Create new event |

### Alerts

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/alerts` | List alerts with filters |
| GET | `/api/v1/alerts/{alert_id}` | Get alert by ID |
| PUT | `/api/v1/alerts/{alert_id}/acknowledge` | Acknowledge alert |

### Users

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/users` | List all users |
| GET | `/api/v1/users/{user_id}` | Get user details |
| GET | `/api/v1/users/{user_id}/profile` | Get behavior profile |

### Webhooks

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/webhooks` | List webhooks |
| POST | `/api/v1/webhooks` | Create webhook |
| DELETE | `/api/v1/webhooks/{webhook_id}` | Delete webhook |

### Demo Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/demo/generate` | Generate demo data |
| POST | `/api/v1/demo/detect` | Run anomaly detection |

## Configuration

All configuration is managed via `config.yaml`:

```yaml
elasticsearch:
  hosts:
    - "http://localhost:9200"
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
```

## Development

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/test_data_generator.py
```

### Security Analysis

```bash
# Run security checks
./scripts/security_check.sh  # Linux/Mac
scripts\security_check.bat    # Windows
```

## Project Structure

```
ueba-system/
├── docker-compose.yml      # ELK Stack configuration
├── Dockerfile              # Python application container
├── requirements.txt        # Python dependencies
├── config.yaml            # Application configuration
├── SPEC.md                # System specification
├── README.md              # This file
├── src/
│   ├── main.py            # FastAPI application
│   ├── config.py          # Configuration management
│   ├── models/            # Pydantic models
│   │   ├── events.py
│   │   └── alerts.py
│   ├── services/          # Business logic
│   │   ├── data_generator.py
│   │   ├── elasticsearch_client.py
│   │   ├── anomaly_detector.py
│   │   └── alerting.py
│   ├── api/               # REST API
│   │   ├── dependencies.py
│   │   └── routes/
│   │       ├── users.py
│   │       ├── events.py
│   │       ├── alerts.py
│   │       └── webhooks.py
│   └── utils/
│       └── telemetry.py
├── tests/                 # Unit tests
│   ├── test_data_generator.py
│   ├── test_anomaly_detector.py
│   └── test_api.py
├── kibana/
│   └── dashboards/        # Kibana saved objects
├── scripts/               # Utility scripts
└── security/             # Security reports
```

## Anomaly Types

The system detects the following types of anomalies:

- `unusual_time` - Activity outside normal working hours
- `unusual_location` - Access from unexpected location
- `unusual_volume` - Unusual data transfer volumes
- `unusual_behavior` - Deviation from typical patterns
- `off_hours_access` - Access during night/weekend
- `mass_download` - Large data downloads
- `new_location` - First-time access from location
- `rapid_action` - Unusually fast sequence of actions

## Alert Severity Levels

| Level | Threshold | Description |
|-------|-----------|-------------|
| LOW | 0.0 - 0.3 | Minor deviation, monitor |
| MEDIUM | 0.3 - 0.5 | Moderate risk, investigate |
| HIGH | 0.5 - 0.7 | Significant risk, action required |
| CRITICAL | 0.7 - 1.0 | Critical threat, immediate action |

## Technology Stack

| Component | Technology |
|-----------|------------|
| API Framework | FastAPI + Pydantic V2 |
| Data Storage | Elasticsearch |
| ML | scikit-learn (Isolation Forest) |
| Data Processing | pandas, numpy |
| Containerization | Docker, Docker Compose |
| Visualization | Kibana |
| Testing | pytest |

## License

MIT License
