set -e

PROJECT_ID=$(gcloud config get-value project)
REGION="europe-west1"
SERVICE_NAME="creator-sponsorship-scout"

echo "Deploying to project: $PROJECT_ID"
echo "Region: $REGION"


gcloud run deploy "$SERVICE_NAME" \
    --project "$PROJECT_ID" \
    --source . \
    --region "$REGION" \
    --set-env-vars "GOOGLE_CLOUD_PROJECT=$PROJECT_ID,GOOGLE_CLOUD_LOCATION=$REGION,GOOGLE_GENAI_USE_VERTEXAI=TRUE,YOUTUBE_API_KEY=$YOUTUBE_API_KEY" \
    --allow-unauthenticated \
    --memory 1Gi \
    --timeout 300

echo ""
echo "Deployment complete! Submit the Cloud Run URL above."
