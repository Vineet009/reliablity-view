# SLO Monitoring Dashboard - Microservices Architecture

## 1. System Overview

### Application Purpose
Multi-level SLO monitoring dashboard aggregating reliability metrics from 10+ GCP projects, providing department-wide visibility from management to SRE teams.

### Technology Stack
- **Backend**: Python 3.11+ with FastAPI
- **Frontend**: React 18+ with TypeScript
- **Database**: Cloud SQL (PostgreSQL 15)
- **Deployment**: Cloud Run (GCP)
- **CI/CD**: GitHub Actions
- **Infrastructure**: Terraform (optional for setup)

---

## 2. Microservices Architecture

### Service 1: Backend API Service (`slo-backend`)

**Responsibilities:**
1. **Data Collection Service** (Scheduled job)
   - Fetches SLO, CUJ, and alerting data from 10 GCP projects daily
   - Uses service account with cross-project permissions
   - Processes and stores in Cloud SQL
   
2. **REST API Service**
   - Provides aggregated SLO data to frontend
   - Calculates department/project/CUJ reliability metrics
   - Serves actionable insights per level

**Key Endpoints:**
```
GET  /api/v1/health                          # Health check
GET  /api/v1/department/reliability          # Level 1: Department overview
GET  /api/v1/projects                        # Level 1: All project cards
GET  /api/v1/projects/{project_id}           # Level 2: Project detail
GET  /api/v1/projects/{project_id}/cujs      # Level 2: All CUJ cards
GET  /api/v1/cujs/{cuj_id}                   # Level 3: CUJ detail
GET  /api/v1/cujs/{cuj_id}/slos              # Level 3: All SLO cards
POST /api/v1/collect                         # Trigger data collection (manual)
GET  /api/v1/action-items/{level}            # Get actionable items by level
```

**Database Schema:**
```sql
-- Projects table
CREATE TABLE projects (
    id SERIAL PRIMARY KEY,
    gcp_project_id VARCHAR(255) UNIQUE NOT NULL,
    project_name VARCHAR(255) NOT NULL,
    description TEXT,
    owner_email VARCHAR(255),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- CUJs (Critical User Journeys) table
CREATE TABLE cujs (
    id SERIAL PRIMARY KEY,
    project_id INTEGER REFERENCES projects(id),
    cuj_name VARCHAR(255) NOT NULL,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- SLOs table
CREATE TABLE slos (
    id SERIAL PRIMARY KEY,
    cuj_id INTEGER REFERENCES cujs(id),
    slo_name VARCHAR(255) NOT NULL,
    slo_type VARCHAR(50) NOT NULL, -- 'availability', 'latency', 'error_rate', 'throughput'
    target_percentage DECIMAL(5,2), -- e.g., 99.95
    gcp_resource_name VARCHAR(500),
    gcp_resource_type VARCHAR(100), -- e.g., 'cloud_run', 'load_balancer', 'gke_service'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- SLO Metrics (daily snapshots)
CREATE TABLE slo_metrics (
    id SERIAL PRIMARY KEY,
    slo_id INTEGER REFERENCES slos(id),
    collection_date DATE NOT NULL,
    current_sli DECIMAL(5,2), -- Current Service Level Indicator
    error_budget_remaining DECIMAL(5,2), -- Percentage remaining
    error_budget_consumed DECIMAL(5,2), -- Percentage consumed
    compliance_status VARCHAR(20), -- 'compliant', 'at_risk', 'breached'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(slo_id, collection_date)
);

-- Alerts table
CREATE TABLE alerts (
    id SERIAL PRIMARY KEY,
    slo_id INTEGER REFERENCES slos(id),
    alert_name VARCHAR(255),
    alert_condition TEXT,
    firing_count INTEGER DEFAULT 0,
    last_fired_at TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Action Items table
CREATE TABLE action_items (
    id SERIAL PRIMARY KEY,
    level VARCHAR(20) NOT NULL, -- 'department', 'project', 'cuj'
    entity_id INTEGER, -- project_id or cuj_id
    priority VARCHAR(20), -- 'critical', 'high', 'medium', 'low'
    title VARCHAR(255),
    description TEXT,
    status VARCHAR(20) DEFAULT 'open', -- 'open', 'in_progress', 'resolved'
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for performance
CREATE INDEX idx_slo_metrics_date ON slo_metrics(collection_date);
CREATE INDEX idx_slo_metrics_slo_id ON slo_metrics(slo_id);
CREATE INDEX idx_cujs_project_id ON cujs(project_id);
CREATE INDEX idx_slos_cuj_id ON slos(cuj_id);
CREATE INDEX idx_action_items_level ON action_items(level, entity_id);
```

