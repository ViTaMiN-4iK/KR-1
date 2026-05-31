# UEBA Project Context

## Описание
Система обнаружения аномалий в поведении пользователей (User and Entity Behavior Analytics).

## Структура проекта
```
src/
├── main.py                    # FastAPI приложение
├── config.py                 # Конфигурация (settings)
├── models/                   # Pydantic модели
│   ├── events.py            # UserEvent, EventType
│   └── alerts.py            # Alert, WebhookConfig
├── services/                 # Бизнес-логика
│   ├── data_generator.py    # Генератор синтетических данных
│   ├── elasticsearch_client.py
│   ├── anomaly_detector.py   # ML (Isolation Forest)
│   └── alerting.py          # Telegram, Slack, Webhooks
└── api/routes/              # REST API endpoints
    ├── users.py, events.py, alerts.py, webhooks.py
```

## Запуск
```powershell
# 1. Запустить Docker (ELK Stack)
docker-compose up -d

# 2. Запустить приложение
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

## API Endpoints
- `POST /api/v1/demo/generate?num_events=1000` — генерация данных
- `POST /api/v1/demo/detect` — запуск обнаружения аномалий
- `GET /api/v1/users` — список пользователей
- `GET /api/v1/alerts` — список алертов

## Kibana
- URL: http://localhost:5601
- Data Views: `ueba_events`, `ueba_alerts`
- Индексы: `ueba_events*`, `ueba_alerts*`

## Последний коммит
- На ветке `develop`
- Последний: `c56edcb feat: initial UEBA system implementation`
