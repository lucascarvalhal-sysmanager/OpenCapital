# AI Finance App

Plataforma de trading com inteligência artificial — monorepo com 3 workspaces.

## Estrutura do Projeto

```
├── frontend/    # Next.js 16 + TypeScript + Tailwind CSS 4 + shadcn/ui
├── backend/     # FastAPI + SQLModel + Alembic
├── agents/      # Google ADK — agentes de IA
├── infra/       # Scripts de deploy e configuração
└── .github/     # CI/CD pipelines
```

## Pré-requisitos

- Node.js 22+
- Python 3.12+
- Docker & Docker Compose
- Redis 7.2 (via Docker)
- PostgreSQL (via Docker)

## Início Rápido

### Desenvolvimento Local (Docker Compose)

```bash
docker compose up -d
```

Isso sobe todos os serviços:
- Frontend: http://localhost:3000
- Backend: http://localhost:8000
- PostgreSQL: localhost:5432
- Redis: localhost:6379

### Desenvolvimento Individual

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

**Backend:**
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Linux/macOS
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

**Agents:**
```bash
cd agents
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

## API

- Health check: `GET /api/v1/health`
- Documentação: http://localhost:8000/docs (Swagger UI)

## Testes

```bash
# Frontend
cd frontend && npm test

# Backend
cd backend && pytest
```

## Deploy

Scripts de deploy em `infra/scripts/`:
```bash
./infra/scripts/deploy-frontend.sh
./infra/scripts/deploy-backend.sh
```