### Service 2: Frontend UI Service (`slo-frontend`)

**Responsibilities:**
- Multi-level dashboard UI (3 levels)
- Real-time reliability calculations
- Interactive cards and navigation
- Actionable insights display

**Page Structure:**

**Level 1 - Department Overview** (For Management/Department Head)
```
┌─────────────────────────────────────────────────────┐
│  Department Reliability: 99.87%                     │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │
│                                                     │
│  🎯 Action Items:                                   │
│  • 3 projects below 99.5% target                   │
│  • Review error budget burn rate trends            │
│                                                     │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐           │
│  │ Project A│ │ Project B│ │ Project C│           │
│  │ 99.95%   │ │ 99.12%  │ │ 99.98%   │           │
│  │ ✅       │ │ ⚠️       │ │ ✅       │           │
│  └──────────┘ └──────────┘ └──────────┘           │
└─────────────────────────────────────────────────────┘
```

**Level 2 - Project/Application View** (For Product/App Owner)
```
┌─────────────────────────────────────────────────────┐
│  ← Back to Department                               │
│                                                     │
│  Project: E-Commerce Platform                       │
│  Reliability: 99.12%                                │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │
│                                                     │
│  🎯 Action Items:                                   │
│  • Checkout flow SLO at risk (97.8%)               │
│  • Investigate payment gateway latency             │
│                                                     │
│  ┌─────────────┐ ┌─────────────┐ ┌─────────────┐  │
│  │ Checkout    │ │ Search      │ │ User Login  │  │
│  │ 97.8%      │ │ 99.95%     │ │ 99.99%     │  │
│  │ ⚠️ At Risk  │ │ ✅ Good     │ │ ✅ Good     │  │
│  └─────────────┘ └─────────────┘ └─────────────┘  │
└─────────────────────────────────────────────────────┘
```

**Level 3 - CUJ Detail View** (For SRE/Dev/Production Team)
```
┌─────────────────────────────────────────────────────┐
│  ← Back to Project                                  │
│                                                     │
│  CUJ: Checkout Flow                                 │
│  Reliability: 97.8%                                 │
│  ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━  │
│                                                     │
│  🎯 Action Items:                                   │
│  • Availability SLO breached - 12% error budget    │
│  • P95 latency trending up - investigate DB        │
│  • Review recent deployment changes                │
│                                                     │
│  ┌──────────────────┐ ┌──────────────────┐         │
│  │ Availability     │ │ Latency (P95)    │         │
│  │ 97.8%           │ │ 98.5%           │         │
│  │ Target: 99.5%   │ │ Target: 99.0%   │         │
│  │ 🔴 Breached      │ │ ⚠️ At Risk       │         │
│  │                 │ │                 │         │
│  │ Error Budget:   │ │ Error Budget:   │         │
│  │ 12% remaining   │ │ 45% remaining   │         │
│  │                 │ │                 │         │
│  │ Resource:       │ │ Resource:       │         │
│  │ checkout-svc    │ │ checkout-svc    │         │
│  │ (Cloud Run)     │ │ (Cloud Run)     │         │
│  └──────────────────┘ └──────────────────┘         │
│                                                     │
│  ┌──────────────────┐ ┌──────────────────┐         │
│  │ Error Rate       │ │ Throughput       │         │
│  │ 99.2%           │ │ 99.8%           │         │
│  │ ✅ Good          │ │ ✅ Good          │         │
│  └──────────────────┘ └──────────────────┘         │
└─────────────────────────────────────────────────────┘
```

