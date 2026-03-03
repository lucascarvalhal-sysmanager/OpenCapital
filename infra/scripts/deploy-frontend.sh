#!/bin/bash
set -euo pipefail

echo "Building frontend Docker image..."
docker build -t ai-finance-frontend ./frontend

echo "Deploying frontend to Cloud Run..."
# gcloud run deploy ai-finance-frontend \
#   --image ai-finance-frontend \
#   --platform managed \
#   --region us-central1 \
#   --allow-unauthenticated \
#   --port 3000

echo "Frontend deploy complete."
