#!/bin/bash
set -e

# ============================================================
# Deploy AI Account Manager to Google Cloud Run
# ============================================================
# Prerequisites:
#   1. gcloud CLI installed and authenticated
#   2. A GCP project with billing enabled
#   3. Cloud Run API enabled
#   4. Your OpenAI API key
# ============================================================

# Configuration — EDIT THESE
PROJECT_ID="${GCP_PROJECT_ID:-gen-lang-client-0920710732}"
REGION="us-central1"
SERVICE_NAME="ai-account-manager"
IMAGE_NAME="gcr.io/${PROJECT_ID}/${SERVICE_NAME}"

echo "============================================"
echo "  Deploying AI Account Manager to Cloud Run"
echo "============================================"
echo "Project:  $PROJECT_ID"
echo "Region:   $REGION"
echo "Service:  $SERVICE_NAME"
echo ""

# Step 1: Set project
echo "[1/5] Setting GCP project..."
gcloud config set project "$PROJECT_ID"

# Step 2: Enable required APIs
echo "[2/5] Enabling APIs..."
gcloud services enable run.googleapis.com containerregistry.googleapis.com cloudbuild.googleapis.com

# Step 3: Build the container
echo "[3/5] Building container image..."
gcloud builds submit --tag "$IMAGE_NAME" .

# Step 4: Deploy to Cloud Run
echo "[4/5] Deploying to Cloud Run..."
gcloud run deploy "$SERVICE_NAME" \
  --image "$IMAGE_NAME" \
  --region "$REGION" \
  --platform managed \
  --allow-unauthenticated \
  --set-env-vars "OPENAI_API_KEY=${OPENAI_API_KEY}" \
  --memory 1Gi \
  --cpu 1 \
  --timeout 300 \
  --concurrency 80 \
  --min-instances 0 \
  --max-instances 10

# Step 5: Get the URL
echo "[5/5] Getting service URL..."
SERVICE_URL=$(gcloud run services describe "$SERVICE_NAME" --region "$REGION" --format 'value(status.url)')

echo ""
echo "============================================"
echo "  DEPLOYMENT COMPLETE"
echo "============================================"
echo "Service URL: $SERVICE_URL"
echo ""
echo "Endpoints:"
echo "  GET  $SERVICE_URL/          — Service info"
echo "  GET  $SERVICE_URL/docs      — API documentation"
echo "  GET  $SERVICE_URL/agents    — Agent states"
echo "  POST $SERVICE_URL/run       — Run objective"
echo "  POST $SERVICE_URL/account/health      — Account health"
echo "  POST $SERVICE_URL/account/playbook    — Run playbook"
echo "  POST $SERVICE_URL/account/diagnostics — Diagnostics"
echo "  POST $SERVICE_URL/qbr/generate        — Generate QBR"
echo "  POST $SERVICE_URL/qbr/rag-status      — RAG status"
echo "  POST $SERVICE_URL/gtm/leads           — Generate leads"
echo "  POST $SERVICE_URL/gtm/full-cycle      — Full GTM cycle"
echo "============================================"