**React Components Structure:**
```
src/
├── components/
│   ├── Level1/
│   │   ├── DepartmentOverview.tsx
│   │   ├── ProjectCard.tsx
│   │   └── ActionItems.tsx
│   ├── Level2/
│   │   ├── ProjectDetail.tsx
│   │   ├── CUJCard.tsx
│   │   └── ActionItems.tsx
│   ├── Level3/
│   │   ├── CUJDetail.tsx
│   │   ├── SLOCard.tsx
│   │   └── ActionItems.tsx
│   └── shared/
│       ├── ReliabilityGauge.tsx
│       ├── StatusBadge.tsx
│       ├── ErrorBudgetBar.tsx
│       └── Navigation.tsx
├── services/
│   └── api.ts
├── hooks/
│   ├── useProjects.ts
│   ├── useCUJs.ts
│   └── useSLOs.ts
├── types/
│   └── index.ts
└── App.tsx
```

---

## 3. IAM & Service Account Configuration

### Service Account Setup

**Create Backend Service Account:**
```bash
# In the hosting project where Cloud Run will deploy
export HOSTING_PROJECT_ID="your-hosting-project"
export SA_NAME="slo-collector-sa"

gcloud iam service-accounts create ${SA_NAME} \
    --display-name="SLO Data Collector Service Account" \
    --project=${HOSTING_PROJECT_ID}
```

**Required IAM Bindings for Each Monitored Project (All 10 projects):**

```bash
# Run this for each of the 10 monitored projects
export MONITORED_PROJECT_ID="monitored-project-1"
export SA_EMAIL="${SA_NAME}@${HOSTING_PROJECT_ID}.iam.gserviceaccount.com"

# Grant Monitoring Viewer role
gcloud projects add-iam-policy-binding ${MONITORED_PROJECT_ID} \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="roles/monitoring.viewer"

# Grant Service Usage Consumer (to access APIs)
gcloud projects add-iam-policy-binding ${MONITORED_PROJECT_ID} \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="roles/serviceusage.serviceUsageConsumer"

# Grant Cloud Run Viewer (to get resource metadata)
gcloud projects add-iam-policy-binding ${MONITORED_PROJECT_ID} \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="roles/run.viewer"

# Grant Compute Viewer (for GCE/GKE resources)
gcloud projects add-iam-policy-binding ${MONITORED_PROJECT_ID} \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="roles/compute.viewer"
```

**Hosting Project Bindings:**
```bash
# Cloud SQL Client
gcloud projects add-iam-policy-binding ${HOSTING_PROJECT_ID} \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="roles/cloudsql.client"

# Cloud Run Invoker (if services need to call each other)
gcloud projects add-iam-policy-binding ${HOSTING_PROJECT_ID} \
    --member="serviceAccount:${SA_EMAIL}" \
    --role="roles/run.invoker"
```

**Summary of Required Roles Per Monitored Project:**
- `roles/monitoring.viewer` - Read SLO/SLI data from Cloud Monitoring
- `roles/serviceusage.serviceUsageConsumer` - Access monitoring APIs
- `roles/run.viewer` - Get Cloud Run service metadata
- `roles/compute.viewer` - Get GCE/GKE resource metadata

---

## 4. Project Structure

### Backend Project Structure (`slo-backend`)

