#!/bin/zsh
# Deploy Torrent to Cloud Run. Run from the torrent folder:  ./deploy.sh
# Reads GEMINI_API_KEY, GEMINI_MODEL, SENSOR_TOKEN, PACKED_COUNT from .env (never uploaded).
set -e
set -a; source .env; set +a

gcloud run deploy torrent \
  --source . \
  --region asia-southeast1 \
  --allow-unauthenticated \
  --min-instances 1 \
  --max-instances 1 \
  --no-cpu-throttling \
  --memory 512Mi \
  --set-env-vars "GEMINI_API_KEY=$GEMINI_API_KEY,GEMINI_MODEL=$GEMINI_MODEL,SENSOR_TOKEN=$SENSOR_TOKEN,PACKED_COUNT=$PACKED_COUNT"
