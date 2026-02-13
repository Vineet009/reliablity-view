# SLO Monitoring Dashboard - Complete Implementation Guide

## 🎯 Overview

A production-ready SLO monitoring system that aggregates reliability metrics from 10+ GCP projects, providing multi-level visibility from department leadership to SRE teams.

**Tech Stack:**
- Backend: Python FastAPI + PostgreSQL (Cloud SQL)
- Frontend: React + TypeScript
- Deployment: Cloud Run (GCP)
- CI/CD: GitHub Actions

---

## 📁 Repository Structure

You'll need **TWO separate GitHub repositories**:

### Repository 1: `slo-backend`
```
slo-backend/
├── .github/workflows/deploy.yml
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── database.py
│   ├── collector.py
│   ├── aggregator.py
│   └── action_generator.py
├── Dockerfile
├── requirements.txt
├── .env.example
└── README.md
```

### Repository 2: `slo-frontend`
```
slo-frontend/
├── .github/workflows/deploy.yml
├── src/
│   ├── components/
│   ├── services/api.ts
│   ├── App.tsx
│   └── index.tsx
├── nginx/nginx.conf
├── Dockerfile
├── package.json
└── README.md
```

---

## 🚀 Setup Guide

### Step 1: GCP Project Setup

```bash
# Set your GCP project
export HOSTING_PROJECT_ID="your-hosting-project"
export GCP_REGION="us-central1"

# Enable required APIs
gcloud services enable run.googleapis.com \
    sqladmin.googleapis.com \
    artifactregistry.googleapis.com \
    cloudscheduler.googleapis.com \
    monitoring.googleapis.com \
    --project=$HOSTING_PROJECT_ID

# Create Artifact Registry
gcloud artifacts repositories create slo-services \
    --repository-format=docker \
    --location=$GCP_REGION \
    --project=$HOSTING_PROJECT_ID
```

### Step 2: Create Cloud SQL Instance

```bash
# Create PostgreSQL instance
gcloud sql instances create slo-db \
    --database-version=POSTGRES_15 \
    --tier=db-custom-1-3840 \
    --region=$GCP_REGION \
    --storage-type=SSD \
    --storage-size=10GB \
    --backup \
    --project=$HOSTING_PROJECT_ID

# Create database
gcloud sql databases create slo_monitoring \
    --instance=slo-db \
    --project=$HOSTING_PROJECT_ID

# Create database user
gcloud sql users create slo_user \
    --instance=slo-db \
    --password="YOUR_SECURE_PASSWORD" \
    --project=$HOSTING_PROJECT_ID

# Get connection name
gcloud sql instances describe slo-db \
    --project=$HOSTING_PROJECT_ID \
    --format="value(connectionName)"
# Save this - you'll need it as: project-id:region:instance-name
```

### Step 3: Create Service Account

```bash
# Create service account for backend
export SA_NAME="slo-collector-sa"
gcloud iam service-accounts create $SA_NAME \
    --display-name="SLO Data Collector Service Account" \
    --project=$HOSTING_PROJECT_ID

export SA_EMAIL="${SA_NAME}@${HOSTING_PROJECT_ID}.iam.gserviceaccount.com"

# Grant Cloud SQL Client role
gcloud projects add-iam-policy-binding $HOSTING_PROJECT_ID \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="roles/cloudsql.client"

# Create service account key for GitHub Actions
gcloud iam service-accounts keys create gcp-key.json \
    --iam-account=$SA_EMAIL \
    --project=$HOSTING_PROJECT_ID

# IMPORTANT: Save this JSON file - you'll add it to GitHub Secrets
```

### Step 4: Grant Access to Monitored Projects

**Run this for EACH of the 10 monitored projects:**

```bash
export MONITORED_PROJECT_ID="project-to-monitor"

# Monitoring Viewer (read SLO data)
gcloud projects add-iam-policy-binding $MONITORED_PROJECT_ID \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="roles/monitoring.viewer"

# Service Usage Consumer
gcloud projects add-iam-policy-binding $MONITORED_PROJECT_ID \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="roles/serviceusage.serviceUsageConsumer"

# Cloud Run Viewer
gcloud projects add-iam-policy-binding $MONITORED_PROJECT_ID \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="roles/run.viewer"

# Compute Viewer (for GCE/GKE resources)
gcloud projects add-iam-policy-binding $MONITORED_PROJECT_ID \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="roles/compute.viewer"
```

### Step 5: Store Secrets in Secret Manager