```
slo-backend/
├── .github/
│   └── workflows/
│       └── deploy.yml
├── app/
│   ├── __init__.py
│   ├── main.py                    # FastAPI app entry point
│   ├── config.py                  # Configuration management
│   ├── database.py                # Database connection
│   ├── models/
│   │   ├── __init__.py
│   │   ├── project.py
│   │   ├── cuj.py
│   │   ├── slo.py
│   │   └── action_item.py
│   ├── schemas/
│   │   ├── __init__.py
│   │   ├── project.py             # Pydantic schemas
│   │   ├── cuj.py
│   │   └── slo.py
│   ├── api/
│   │   ├── __init__.py
│   │   ├── v1/
│   │   │   ├── __init__.py
│   │   │   ├── endpoints/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── department.py
│   │   │   │   ├── projects.py
│   │   │   │   ├── cujs.py
│   │   │   │   └── action_items.py
│   │   │   └── router.py
│   ├── services/
│   │   ├── __init__.py
│   │   ├── collector.py           # GCP data collection logic
│   │   ├── aggregator.py          # Reliability calculations
│   │   └── action_generator.py    # Action items generator
│   └── utils/
│       ├── __init__.py
│       └── gcp_client.py          # GCP API clients
├── migrations/
│   └── init_db.sql                # Database schema
├── tests/
│   ├── __init__.py
│   ├── test_api.py
│   └── test_collector.py
├── Dockerfile
├── requirements.txt
├── .env.example
├── .dockerignore
├── .gitignore
└── README.md
```

### Frontend Project Structure (`slo-frontend`)

```
slo-frontend/
├── .github/
│   └── workflows/
│       └── deploy.yml
├── public/
│   ├── index.html
│   └── favicon.ico
├── src/
│   ├── components/
│   │   ├── Level1/
│   │   │   ├── DepartmentOverview.tsx
│   │   │   ├── ProjectCard.tsx
│   │   │   └── ActionItems.tsx
│   │   ├── Level2/
│   │   │   ├── ProjectDetail.tsx
│   │   │   ├── CUJCard.tsx
│   │   │   └── ActionItems.tsx
│   │   ├── Level3/
│   │   │   ├── CUJDetail.tsx
│   │   │   ├── SLOCard.tsx
│   │   │   └── ActionItems.tsx
│   │   └── shared/
│   │       ├── ReliabilityGauge.tsx
│   │       ├── StatusBadge.tsx
│   │       ├── ErrorBudgetBar.tsx
│   │       ├── Navigation.tsx
│   │       └── LoadingSpinner.tsx
│   ├── services/
│   │   └── api.ts                 # API client
│   ├── hooks/
│   │   ├── useProjects.ts
│   │   ├── useCUJs.ts
│   │   ├── useSLOs.ts
│   │   └── useActionItems.ts
│   ├── types/
│   │   └── index.ts               # TypeScript types
│   ├── utils/
│   │   └── calculations.ts        # Reliability calculations
│   ├── styles/
│   │   └── globals.css
│   ├── App.tsx
│   ├── index.tsx
│   └── router.tsx
├── nginx/
│   └── nginx.conf                 # Production nginx config
├── Dockerfile
├── package.json
├── tsconfig.json
├── .env.example
├── .dockerignore
├── .gitignore
└── README.md
```

---

## 5. GitHub Actions CI/CD Pipeline

### Backend Deploy Workflow (`.github/workflows/deploy.yml`)

