#!/bin/bash
set -euo pipefail

DRY_RUN=false
if [[ "${1:-}" == "--dry-run" ]]; then
  DRY_RUN=true
fi

require_cmd() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Missing required command: $1"
    exit 1
  fi
}

require_env() {
  local key="$1"
  if [[ -z "${!key:-}" ]]; then
    echo "Missing required environment variable: ${key}"
    exit 1
  fi
}

run() {
  echo "+ $*"
  if [[ "$DRY_RUN" == "false" ]]; then
    "$@"
  fi
}

require_cmd docker
require_cmd gcloud
require_cmd git

require_env PROJECT_ID
require_env REGION
require_env REPOSITORY
require_env IMAGE_NAME
require_env SERVICE
require_env FRONTEND_URL
require_env RUNTIME_SA

if [[ "$FRONTEND_URL" == "TBD" ]]; then
  echo "Invalid FRONTEND_URL: ${FRONTEND_URL}"
  exit 1
fi

FIREBASE_SERVICE_ACCOUNT_SECRET_NAME="${FIREBASE_SERVICE_ACCOUNT_SECRET_NAME:-firebase-service-account}"
HOTMART_WEBHOOK_SECRET_NAME="${HOTMART_WEBHOOK_SECRET_NAME:-hotmart-webhook-secret}"
HOTMART_AES_SECRET_NAME="${HOTMART_AES_SECRET_NAME:-hotmart-aes-key}"
PANDA_VIDEO_API_KEY_SECRET_NAME="${PANDA_VIDEO_API_KEY_SECRET_NAME:-panda-video-api-key}"

TAG="${IMAGE_TAG:-$(git rev-parse --short HEAD)}"
IMAGE_URI="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPOSITORY}/${IMAGE_NAME}:${TAG}"
LATEST_URI="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPOSITORY}/${IMAGE_NAME}:latest"

echo "Deploying backend to Cloud Run"
echo "Project: ${PROJECT_ID}"
echo "Region: ${REGION}"
echo "Service: ${SERVICE}"
echo "Image: ${IMAGE_URI}"
echo "Dry-run: ${DRY_RUN}"

run gcloud auth configure-docker "${REGION}-docker.pkg.dev" --quiet
run docker build -t "${IMAGE_URI}" ./backend
run docker push "${IMAGE_URI}"
run docker tag "${IMAGE_URI}" "${LATEST_URI}"
run docker push "${LATEST_URI}"

SECRETS="FIREBASE_SERVICE_ACCOUNT_JSON=${FIREBASE_SERVICE_ACCOUNT_SECRET_NAME}:latest,HOTMART_WEBHOOK_SECRET=${HOTMART_WEBHOOK_SECRET_NAME}:latest,HOTMART_DATA_ENCRYPTION_KEY=${HOTMART_AES_SECRET_NAME}:latest,PANDA_VIDEO_API_KEY=${PANDA_VIDEO_API_KEY_SECRET_NAME}:latest"

run gcloud run deploy "${SERVICE}" \
  --project "${PROJECT_ID}" \
  --region "${REGION}" \
  --platform managed \
  --image "${IMAGE_URI}" \
  --allow-unauthenticated \
  --port 8080 \
  --service-account "${RUNTIME_SA}" \
  --set-env-vars "ENVIRONMENT=production,FRONTEND_URL=${FRONTEND_URL}" \
  --set-secrets "${SECRETS}"

if [[ "$DRY_RUN" == "false" ]]; then
  URL=$(gcloud run services describe "${SERVICE}" --project "${PROJECT_ID}" --region "${REGION}" --format='value(status.url)')
  echo "Backend deployed: ${URL}"
  echo "Running health check..."
  curl -fsSL "${URL}/api/v1/health" >/dev/null
  echo "Health check passed"
fi
