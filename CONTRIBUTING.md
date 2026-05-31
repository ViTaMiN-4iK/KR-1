# UEBA Development Guide

## Prerequisites

- Python 3.11+
- Docker and Docker Compose
- Git

## Setup

1. Clone the repository
2. Create virtual environment
3. Install dependencies
4. Start infrastructure
5. Run the application

## Running Tests

```bash
pytest -v
```

## Code Style

This project uses:
- Black for formatting
- isort for import sorting
- flake8 for linting

Format your code before committing:

```bash
black src/ tests/
isort src/ tests/
flake8 src/
```

## Git Workflow

We use Git Flow:

- `main` - Production code
- `develop` - Development code
- `feature/*` - New features
- `fix/*` - Bug fixes
- `release/*` - Release branches

Create feature branches:

```bash
git checkout develop
git checkout -b feature/my-feature
```

## Docker Commands

```bash
# Start all services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down

# Rebuild
docker-compose up -d --build
```

## API Development

The API is built with FastAPI. Access the interactive docs at:

- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Adding New Endpoints

1. Add route handler in `src/api/routes/`
2. Register route in `src/main.py`
3. Add tests in `tests/`
4. Update SPEC.md

## Configuration

All settings are in `config.yaml`. Environment variables override config file settings.
