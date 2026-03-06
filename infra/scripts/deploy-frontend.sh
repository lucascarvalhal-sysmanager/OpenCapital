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
require_env API_URL
require_env RUNTIME_SA

case "$API_URL" in
  TBD|http://localhost:8000|http://127.0.0.1:8000)
    echo "Invalid API_URL: ${API_URL}"
    exit 1
    ;;
esac

TAG="${IMAGE_TAG:-$(git rev-parse --short HEAD)}"
IMAGE_URI="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPOSITORY}/${IMAGE_NAME}:${TAG}"
LATEST_URI="${REGION}-docker.pkg.dev/${PROJECT_ID}/${REPOSITORY}/${IMAGE_NAME}:latest"

echo "Deploying frontend to Cloud Run"
echo "Project: ${PROJECT_ID}"
echo "Region: ${REGION}"
echo "Service: ${SERVICE}"
echo "Image: ${IMAGE_URI}"
echo "Dry-run: ${DRY_RUN}"

run gcloud auth configure-docker "${REGION}-docker.pkg.dev" --quiet
run docker build --build-arg NEXT_PUBLIC_API_URL="${API_URL}" -t "${IMAGE_URI}" ./frontend
run docker push "${IMAGE_URI}"
run docker tag "${IMAGE_URI}" "${LATEST_URI}"
run docker push "${LATEST_URI}"

run gcloud run deploy "${SERVICE}" \
  --project "${PROJECT_ID}" \
  --region "${REGION}" \
  --platform managed \
  --image "${IMAGE_URI}" \
  --allow-unauthenticated \
  --service-account "${RUNTIME_SA}" \
  --set-env-vars "NEXT_PUBLIC_API_URL=${API_URL},API_BASE_URL=${API_URL}"

if [[ "$DRY_RUN" == "false" ]]; then
  URL=$(gcloud run services describe "${SERVICE}" --project "${PROJECT_ID}" --region "${REGION}" --format='value(status.url)')
  echo "Frontend deployed: ${URL}"
fi
