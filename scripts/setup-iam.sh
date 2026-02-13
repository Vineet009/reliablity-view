#!/bin/bash

# SLO Monitoring System - IAM Setup Script
# This script configures IAM permissions for the backend service account
# to access SLO data from 10 monitored GCP projects.

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}═══════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}   SLO Monitoring System - IAM Configuration Script${NC}"
echo -e "${GREEN}═══════════════════════════════════════════════════════════${NC}\n"

# Check if required variables are set
if [ -z "$HOSTING_PROJECT_ID" ]; then
    echo -e "${RED}Error: HOSTING_PROJECT_ID environment variable not set${NC}"
    echo "Example: export HOSTING_PROJECT_ID='my-hosting-project'"
    exit 1
fi

if [ -z "$SA_NAME" ]; then
    echo -e "${YELLOW}Warning: SA_NAME not set, using default 'slo-collector-sa'${NC}"
    SA_NAME="slo-collector-sa"
fi

SA_EMAIL="${SA_NAME}@${HOSTING_PROJECT_ID}.iam.gserviceaccount.com"

echo "Configuration:"
echo "  Hosting Project: $HOSTING_PROJECT_ID"
echo "  Service Account: $SA_EMAIL"
echo ""

# Function to grant permissions to a monitored project
grant_project_permissions() {
    local PROJECT_ID=$1
    
    echo -e "${YELLOW}Configuring permissions for: ${PROJECT_ID}${NC}"
    
    # Monitoring Viewer
    echo "  ├─ Granting roles/monitoring.viewer..."
    gcloud projects add-iam-policy-binding $PROJECT_ID \
        --member="serviceAccount:${SA_EMAIL}" \
        --role="roles/monitoring.viewer" \
        --quiet 2>/dev/null || echo "    └─ Already granted or error occurred"
    
    # Service Usage Consumer
    echo "  ├─ Granting roles/serviceusage.serviceUsageConsumer..."
    gcloud projects add-iam-policy-binding $PROJECT_ID \
        --member="serviceAccount:${SA_EMAIL}" \
        --role="roles/serviceusage.serviceUsageConsumer" \
        --quiet 2>/dev/null || echo "    └─ Already granted or error occurred"
    
    # Cloud Run Viewer
    echo "  ├─ Granting roles/run.viewer..."
    gcloud projects add-iam-policy-binding $PROJECT_ID \
        --member="serviceAccount:${SA_EMAIL}" \
        --role="roles/run.viewer" \
        --quiet 2>/dev/null || echo "    └─ Already granted or error occurred"
    
    # Compute Viewer
    echo "  └─ Granting roles/compute.viewer..."
    gcloud projects add-iam-policy-binding $PROJECT_ID \
        --member="serviceAccount:${SA_EMAIL}" \
        --role="roles/compute.viewer" \
        --quiet 2>/dev/null || echo "    └─ Already granted or error occurred"
    
    echo -e "${GREEN}  ✓ Completed: ${PROJECT_ID}${NC}\n"
}

# Step 1: Create Service Account (if it doesn't exist)
echo -e "${YELLOW}Step 1: Creating Service Account${NC}"
if gcloud iam service-accounts describe $SA_EMAIL --project=$HOSTING_PROJECT_ID &>/dev/null; then
    echo -e "${GREEN}  ✓ Service account already exists${NC}\n"
else
    gcloud iam service-accounts create $SA_NAME \
        --display-name="SLO Data Collector Service Account" \
        --project=$HOSTING_PROJECT_ID
    echo -e "${GREEN}  ✓ Service account created${NC}\n"
fi

# Step 2: Grant permissions in hosting project
echo -e "${YELLOW}Step 2: Granting Hosting Project Permissions${NC}"

echo "  ├─ Granting roles/cloudsql.client..."
gcloud projects add-iam-policy-binding $HOSTING_PROJECT_ID \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="roles/cloudsql.client" \
    --quiet 2>/dev/null || echo "    └─ Already granted"