```bash
# Create secrets
echo -n "slo_user" | gcloud secrets create db-user \
    --data-file=- \
    --project=$HOSTING_PROJECT_ID

echo -n "YOUR_SECURE_PASSWORD" | gcloud secrets create db-password \
    --data-file=- \
    --project=$HOSTING_PROJECT_ID

echo -n "slo_monitoring" | gcloud secrets create db-name \
    --data-file=- \
    --project=$HOSTING_PROJECT_ID

echo -n "/cloudsql/PROJECT_ID:REGION:INSTANCE_NAME" | gcloud secrets create db-host \
    --data-file=- \
    --project=$HOSTING_PROJECT_ID

# Grant service account access to secrets
for SECRET in db-user db-password db-name db-host; do
    gcloud secrets add-iam-policy-binding $SECRET \
        --member="serviceAccount:${SA_EMAIL}" \
        --role="roles/secretmanager.secretAccessor" \
        --project=$HOSTING_PROJECT_ID
done
```

### Step 6: Setup GitHub Repositories

#### Backend Repository Setup

1. Create GitHub repository: `slo-backend`
2. Add files from this archive to the repository
3. Add GitHub Secrets (Settings → Secrets → Actions):

```
PROD_GCP_PROJECT_ID = your-hosting-project
PROD_CLOUD_SQL_INSTANCE = project-id:region:instance-name
PROD_SERVICE_ACCOUNT = slo-collector-sa@project.iam.gserviceaccount.com
GCP_SA_KEY = <paste contents of gcp-key.json>
```

4. Update `.github/workflows/deploy.yml` if needed
5. Update `MONITORED_PROJECTS` in the workflow or use Secret Manager

#### Frontend Repository Setup

1. Create GitHub repository: `slo-frontend`
2. Add frontend files to the repository
3. Add GitHub Secrets:

```
PROD_GCP_PROJECT_ID = your-hosting-project
PROD_BACKEND_URL = https://slo-backend-xxxxx-uc.a.run.app
PROD_FRONTEND_SA = slo-collector-sa@project.iam.gserviceaccount.com
GCP_SA_KEY = <same as backend>
```

### Step 7: Deploy

#### Deploy Backend First

```bash
# Push to main branch
git add .
git commit -m "Initial deployment"
git push origin main

# GitHub Actions will automatically:
# 1. Build Docker image
# 2. Push to Artifact Registry
# 3. Deploy to Cloud Run
# 4. Create Cloud Scheduler job for daily collection
```

#### Deploy Frontend

```bash
# After backend is deployed, update PROD_BACKEND_URL secret with actual URL
# Then push frontend
git add .
git commit -m "Initial deployment"
git push origin main
```

### Step 8: Initialize Database

The database schema is created automatically when the backend starts. To verify:

```bash
# Get backend URL
export BACKEND_URL=$(gcloud run services describe slo-backend \
    --region=$GCP_REGION \
    --project=$HOSTING_PROJECT_ID \
    --format="value(status.url)")

# Check health
curl $BACKEND_URL/api/v1/health

# Manually trigger first data collection
curl -X POST $BACKEND_URL/api/v1/collect
```

---

## 🔧 Configuration

### Backend Environment Variables

Create `.env` file (for local development):
```env
ENVIRONMENT=development
DB_HOST=/cloudsql/project-id:region:instance-name
DB_USER=slo_user
DB_PASSWORD=your-password
DB_NAME=slo_monitoring
DB_PORT=5432
GCP_PROJECT_ID=your-hosting-project
MONITORED_PROJECTS=project1,project2,project3,project4,project5,project6,project7,project8,project9,project10
CORS_ORIGINS=https://your-frontend-url.run.app
```

### Frontend Environment Variables

Create `.env` file:
```env
REACT_APP_API_URL=https://slo-backend-xxxxx-uc.a.run.app
REACT_APP_ENV=production
```

---

## 📊 Data Flow

1. **Daily Collection (2 AM)**: Cloud Scheduler triggers `/api/v1/collect`
2. **Backend**: Fetches SLO data from 10 monitored projects via GCP Monitoring API
3. **Processing**: Calculates reliability metrics and generates action items
4. **Storage**: Saves to Cloud SQL
5. **Frontend**: Fetches aggregated data via API and displays in 3-level dashboard

---

## 🎨 UI Levels

### Level 1 - Department Overview
- **Audience**: Management, Department Heads
- **Metrics**: Overall department reliability, project count, status breakdown
- **Actions**: High-level strategic interventions

### Level 2 - Project Detail
- **Audience**: Product Owners, Application Owners
- **Metrics**: Project reliability, CUJ breakdown, error budget
- **Actions**: Project-specific improvements

