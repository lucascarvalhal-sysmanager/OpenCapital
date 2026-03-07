# AI Finance App

Plataforma de trading com inteligencia artificial em monorepo com 2 workspaces: `frontend` e `backend`.

## Estrutura

```
ai-finance-app/
├── frontend/                      # Next.js 16 + TypeScript + Tailwind CSS 4
├── backend/                       # FastAPI + Firebase Admin SDK
├── firebase/                      # Firestore/Storage rules + emuladores
├── infra/                         # Scripts de deploy
├── _bmad-output/implementation-artifacts/
└── .github/workflows/
```

## Pre-requisitos

- Node.js 22+
- Python 3.12+
- Docker e Docker Compose
- Firebase CLI (`firebase-tools`)

## Setup rapido

### 1) Frontend

```bash
cd frontend
npm install
npm run dev
```

Comandos tecnicos:

```bash
npm run lint
npm run type-check
npm run build
```

### 2) Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Comandos tecnicos:

```bash
ruff check app tests
pytest
```

### 3) Firebase Emulators (Auth + Firestore + Storage)

Comando unico reproducivel:

```bash
./firebase/start-emulators.sh
```

Portas padrao:

- Emulator UI: `http://localhost:4000`
- Auth: `localhost:9099`
- Firestore: `localhost:8080`
- Storage: `localhost:9199`

Opcional: copie `firebase/.firebaserc.example` para `firebase/.firebaserc` e configure o projeto.

## Docker Compose (frontend + backend)

```bash
docker compose up --build
```

Servicos:

- Frontend: `http://localhost:3000`
- Backend: `http://localhost:8000`

## API

- Health check: `GET /api/v1/health`
- Endpoint de contrato de erro controlado: `GET /api/v1/error-test`

Formato padrao de sucesso:

```json
{
  "data": { "status": "ok" },
  "meta": {
    "timestamp": "2026-03-06T12:00:00+00:00",
    "request_id": "uuid"
  }
}
```

Formato padrao de erro:

```json
{
  "error": {
    "code": "TEST_ERROR",
    "detail": "Controlled error"
  },
  "meta": {
    "timestamp": "2026-03-06T12:00:00+00:00",
    "request_id": "uuid"
  }
}
```

## Seguranca baseline

- CORS com origem explicita por `FRONTEND_URL` (sem wildcard em producao)
- Middleware com `request_id` por requisicao
- Logging estruturado JSON com sanitizacao de headers sensiveis
- Headers HTTP de seguranca no backend (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `X-XSS-Protection`)
- Segredos em `.env` (nao versionado); somente `.env.example` versionado

## Deploy

Deploy realizado exclusivamente via pipelines do GitHub Actions:

- `.github/workflows/frontend-ci-cd.yml`
- `.github/workflows/backend-ci-cd.yml`

Variaveis obrigatorias para deploy (GitHub Environment Vars):

- Frontend: `NEXT_PUBLIC_FIREBASE_API_KEY_*`, `NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN_*`, `NEXT_PUBLIC_FIREBASE_PROJECT_ID_*`, `NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET_*`, `NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID_*`, `NEXT_PUBLIC_FIREBASE_APP_ID_*`
- Backend: `FRONTEND_URL`, `FIREBASE_PROJECT_ID`, `FIREBASE_STORAGE_BUCKET`

Secrets obrigatorios (GitHub/Secret Manager):

- `FIREBASE_CREDENTIALS_JSON`
- `HOTMART_WEBHOOK_SECRET` / `HOTMART_HOTTOK_SECRET`
