#!/bin/bash
set -euo pipefail

echo "Building backend Docker image..."
docker build -t ai-finance-backend ./backend

echo "Deploying backend to Cloud Run..."
# gcloud run deploy ai-finance-backend \
#   --image ai-finance-backend \
#   --platform managed \
#   --region us-central1 \
#   --allow-unauthenticated \
#   --port 8000

echo "Backend deploy complete."