```yaml
name: Deploy Backend to Cloud Run

on:
  push:
    branches:
      - main
      - staging
      - dev
  workflow_dispatch:

env:
  GCP_REGION: us-central1
  SERVICE_NAME: slo-backend

jobs:
  deploy:
    runs-on: ubuntu-latest
    
    steps:
      - name: Checkout code
        uses: actions/checkout@v4

      - name: Set environment variables
        run: |
          if [ "${{ github.ref }}" == "refs/heads/main" ]; then
            echo "GCP_PROJECT_ID=${{ secrets.PROD_GCP_PROJECT_ID }}" >> $GITHUB_ENV
            echo "CLOUD_SQL_INSTANCE=${{ secrets.PROD_CLOUD_SQL_INSTANCE }}" >> $GITHUB_ENV
            echo "SERVICE_ACCOUNT=${{ secrets.PROD_SERVICE_ACCOUNT }}" >> $GITHUB_ENV
            echo "ENV=prod" >> $GITHUB_ENV
          elif [ "${{ github.ref }}" == "refs/heads/staging" ]; then
            echo "GCP_PROJECT_ID=${{ secrets.STAGING_GCP_PROJECT_ID }}" >> $GITHUB_ENV
            echo "CLOUD_SQL_INSTANCE=${{ secrets.STAGING_CLOUD_SQL_INSTANCE }}" >> $GITHUB_ENV
            echo "SERVICE_ACCOUNT=${{ secrets.STAGING_SERVICE_ACCOUNT }}" >> $GITHUB_ENV
            echo "ENV=staging" >> $GITHUB_ENV
          else
            echo "GCP_PROJECT_ID=${{ secrets.DEV_GCP_PROJECT_ID }}" >> $GITHUB_ENV
            echo "CLOUD_SQL_INSTANCE=${{ secrets.DEV_CLOUD_SQL_INSTANCE }}" >> $GITHUB_ENV
            echo "SERVICE_ACCOUNT=${{ secrets.DEV_SERVICE_ACCOUNT }}" >> $GITHUB_ENV
            echo "ENV=dev" >> $GITHUB_ENV
          fi

      - name: Authenticate to Google Cloud
        uses: google-github-actions/auth@v2
        with:
          credentials_json: ${{ secrets.GCP_SA_KEY }}

      - name: Set up Cloud SDK
        uses: google-github-actions/setup-gcloud@v2

      - name: Configure Docker for Artifact Registry
        run: |
          gcloud auth configure-docker ${{ env.GCP_REGION }}-docker.pkg.dev

      - name: Build Docker image
        run: |
          docker build -t ${{ env.GCP_REGION }}-docker.pkg.dev/${{ env.GCP_PROJECT_ID }}/slo-services/${{ env.SERVICE_NAME }}:${{ github.sha }} \
            -t ${{ env.GCP_REGION }}-docker.pkg.dev/${{ env.GCP_PROJECT_ID }}/slo-services/${{ env.SERVICE_NAME }}:latest \
            .

      - name: Push Docker image
        run: |
          docker push ${{ env.GCP_REGION }}-docker.pkg.dev/${{ env.GCP_PROJECT_ID }}/slo-services/${{ env.SERVICE_NAME }}:${{ github.sha }}
          docker push ${{ env.GCP_REGION }}-docker.pkg.dev/${{ env.GCP_PROJECT_ID }}/slo-services/${{ env.SERVICE_NAME }}:latest

      - name: Deploy to Cloud Run
        run: |
          gcloud run deploy ${{ env.SERVICE_NAME }} \
            --image=${{ env.GCP_REGION }}-docker.pkg.dev/${{ env.GCP_PROJECT_ID }}/slo-services/${{ env.SERVICE_NAME }}:${{ github.sha }} \
            --platform=managed \
            --region=${{ env.GCP_REGION }} \
            --service-account=${{ env.SERVICE_ACCOUNT }} \
            --add-cloudsql-instances=${{ env.CLOUD_SQL_INSTANCE }} \
            --set-env-vars="ENVIRONMENT=${{ env.ENV }}" \
            --set-secrets="DB_PASSWORD=db-password:latest,DB_USER=db-user:latest,DB_NAME=db-name:latest,DB_HOST=db-host:latest" \
            --allow-unauthenticated \
            --max-instances=10 \
            --min-instances=1 \
            --memory=1Gi \
            --cpu=2 \
            --timeout=300 \
            --concurrency=80 \
            --port=8080 \
            --project=${{ env.GCP_PROJECT_ID }}

      - name: Create Cloud Scheduler job (if not exists)
        run: |
          JOB_EXISTS=$(gcloud scheduler jobs list --project=${{ env.GCP_PROJECT_ID }} --format="value(name)" | grep "slo-daily-collection" || echo "")
          
          if [ -z "$JOB_EXISTS" ]; then
            SERVICE_URL=$(gcloud run services describe ${{ env.SERVICE_NAME }} \
              --platform=managed \
              --region=${{ env.GCP_REGION }} \
              --project=${{ env.GCP_PROJECT_ID }} \
              --format="value(status.url)")
            
            gcloud scheduler jobs create http slo-daily-collection \
              --location=${{ env.GCP_REGION }} \
              --schedule="0 2 * * *" \
              --uri="${SERVICE_URL}/api/v1/collect" \
              --http-method=POST \
              --oidc-service-account-email=${{ env.SERVICE_ACCOUNT }} \
              --project=${{ env.GCP_PROJECT_ID }}
          fi
```

