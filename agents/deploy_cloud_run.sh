#!/usr/bin/env bash
set -euo pipefail

usage() {
  cat <<'EOF'
Uso:
  ./deploy_cloud_run.sh <agent_dir>

Exemplo:
  ./deploy_cloud_run.sh investment_advisor

Variaveis de ambiente opcionais:
  PROJECT_ID            Projeto GCP. Default: gcloud config get-value project
  REGION                Regiao Cloud Run/Artifact Registry. Default: us-central1
  AR_REPO               Repositorio Docker no Artifact Registry. Default: agents
  SERVICE_NAME          Nome do servico Cloud Run. Default: basename(agent_dir) com "_" -> "-"
  IMAGE_TAG             Tag da imagem. Default: git short sha ou timestamp
  RUNTIME_SA            Service account do runtime Cloud Run (opcional)
  ENV_VARS              String para --set-env-vars (opcional)
  SECRETS               String para --set-secrets (opcional)
  DEPLOY_FLAGS          Flags extras para gcloud run deploy (opcional)

Notas:
  - O script espera um Dockerfile em <agent_dir>/Dockerfile.
  - O contexto de build e a raiz atual (pasta agents/).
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

AGENT_DIR="${1%/}"
if [[ ! -d "${AGENT_DIR}" ]]; then
  echo "[ERRO] Pasta nao encontrada: ${AGENT_DIR}"
  exit 1
fi

DOCKERFILE="${AGENT_DIR}/Dockerfile"
if [[ ! -f "${DOCKERFILE}" ]]; then
  echo "[ERRO] Dockerfile nao encontrado em: ${DOCKERFILE}"
  exit 1
fi

if ! command -v gcloud >/dev/null 2>&1; then
  echo "[ERRO] gcloud nao encontrado no PATH."
  exit 1
fi

if ! command -v docker >/dev/null 2>&1; then
  echo "[ERRO] docker nao encontrado no PATH."
  exit 1
fi

PROJECT_ID="${PROJECT_ID:-$(gcloud config get-value project 2>/dev/null || true)}"
if [[ -z "${PROJECT_ID}" ]]; then
  echo "[ERRO] PROJECT_ID vazio. Defina PROJECT_ID ou configure gcloud project."
  exit 1
fi

REGION="${REGION:-us-central1}"
AR_REPO="${AR_REPO:-agents}"

agent_base="$(basename "${AGENT_DIR}")"
default_service_name="${agent_base//_/-}"
SERVICE_NAME="${SERVICE_NAME:-${default_service_name}}"

if git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  default_tag="$(git rev-parse --short HEAD)"
else
  default_tag="$(date +%Y%m%d-%H%M%S)"
fi
IMAGE_TAG="${IMAGE_TAG:-${default_tag}}"

IMAGE_URI="${REGION}-docker.pkg.dev/${PROJECT_ID}/${AR_REPO}/${SERVICE_NAME}:${IMAGE_TAG}"

if [[ -z "${ENV_VARS:-}" ]]; then
  ENV_VARS="GOOGLE_GENAI_USE_VERTEXAI=True,GOOGLE_CLOUD_PROJECT=${PROJECT_ID},GOOGLE_CLOUD_LOCATION=global"
fi

echo "[INFO] Agent dir   : ${AGENT_DIR}"
echo "[INFO] Dockerfile  : ${DOCKERFILE}"
echo "[INFO] Project     : ${PROJECT_ID}"
echo "[INFO] Region      : ${REGION}"
echo "[INFO] AR repo     : ${AR_REPO}"
echo "[INFO] Service     : ${SERVICE_NAME}"
echo "[INFO] Image       : ${IMAGE_URI}"

echo "[STEP] Habilitando APIs necessarias..."
gcloud services enable \
  run.googleapis.com \
  artifactregistry.googleapis.com \
  cloudbuild.googleapis.com \
  secretmanager.googleapis.com \
  --project "${PROJECT_ID}" >/dev/null

echo "[STEP] Garantindo repositorio Artifact Registry..."
gcloud artifacts repositories create "${AR_REPO}" \
  --repository-format=docker \
  --location="${REGION}" \
  --description="Agents images" \
  --project "${PROJECT_ID}" >/dev/null 2>&1 || true

echo "[STEP] Configurando auth Docker no Artifact Registry..."
gcloud auth configure-docker "${REGION}-docker.pkg.dev" --quiet >/dev/null

echo "[STEP] Build da imagem..."
docker build -f "${DOCKERFILE}" -t "${IMAGE_URI}" .

echo "[STEP] Push da imagem..."
docker push "${IMAGE_URI}"

echo "[STEP] Deploy no Cloud Run..."
deploy_cmd=(
  gcloud run deploy "${SERVICE_NAME}"
  --image "${IMAGE_URI}"
  --project "${PROJECT_ID}"
  --region "${REGION}"
  --platform managed
  --set-env-vars "${ENV_VARS}"
)

if [[ -n "${RUNTIME_SA:-}" ]]; then
  deploy_cmd+=(--service-account "${RUNTIME_SA}")
fi

if [[ -n "${SECRETS:-}" ]]; then
  deploy_cmd+=(--set-secrets "${SECRETS}")
fi

if [[ -n "${DEPLOY_FLAGS:-}" ]]; then
  # shellcheck disable=SC2206
  extra_flags=( ${DEPLOY_FLAGS} )
  deploy_cmd+=("${extra_flags[@]}")
fi

"${deploy_cmd[@]}"

echo "[OK] Deploy concluido para ${SERVICE_NAME}"
