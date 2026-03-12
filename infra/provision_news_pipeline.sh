#!/usr/bin/env bash
set -euo pipefail

# ──────────────────────────────────────────────────────────────────────────────
# Provisiona o pipeline de notícias do KlariFeed:
#   1. Habilita APIs necessárias
#   2. Cria a Service Account do pipeline (se não existir)
#   3. Concede as permissões necessárias à SA
#   4. Faz deploy do Cloud Workflow (news_pipeline_workflow.yaml)
#   5. Cria o Cloud Scheduler job que dispara o workflow
#
# Uso:
#   ./provision_news_pipeline.sh
#
# Variáveis de ambiente obrigatórias:
#   PROJECT_ID   — ID do projeto GCP
#
# Variáveis de ambiente opcionais:
#   REGION       — Região. Default: us-central1
#   SCHEDULE     — Cron do scheduler. Default: "0 6,8,10,14,16,18 * * 1-5"
#   TIMEZONE     — Timezone do scheduler. Default: America/Sao_Paulo
# ──────────────────────────────────────────────────────────────────────────────

PROJECT_ID="${PROJECT_ID:-$(gcloud config get-value project 2>/dev/null || true)}"
if [[ -z "${PROJECT_ID}" ]]; then
  echo "[ERRO] PROJECT_ID vazio. Defina PROJECT_ID ou configure gcloud project."
  exit 1
fi

REGION="${REGION:-us-central1}"
SCHEDULE="${SCHEDULE:-0 6,11,18 * * 1-5}"
TIMEZONE="${TIMEZONE:-America/Sao_Paulo}"

WORKFLOW_NAME="news-pipeline"
WORKFLOW_SA="news-workflow-sa"
PIPELINE_SA="news-pipeline-sa"
SCHEDULER_JOB="news-pipeline-trigger"
WORKFLOW_FILE="$(dirname "$0")/workflows/news_pipeline_workflow.yaml"

echo "[INFO] Project  : ${PROJECT_ID}"
echo "[INFO] Region   : ${REGION}"
echo "[INFO] Schedule : ${SCHEDULE} (${TIMEZONE})"
echo ""

# ── 1. APIs ───────────────────────────────────────────────────────────────────
echo "[STEP 1/5] Habilitando APIs..."
gcloud services enable \
  run.googleapis.com \
  workflows.googleapis.com \
  workflowexecutions.googleapis.com \
  cloudscheduler.googleapis.com \
  artifactregistry.googleapis.com \
  secretmanager.googleapis.com \
  --project "${PROJECT_ID}"

# O service agent do Workflows precisa ser provisionado explicitamente logo após
# a ativação da API — sem isso o deploy do workflow falha com FAILED_PRECONDITION.
echo "[INFO] Provisionando service agent do Workflows..."
gcloud beta services identity create \
  --service=workflows.googleapis.com \
  --project "${PROJECT_ID}" >/dev/null 2>&1 || true

# ── 2. Service Accounts ───────────────────────────────────────────────────────
echo "[STEP 2/5] Criando Service Accounts..."

# SA dos jobs (executa extrator e curator)
if ! gcloud iam service-accounts describe \
    "${PIPELINE_SA}@${PROJECT_ID}.iam.gserviceaccount.com" \
    --project "${PROJECT_ID}" >/dev/null 2>&1; then
  gcloud iam service-accounts create "${PIPELINE_SA}" \
    --display-name "KlariFeed News Pipeline Jobs" \
    --project "${PROJECT_ID}"
  echo "[INFO] SA criada: ${PIPELINE_SA}"
else
  echo "[INFO] SA já existe: ${PIPELINE_SA}"
fi

# SA do workflow (invoca os jobs e é usada pelo scheduler)
if ! gcloud iam service-accounts describe \
    "${WORKFLOW_SA}@${PROJECT_ID}.iam.gserviceaccount.com" \
    --project "${PROJECT_ID}" >/dev/null 2>&1; then
  gcloud iam service-accounts create "${WORKFLOW_SA}" \
    --display-name "KlariFeed News Workflow Invoker" \
    --project "${PROJECT_ID}"
  echo "[INFO] SA criada: ${WORKFLOW_SA}"
else
  echo "[INFO] SA já existe: ${WORKFLOW_SA}"
fi

# ── 3. Permissões ─────────────────────────────────────────────────────────────
echo "[STEP 3/5] Concedendo permissões..."