### Level 3 - CUJ/SLO Detail
- **Audience**: SRE, DevOps, Production Engineers
- **Metrics**: Individual SLO performance, resource details, error budget
- **Actions**: Technical remediation tasks

---

## 🔍 Monitoring & Debugging

### View Backend Logs
```bash
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=slo-backend" \
    --limit=50 \
    --project=$HOSTING_PROJECT_ID
```

### View Collection Job Logs
```bash
gcloud logging read "resource.type=cloud_run_revision AND jsonPayload.message=~collection" \
    --limit=50 \
    --project=$HOSTING_PROJECT_ID
```

### Check Cloud Scheduler Status
```bash
gcloud scheduler jobs describe slo-daily-collection \
    --location=$GCP_REGION \
    --project=$HOSTING_PROJECT_ID
```

---

## 💰 Cost Estimate (Monthly)

| Service | Configuration | Cost |
|---------|--------------|------|
| Cloud Run (Backend) | 1-10 instances, 1GB RAM, 2 vCPU | $30-60 |
| Cloud Run (Frontend) | 1-5 instances, 512MB RAM | $15-30 |
| Cloud SQL | db-custom-1-3840, 10GB SSD | $40-60 |
| Artifact Registry | Docker images | $5-10 |
| Cloud Scheduler | 1 job/day | $0.10 |
| Secret Manager | 4 secrets | $0.20 |
| **Total** | | **$90-160/month** |

---

## 🔄 CI/CD Pipeline

### Branch Strategy
- `main` → Production deployment
- `staging` → Staging environment
- `dev` → Development environment

### Deployment Triggers
- Push to branch → Automatic deployment
- Manual via `workflow_dispatch`

### Environment Separation
Each environment has separate:
- GCP Project
- Cloud SQL instance
- Service accounts
- GitHub Secrets

---

## 🛠️ Local Development

### Backend
```bash
cd slo-backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Set environment variables
cp .env.example .env
# Edit .env with your values

# Run locally
uvicorn main:app --reload --port 8080
```

### Frontend
```bash
cd slo-frontend

# Install dependencies
npm install

# Set environment variables
cp .env.example .env
# Edit .env with backend URL

# Run locally
npm start
```

---

## 🔐 Security Best Practices

1. **Never commit secrets** to Git
2. **Use Secret Manager** for sensitive data
3. **Rotate service account keys** every 90 days
4. **Enable VPC** for Cloud SQL in production
5. **Implement IAP** for authentication (Phase 2)
6. **Use least privilege** IAM roles

---

## 📈 Phase 2 Enhancements

- [ ] Redis caching for faster queries
- [ ] Google OAuth authentication
- [ ] Role-based access control
- [ ] Historical trend analysis (30/60/90 days)
- [ ] Predictive error budget forecasting
- [ ] Slack/Email alerts for critical SLO breaches
- [ ] Export to PDF/CSV
- [ ] Real-time WebSocket updates
- [ ] Mobile responsive improvements
- [ ] Multi-region deployment

---

## 🐛 Troubleshooting

### Backend won't start
```bash
# Check Cloud SQL connectivity
gcloud sql connect slo-db --user=slo_user --project=$HOSTING_PROJECT_ID

# Check service account permissions
gcloud projects get-iam-policy $HOSTING_PROJECT_ID \
    --flatten="bindings[].members" \
    --filter="bindings.members:$SA_EMAIL"
```

### Data collection fails
```bash
# Test API manually
curl -X POST $BACKEND_URL/api/v1/collect

# Check service account access to monitored projects
gcloud projects get-iam-policy $MONITORED_PROJECT_ID \
    --flatten="bindings[].members" \
    --filter="bindings.members:$SA_EMAIL"
```

### Frontend can't reach backend
- Verify CORS configuration in backend
- Check `REACT_APP_API_URL` is correct
- Ensure Cloud Run allows unauthenticated requests (for now)

---

## 📞 Support

For issues or questions:
1. Check logs in Cloud Logging
2. Review IAM bindings
3. Verify all secrets are set correctly
4. Ensure APIs are enabled

---

## ✅ Deployment Checklist

- [ ] GCP APIs enabled
- [ ] Cloud SQL instance created
- [ ] Service account created with correct permissions
- [ ] All 10 monitored projects granted access
- [ ] Secrets created in Secret Manager
- [ ] GitHub repositories created
- [ ] GitHub Secrets configured
- [ ] Backend deployed successfully
- [ ] Frontend deployed successfully
- [ ] Cloud Scheduler job created
- [ ] Initial data collection completed
- [ ] Dashboard accessible and showing data

---

**Built with ❤️ for Engineering Reliability**