### Frontend Deploy Workflow (`.github/workflows/deploy.yml`)

```yaml
name: Deploy Frontend to Cloud Run

on:
  push:
    branches:
      - main
      - staging
      - dev
  workflow_dispatch:

env:
  GCP_REGION: us-central1
  SERVICE_NAME: slo-frontend

jobs:
  deploy:
    runs-on: ubuntu-latest
    
    steps:
      - name: Checkout code
        uses: actions/checkout@v4

      - name: Set environment variables
        run: |
          if [ "${{ github.ref }}" == "refs/heads/main" ]; then
            echo "GCP_PROJECT_ID=${{ secrets.PROD_GCP_PROJECT_ID }}" >> $GITHUB_ENV
            echo "BACKEND_URL=${{ secrets.PROD_BACKEND_URL }}" >> $GITHUB_ENV
            echo "SERVICE_ACCOUNT=${{ secrets.PROD_FRONTEND_SA }}" >> $GITHUB_ENV
            echo "ENV=production" >> $GITHUB_ENV
          elif [ "${{ github.ref }}" == "refs/heads/staging" ]; then
            echo "GCP_PROJECT_ID=${{ secrets.STAGING_GCP_PROJECT_ID }}" >> $GITHUB_ENV
            echo "BACKEND_URL=${{ secrets.STAGING_BACKEND_URL }}" >> $GITHUB_ENV
            echo "SERVICE_ACCOUNT=${{ secrets.STAGING_FRONTEND_SA }}" >> $GITHUB_ENV
            echo "ENV=staging" >> $GITHUB_ENV
          else
            echo "GCP_PROJECT_ID=${{ secrets.DEV_GCP_PROJECT_ID }}" >> $GITHUB_ENV
            echo "BACKEND_URL=${{ secrets.DEV_BACKEND_URL }}" >> $GITHUB_ENV
            echo "SERVICE_ACCOUNT=${{ secrets.DEV_FRONTEND_SA }}" >> $GITHUB_ENV
            echo "ENV=development" >> $GITHUB_ENV
          fi

      - name: Authenticate to Google Cloud
        uses: google-github-actions/auth@v2
        with:
          credentials_json: ${{ secrets.GCP_SA_KEY }}

      - name: Set up Cloud SDK
        uses: google-github-actions/setup-gcloud@v2

      - name: Configure Docker for Artifact Registry
        run: |
          gcloud auth configure-docker ${{ env.GCP_REGION }}-docker.pkg.dev

      - name: Build Docker image
        run: |
          docker build \
            --build-arg REACT_APP_API_URL=${{ env.BACKEND_URL }} \
            --build-arg REACT_APP_ENV=${{ env.ENV }} \
            -t ${{ env.GCP_REGION }}-docker.pkg.dev/${{ env.GCP_PROJECT_ID }}/slo-services/${{ env.SERVICE_NAME }}:${{ github.sha }} \
            -t ${{ env.GCP_REGION }}-docker.pkg.dev/${{ env.GCP_PROJECT_ID }}/slo-services/${{ env.SERVICE_NAME }}:latest \
            .

      - name: Push Docker image
        run: |
          docker push ${{ env.GCP_REGION }}-docker.pkg.dev/${{ env.GCP_PROJECT_ID }}/slo-services/${{ env.SERVICE_NAME }}:${{ github.sha }}
          docker push ${{ env.GCP_REGION }}-docker.pkg.dev/${{ env.GCP_PROJECT_ID }}/slo-services/${{ env.SERVICE_NAME }}:latest

      - name: Deploy to Cloud Run
        run: |
          gcloud run deploy ${{ env.SERVICE_NAME }} \
            --image=${{ env.GCP_REGION }}-docker.pkg.dev/${{ env.GCP_PROJECT_ID }}/slo-services/${{ env.SERVICE_NAME }}:${{ github.sha }} \
            --platform=managed \
            --region=${{ env.GCP_REGION }} \
            --service-account=${{ env.SERVICE_ACCOUNT }} \
            --allow-unauthenticated \
            --max-instances=5 \
            --min-instances=1 \
            --memory=512Mi \
            --cpu=1 \
            --port=80 \
            --project=${{ env.GCP_PROJECT_ID }}
```

