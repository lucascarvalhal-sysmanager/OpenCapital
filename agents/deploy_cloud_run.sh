#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
Uso:
  ./deploy_cloud_run.sh <agent_dir>

Exemplo:
  ./deploy_cloud_run.sh investment_advisor

Variaveis de ambiente opcionais:
  PROJECT_ID            Projeto GCP.
  REGION                Regiao Cloud Run/Artifact Registry. Default: us-central1
  AR_REPO               Repositorio Docker no Artifact Registry. Default: agents
  SERVICE_NAME          Nome do servico Cloud Run. Default: basename(agent_dir) formatado
  IMAGE_TAG             Tag da imagem. Default: git short sha ou timestamp
  RUNTIME_SA            Service account do runtime Cloud Run
  ENV_VARS              String para --set-env-vars (Use | como separador)
  SECRETS               String para --set-secrets (Use | como separador)
  CPU                   CPU limit (ex: 1, 2). Default: 1
  MEMORY                Memory limit (ex: 512Mi, 2Gi). Default: 1Gi
  TIMEOUT               Timeout (ex: 5m). Default: 5m
  DEPLOY_FLAGS          Flags extras para gcloud run deploy
EOF
}

if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
  usage
  exit 0
fi

if [[ $# -lt 1 ]]; then
  echo "[ERRO] Informe a pasta do agente."
  usage
  exit 1
fi

# Garante que o contexto seja sempre a raiz /agents
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

AGENT_DIR="${1%/}"
if [[ ! -d "${AGENT_DIR}" ]]; then
  echo "[ERRO] Pasta nao encontrada: ${AGENT_DIR}"
  exit 1
fi

PROJECT_ID="${PROJECT_ID:-$(gcloud config get-value project 2>/dev/null || true)}"
if [[ -z "${PROJECT_ID}" ]]; then
  echo "[ERRO] PROJECT_ID vazio. Defina PROJECT_ID."
  exit 1
fi

REGION="${REGION:-us-central1}"
AR_REPO="${AR_REPO:-agents}"
CPU="${CPU:-1}"
MEMORY="${MEMORY:-1Gi}"
TIMEOUT="${TIMEOUT:-5m}"

# Formata o nome do servico se nao for provido
agent_base="$(basename "${AGENT_DIR}")"
default_service_name="${agent_base//_/-}"
SERVICE_NAME="${SERVICE_NAME:-${default_service_name}}"

if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  IMAGE_TAG="${IMAGE_TAG:-$(git rev-parse --short HEAD)}"
else
  IMAGE_TAG="${IMAGE_TAG:-manual}"
fi

IMAGE_URI="${REGION}-docker.pkg.dev/${PROJECT_ID}/${AR_REPO}/${SERVICE_NAME}:${IMAGE_TAG}"

echo "[INFO] Service     : ${SERVICE_NAME}"
echo "[INFO] Resources   : CPU=${CPU}, MEM=${MEMORY}, TO=${TIMEOUT}"

echo "[STEP] Build da imagem (Contexto: agents/)..."
docker build -f "${AGENT_DIR}/Dockerfile" -t "${IMAGE_URI}" .

echo "[STEP] Push da imagem..."
docker push "${IMAGE_URI}"

# Prepara variaveis com delimitador ^|^ igual ao CI/CD
FINAL_ENV="^|^GOOGLE_CLOUD_PROJECT=${PROJECT_ID}"
if [[ -n "${ENV_VARS:-}" ]]; then
  FINAL_ENV="${FINAL_ENV}|${ENV_VARS}"
else
  FINAL_ENV="${FINAL_ENV}|GOOGLE_GENAI_USE_VERTEXAI=True|GOOGLE_CLOUD_LOCATION=global"
fi

echo "[STEP] Deploy no Cloud Run..."
deploy_cmd=(
  gcloud run deploy "${SERVICE_NAME}"
  --image "${IMAGE_URI}"
  --project "${PROJECT_ID}"
  --region "${REGION}"
  --platform managed
  --cpu "${CPU}"
  --memory "${MEMORY}"
  --timeout "${TIMEOUT}"
  --set-env-vars "${FINAL_ENV}"
)

if [[ -n "${RUNTIME_SA:-}" ]]; then
  deploy_cmd+=(--service-account "${RUNTIME_SA}")
fi

if [[ -n "${SECRETS:-}" ]]; then
  deploy_cmd+=(--set-secrets "^|^${SECRETS}")
fi

if [[ -n "${DEPLOY_FLAGS:-}" ]]; then
  # shellcheck disable=SC2206
  extra_flags=( ${DEPLOY_FLAGS} )
  deploy_cmd+=("${extra_flags[@]}")
fi

"${deploy_cmd[@]}"
echo "[OK] Deploy concluido para ${SERVICE_NAME}"