echo "  └─ Granting roles/run.invoker..."
gcloud projects add-iam-policy-binding $HOSTING_PROJECT_ID \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="roles/run.invoker" \
    --quiet 2>/dev/null || echo "    └─ Already granted"

echo -e "${GREEN}  ✓ Hosting project permissions configured${NC}\n"

# Step 3: Grant permissions to monitored projects
echo -e "${YELLOW}Step 3: Granting Monitored Project Permissions${NC}"
echo ""

# Read monitored projects from environment variable or use defaults
if [ -z "$MONITORED_PROJECTS" ]; then
    echo -e "${RED}Error: MONITORED_PROJECTS environment variable not set${NC}"
    echo "Example: export MONITORED_PROJECTS='project1,project2,project3'"
    echo ""
    echo "Please enter your monitored project IDs (comma-separated):"
    read MONITORED_PROJECTS
fi

# Convert comma-separated list to array
IFS=',' read -ra PROJECTS <<< "$MONITORED_PROJECTS"

# Grant permissions to each project
for project in "${PROJECTS[@]}"; do
    # Trim whitespace
    project=$(echo "$project" | xargs)
    
    if [ ! -z "$project" ]; then
        grant_project_permissions "$project"
    fi
done

# Step 4: Create service account key for GitHub Actions
echo -e "${YELLOW}Step 4: Creating Service Account Key for GitHub Actions${NC}"
KEY_FILE="gcp-sa-key-${HOSTING_PROJECT_ID}.json"

if [ -f "$KEY_FILE" ]; then
    echo -e "${YELLOW}  ⚠ Key file already exists: ${KEY_FILE}${NC}"
    echo "  Do you want to create a new key? (y/N)"
    read -r response
    if [[ "$response" =~ ^[Yy]$ ]]; then
        rm "$KEY_FILE"
    else
        echo -e "${GREEN}  ✓ Using existing key file${NC}\n"
        KEY_FILE=""
    fi
fi

if [ ! -z "$KEY_FILE" ]; then
    gcloud iam service-accounts keys create "$KEY_FILE" \
        --iam-account=$SA_EMAIL \
        --project=$HOSTING_PROJECT_ID
    echo -e "${GREEN}  ✓ Service account key created: ${KEY_FILE}${NC}"
    echo -e "${YELLOW}  ⚠ IMPORTANT: Add this file to GitHub Secrets as 'GCP_SA_KEY'${NC}\n"
fi

# Summary
echo -e "${GREEN}═══════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}   Setup Complete! ✓${NC}"
echo -e "${GREEN}═══════════════════════════════════════════════════════════${NC}\n"

echo "Next Steps:"
echo "1. Add the service account key to GitHub Secrets:"
echo "   - Secret name: GCP_SA_KEY"
if [ ! -z "$KEY_FILE" ]; then
    echo "   - Value: Contents of ${KEY_FILE}"
fi
echo ""
echo "2. Configure these GitHub Secrets for your repositories:"
echo "   Backend Repository:"
echo "   - PROD_GCP_PROJECT_ID: ${HOSTING_PROJECT_ID}"
echo "   - PROD_CLOUD_SQL_INSTANCE: ${HOSTING_PROJECT_ID}:REGION:INSTANCE_NAME"
echo "   - PROD_SERVICE_ACCOUNT: ${SA_EMAIL}"
echo "   - MONITORED_PROJECTS: ${MONITORED_PROJECTS}"
echo ""
echo "   Frontend Repository:"
echo "   - PROD_GCP_PROJECT_ID: ${HOSTING_PROJECT_ID}"
echo "   - PROD_BACKEND_URL: https://slo-backend-xxxxx-uc.a.run.app"
echo "   - PROD_FRONTEND_SA: ${SA_EMAIL}"
echo ""
echo "3. Review granted permissions:"
gcloud projects get-iam-policy $HOSTING_PROJECT_ID \
    --flatten="bindings[].members" \
    --filter="bindings.members:$SA_EMAIL" \
    --format="table(bindings.role)"
echo ""
echo -e "${GREEN}IAM Configuration Complete! 🎉${NC}"