---

## 6. Configuration Management

### Backend `.env.example`

```env
# Environment
ENVIRONMENT=development

# Database Configuration
DB_HOST=/cloudsql/project-id:region:instance-name
DB_USER=slo_user
DB_PASSWORD=your-secure-password
DB_NAME=slo_monitoring
DB_PORT=5432

# GCP Configuration
GCP_PROJECT_ID=your-hosting-project
MONITORED_PROJECTS=project1,project2,project3,project4,project5,project6,project7,project8,project9,project10

# API Configuration
API_VERSION=v1
LOG_LEVEL=INFO
CORS_ORIGINS=https://your-frontend-url.run.app

# Collection Schedule
COLLECTION_ENABLED=true
```

### Frontend `.env.example`

```env
REACT_APP_API_URL=https://slo-backend-xxxxx.run.app
REACT_APP_ENV=production
REACT_APP_DEPARTMENT_NAME=Engineering
```

---

## 7. GitHub Secrets Required

### For Backend Repository:
```
# Production
PROD_GCP_PROJECT_ID
PROD_CLOUD_SQL_INSTANCE
PROD_SERVICE_ACCOUNT
PROD_BACKEND_URL

# Staging
STAGING_GCP_PROJECT_ID
STAGING_CLOUD_SQL_INSTANCE
STAGING_SERVICE_ACCOUNT
STAGING_BACKEND_URL

# Dev
DEV_GCP_PROJECT_ID
DEV_CLOUD_SQL_INSTANCE
DEV_SERVICE_ACCOUNT
DEV_BACKEND_URL

# Shared
GCP_SA_KEY (Service account JSON key for deployment)
```

### For Frontend Repository:
```
# Production
PROD_GCP_PROJECT_ID
PROD_BACKEND_URL
PROD_FRONTEND_SA

# Staging
STAGING_GCP_PROJECT_ID
STAGING_BACKEND_URL
STAGING_FRONTEND_SA

# Dev
DEV_GCP_PROJECT_ID
DEV_BACKEND_URL
DEV_FRONTEND_SA

# Shared
GCP_SA_KEY
```

---

## 8. Key Implementation Details

### Data Collection Logic (Backend)

**Collector Service Flow:**
1. Iterate through all 10 monitored projects
2. For each project:
   - Query Cloud Monitoring API for SLO data
   - Extract SLI values, error budget status
   - Get alert firing status
   - Identify GCP resources (Cloud Run, GKE, Load Balancers)
3. Calculate compliance status
4. Store/update in Cloud SQL
5. Generate action items based on thresholds

**Reliability Calculation:**
```python
# Department Reliability = Average of all project reliabilities
# Project Reliability = Average of all CUJ reliabilities in that project
# CUJ Reliability = Average of all SLO reliabilities in that CUJ
# SLO Reliability = Current SLI value
```

### Action Items Generation

