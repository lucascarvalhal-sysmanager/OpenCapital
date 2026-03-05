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

## PostgreSQL local para testes (backend)

Se quiser rodar o backend/testes localmente com Postgres (em vez de SQLite):

```bash
# 1) Subir somente o Postgres do compose
docker compose up -d db

# 2) Backend com env de Postgres
cd backend
cp .env.postgres.example .env
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 3) Aplicar migrations no Postgres
alembic upgrade head

# 4) Rodar testes backend apontando para Postgres
DATABASE_URL=postgresql+psycopg://postgres:postgres@localhost:5432/aifinance .venv/bin/pytest
```

## Conectar no Cloud SQL a partir do macOS

### Ferramentas GUI recomendadas para visualizar objetos do banco

- DBeaver Community (gratuito)
- TablePlus
- pgAdmin 4
- DataGrip

Todas funcionam bem com PostgreSQL e podem conectar em `127.0.0.1:5432` quando o Cloud SQL Proxy estiver ativo.

### Instalar Cloud SQL Proxy (macOS)

```bash
brew install cloud-sql-proxy
cloud-sql-proxy --version
```

### Rodar Cloud SQL Proxy

```bash
cloud-sql-proxy pc-open-capital-dev:us-central1:developer --port 5432
```

Mantenha esse terminal aberto enquanto usar o banco remoto localmente.

### Troubleshooting rapido: `invalid_grant` / `invalid_rapt`

Se o proxy iniciar e logo fechar com erro parecido com:

`auth: "invalid_grant" "reauth related error (invalid_rapt)"`

refaca o login do ADC (Application Default Credentials):

```bash
gcloud auth application-default revoke
gcloud auth application-default login
gcloud auth login
gcloud config set project pc-open-capital-dev
```

Valide o token ADC:

```bash
gcloud auth application-default print-access-token
```

Suba novamente o proxy (opcional com debug):

```bash
cloud-sql-proxy --debug-logs pc-open-capital-dev:us-central1:developer --port 5432
```

### Testar conexão no backend via proxy

No `backend/.env`:

```env
DATABASE_URL=postgresql+psycopg://appuser:<SENHA_URL_ENCODED>@127.0.0.1:5432/postgres
USE_FAKE_REDIS=true
```

Depois:

```bash
cd backend
source venv/bin/activate
alembic upgrade head
pytest -q
```

### Configurar cliente GUI (exemplo)

- Host: `127.0.0.1`
- Port: `5432`
- Database: `postgres` (ou o banco alvo)
- User: `appuser`
- Password: senha do `appuser`
- SSL: desabilitado (o túnel seguro já é feito pelo proxy)

## Deploy

Scripts de deploy em `infra/scripts/`:
```bash
./infra/scripts/deploy-frontend.sh
./infra/scripts/deploy-backend.sh
```

## CI/CD no GitHub (Cloud Run + Cloud SQL)

Workflows:
- `.github/workflows/backend-ci-cd.yml`
- `.github/workflows/frontend-ci-cd.yml`

Comportamento por branch:
- `pull_request` para `dev`: executa CI e faz deploy em DEV
- `push` em `dev`: executa CI e faz deploy em DEV
- `pull_request` para `main`: executa CI e tenta deploy em PRD
- `push` em `main`: executa CI e tenta deploy em PRD

Obs: enquanto PRD nao estiver provisionado, os jobs de deploy PRD fazem skip controlado (sem quebrar pipeline).

### Escopo por pasta (deploy isolado)

- Mudancas em `backend/**` disparam somente workflow backend
- Mudancas em `frontend/**` disparam somente workflow frontend

### GitHub Variables obrigatorias (DEV)

- `GCP_PROJECT_ID_DEV`
- `GCP_REGION_DEV`
- `GCP_ARTIFACT_REPOSITORY_DEV`
- `GCP_BACKEND_IMAGE_NAME`
- `GCP_FRONTEND_IMAGE_NAME`
- `GCP_CLOUD_RUN_BACKEND_SERVICE_DEV`
- `GCP_CLOUD_RUN_FRONTEND_SERVICE_DEV`
- `GCP_CLOUDSQL_INSTANCE_CONNECTION_NAME_DEV`
- `GCP_FRONTEND_URL_DEV`
- `GCP_BACKEND_URL_DEV`

### GitHub Variables obrigatorias (PRD)

- `GCP_PROJECT_ID_PRD`
- `GCP_REGION_PRD`
- `GCP_ARTIFACT_REPOSITORY_PRD`
- `GCP_CLOUD_RUN_BACKEND_SERVICE_PRD`
- `GCP_CLOUD_RUN_FRONTEND_SERVICE_PRD`
- `GCP_CLOUDSQL_INSTANCE_CONNECTION_NAME_PRD`
- `GCP_FRONTEND_URL_PRD`
- `GCP_BACKEND_URL_PRD`

### GitHub Secrets obrigatorios

- `GCP_WORKLOAD_IDENTITY_PROVIDER`
- `GCP_SERVICE_ACCOUNT_EMAIL`

### Secrets esperados no Secret Manager (projeto alvo)

Backend deploy usa:
- `database-url`
- `jwt-secret`
- `hotmart-webhook-secret`
- `hotmart-aes-key`
