# Clinic AI Assistant Backend

This repository contains the backend scaffold for the Clinic AI Assistant project. It is built with [FastAPI](https://fastapi.tiangolo.com/) and is designed to orchestrate AI-driven clinical conversations, integrate with messaging channels, and interact with external data sources.

## Project Structure

```
backend/
├── api/
├── cache/
├── channels/
├── config/
├── core/
├── db/
├── services/
├── testing/
└── utils/
knowledge/
```

Each directory holds a specific responsibility (API dependencies, caching, business services, etc.) so future development can plug into the scaffold cleanly.

## Prerequisites

- Python 3.11+
- PostgreSQL with an accessible database URL
- Redis instance for caching and task coordination

## Getting Started

1. **Create and activate a virtual environment**

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```

2. **Install dependencies**

   ```bash
   pip install -r requirements.txt
   ```

3. **Configure environment variables**

   ```bash
   cp .env.example .env
   # Edit .env with your service credentials and URLs
   ```

4. **Apply database migrations**

   Once Alembic migrations are defined, run:

   ```bash
    alembic upgrade head
   ```

5. **Start the development server**

   ```bash
   uvicorn backend.main:app --reload
   ```

The server exposes a `/health` endpoint that returns `200 OK` when the application is running.

## Running Tests

Execute the test suite with:

```bash
pytest
```

## Next Steps

- Implement domain-specific services inside `backend/services`.
- Add API routers and integrate external channels under `backend/channels`.
- Configure Alembic migrations to evolve the database schema over time.

With this scaffold in place you can iteratively expand the backend to support the clinic AI assistant use cases.