# Pipeline SA: leitura/escrita no Firestore + Vertex AI
for role in \
  "roles/datastore.user" \
  "roles/aiplatform.user"; do
  gcloud projects add-iam-policy-binding "${PROJECT_ID}" \
    --member "serviceAccount:${PIPELINE_SA}@${PROJECT_ID}.iam.gserviceaccount.com" \
    --role "${role}" \
    --condition None \
    --quiet
done

# Workflow SA: executar Cloud Run Jobs (run.jobs.run, run.operations.get,
# run.executions.get) + executar Workflows
for role in \
  "roles/run.developer" \
  "roles/workflows.invoker"; do
  gcloud projects add-iam-policy-binding "${PROJECT_ID}" \
    --member "serviceAccount:${WORKFLOW_SA}@${PROJECT_ID}.iam.gserviceaccount.com" \
    --role "${role}" \
    --condition None \
    --quiet
done

echo "[INFO] Permissões aplicadas."

# ── 4. Cloud Workflow ─────────────────────────────────────────────────────────
echo "[STEP 4/5] Fazendo deploy do Cloud Workflow..."

if gcloud workflows describe "${WORKFLOW_NAME}" \
    --location "${REGION}" \
    --project "${PROJECT_ID}" >/dev/null 2>&1; then
  gcloud workflows deploy "${WORKFLOW_NAME}" \
    --source "${WORKFLOW_FILE}" \
    --location "${REGION}" \
    --service-account "${WORKFLOW_SA}@${PROJECT_ID}.iam.gserviceaccount.com" \
    --project "${PROJECT_ID}"
  echo "[INFO] Workflow atualizado: ${WORKFLOW_NAME}"
else
  gcloud workflows deploy "${WORKFLOW_NAME}" \
    --source "${WORKFLOW_FILE}" \
    --location "${REGION}" \
    --service-account "${WORKFLOW_SA}@${PROJECT_ID}.iam.gserviceaccount.com" \
    --project "${PROJECT_ID}"
  echo "[INFO] Workflow criado: ${WORKFLOW_NAME}"
fi

WORKFLOW_URI="https://workflowexecutions.googleapis.com/v1/projects/${PROJECT_ID}/locations/${REGION}/workflows/${WORKFLOW_NAME}/executions"

# ── 5. Cloud Scheduler ────────────────────────────────────────────────────────
echo "[STEP 5/5] Configurando Cloud Scheduler..."

if gcloud scheduler jobs describe "${SCHEDULER_JOB}" \
    --location "${REGION}" \
    --project "${PROJECT_ID}" >/dev/null 2>&1; then
  gcloud scheduler jobs update http "${SCHEDULER_JOB}" \
    --schedule "${SCHEDULE}" \
    --time-zone "${TIMEZONE}" \
    --uri "${WORKFLOW_URI}" \
    --message-body "{}" \
    --oauth-service-account-email "${WORKFLOW_SA}@${PROJECT_ID}.iam.gserviceaccount.com" \
    --location "${REGION}" \
    --project "${PROJECT_ID}"
  echo "[INFO] Scheduler atualizado: ${SCHEDULER_JOB}"
else
  gcloud scheduler jobs create http "${SCHEDULER_JOB}" \
    --schedule "${SCHEDULE}" \
    --time-zone "${TIMEZONE}" \
    --uri "${WORKFLOW_URI}" \
    --message-body "{}" \
    --oauth-service-account-email "${WORKFLOW_SA}@${PROJECT_ID}.iam.gserviceaccount.com" \
    --location "${REGION}" \
    --project "${PROJECT_ID}"
  echo "[INFO] Scheduler criado: ${SCHEDULER_JOB}"
fi

# ── Resumo ────────────────────────────────────────────────────────────────────
echo ""
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║              Pipeline provisionado com sucesso!              ║"
echo "╠══════════════════════════════════════════════════════════════╣"
echo "║  Workflow   : ${WORKFLOW_NAME}"
echo "║  Scheduler  : ${SCHEDULER_JOB}"
echo "║  Schedule   : ${SCHEDULE} (${TIMEZONE})"
echo "║  Região     : ${REGION}"
echo "╠══════════════════════════════════════════════════════════════╣"
echo "║  Próximos passos:                                            ║"
echo "║  1. Deploy dos jobs (se ainda não feito):                    ║"
echo "║     cd jobs && ./deploy_cloud_run_job.sh financial_news_extractor"
echo "║     cd agents && ./deploy_cloud_run_job.sh financial_news_curator"
echo "║  2. Teste manual do pipeline:                                ║"
echo "║     gcloud workflows run ${WORKFLOW_NAME} --location ${REGION} --project ${PROJECT_ID}"
echo "╚══════════════════════════════════════════════════════════════╝"