**Level 1 (Department):**
- Projects below 99.5% reliability
- Projects with critical error budget burn
- Trends across multiple projects

**Level 2 (Project):**
- CUJs at risk or breached
- Patterns in specific user journeys
- Resource-specific issues

**Level 3 (CUJ/SLO):**
- Specific SLO breaches
- Error budget consumption rate
- Recent changes that may have caused issues
- Recommended investigations

---

## 9. Deployment Steps

### One-Time Setup

1. **Create Artifact Registry:**
```bash
gcloud artifacts repositories create slo-services \
    --repository-format=docker \
    --location=$GCP_REGION \
    --project=$GCP_PROJECT_ID
```

2. **Create Cloud SQL Instance:**
```bash
gcloud sql instances create slo-db \
    --database-version=POSTGRES_15 \
    --tier=db-f1-micro \
    --region=$GCP_REGION \
    --project=$GCP_PROJECT_ID
```

3. **Create Database and User:**
```bash
gcloud sql databases create slo_monitoring --instance=slo-db
gcloud sql users create slo_user --instance=slo-db --password=STRONG_PASSWORD
```

4. **Store Secrets in Secret Manager:**
```bash
echo -n "slo_user" | gcloud secrets create db-user --data-file=-
echo -n "STRONG_PASSWORD" | gcloud secrets create db-password --data-file=-
echo -n "slo_monitoring" | gcloud secrets create db-name --data-file=-
echo -n "/cloudsql/PROJECT:REGION:INSTANCE" | gcloud secrets create db-host --data-file=-
```

5. **Setup IAM Bindings (as documented in Section 3)**

### Deploying

1. Push code to respective branches (main/staging/dev)
2. GitHub Actions automatically:
   - Builds Docker images
   - Pushes to Artifact Registry
   - Deploys to Cloud Run
   - Creates Cloud Scheduler job (backend only)

---

## 10. Monitoring & Observability

### Cloud Logging Filters

**Backend Service Logs:**
```
resource.type="cloud_run_revision"
resource.labels.service_name="slo-backend"
severity>=ERROR
```

**Collection Job Logs:**
```
resource.type="cloud_run_revision"
resource.labels.service_name="slo-backend"
jsonPayload.message=~"collection"
```

### Alerting Policies

1. **Backend Service Error Rate > 1%**
2. **Database Connection Pool Exhausted**
3. **Data Collection Job Failed**
4. **Frontend 4xx/5xx Rate > 5%**

---

## 11. Future Enhancements (Phase 2)

- Redis/Memorystore for caching
- Google OAuth authentication
- User role-based access control
- Historical trend analysis
- Predictive error budget forecasting
- Slack/Email notifications for critical SLO breaches
- Export to PDF/CSV functionality
- Mobile responsive design improvements
- Real-time WebSocket updates

---

## 12. Cost Estimation (Monthly)

| Service | Configuration | Estimated Cost |
|---------|--------------|----------------|
| Cloud Run (Backend) | 1-10 instances, 1GB RAM | $20-50 |
| Cloud Run (Frontend) | 1-5 instances, 512MB RAM | $10-25 |
| Cloud SQL (PostgreSQL) | db-f1-micro | $7-15 |
| Artifact Registry | Storage | $5-10 |
| Cloud Scheduler | 1 job/day | $0.10 |
| Secret Manager | 4 secrets | $0.20 |
| **Total** | | **$42-100/month** |

---

## Summary

This architecture provides:
✅ Scalable microservices on Cloud Run
✅ Daily automated SLO data collection from 10+ projects
✅ Multi-level dashboard (Department → Project → CUJ → SLO)
✅ Actionable insights per organizational level
✅ Fully automated CI/CD with environment-based deployment
✅ Proper IAM configuration for cross-project monitoring
✅ Professional React UI with TypeScript
✅ FastAPI backend with async support
✅ PostgreSQL for reliable data storage

The system is production-ready, cost-effective, and extensible for Phase 2 enhancements!
