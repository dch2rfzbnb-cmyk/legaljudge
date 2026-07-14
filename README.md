# LegalJudge

AI-powered legal document analysis platform. Upload contracts and legal documents — get structured risk analysis, clause summaries, and recommendations.

## Stack

- **Backend**: FastAPI + PostgreSQL (pgvector) + Redis + ClickHouse
- **Frontend**: React + TypeScript + Vite
- **AI**: Anthropic Claude via Temporal workflow orchestration
- **Infrastructure**: Docker Compose, Kafka, MinIO, Temporal

## Run

```bash
cp .env.example .env   # fill in API keys
docker compose up -d
```

Services:
- Frontend: http://localhost:3000
- Backend API: http://localhost:8000
- Temporal UI: http://localhost:8888

## Architecture

```
legaljudge/
├── backend/     # FastAPI + Temporal workers
├── frontend/    # React SPA
└── docker-compose.yml
```
