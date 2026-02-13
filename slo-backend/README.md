# SLO Backend Service

FastAPI backend service for collecting and aggregating SLO data from multiple GCP projects.

## Features

- Collects SLO data from 10+ GCP projects daily
- Stores data in Cloud SQL (PostgreSQL)
- Provides REST API for frontend
- Calculates multi-level reliability metrics
- Generates actionable insights

## Project Structure

```
slo-backend/
├── .github/workflows/
│   └── deploy.yml          # CI/CD pipeline
├── app/
│   ├── __init__.py
│   ├── main.py             # FastAPI application
│   ├── database.py         # Database models and connection
│   ├── collector.py        # GCP data collection service
│   ├── aggregator.py       # Reliability calculation service
│   └── action_generator.py # Action items generator
├── Dockerfile
├── requirements.txt
└── .env.example
```

## Local Development

1. **Install dependencies:**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

2. **Configure environment:**
```bash
cp .env.example .env
# Edit .env with your values
```

3. **Run locally:**
```bash
uvicorn app.main:app --reload --port 8080
```

4. **Access API:**
- API: http://localhost:8080
- Docs: http://localhost:8080/docs

## API Endpoints

### Health & Status
- `GET /` - Service info
- `GET /api/v1/health` - Health check

### Level 1 - Department
- `GET /api/v1/department/reliability` - Department overview
- `GET /api/v1/projects` - All projects

### Level 2 - Project
- `GET /api/v1/projects/{project_id}` - Project detail
- `GET /api/v1/projects/{project_id}/cujs` - Project CUJs

### Level 3 - CUJ/SLO
- `GET /api/v1/cujs/{cuj_id}` - CUJ detail
- `GET /api/v1/cujs/{cuj_id}/slos` - CUJ SLOs

### Data Collection
- `POST /api/v1/collect` - Trigger manual collection

### Action Items
- `GET /api/v1/action-items/{level}?entity_id={id}` - Get action items

## Environment Variables

See `.env.example` for all required variables:

- `DB_HOST` - Cloud SQL connection string
- `DB_USER` - Database user
- `DB_PASSWORD` - Database password
- `DB_NAME` - Database name
- `MONITORED_PROJECTS` - Comma-separated project IDs

## Deployment

### Via GitHub Actions

Push to `main`, `staging`, or `dev` branch:

```bash
git push origin main
```

### Manual Deployment

```bash
gcloud run deploy slo-backend \
  --source . \
  --region us-central1 \
  --project your-project-id
```

## Database Schema

The service automatically creates tables on startup:
- `projects` - GCP projects
- `cujs` - Critical User Journeys
- `slos` - Service Level Objectives
- `slo_metrics` - Daily SLO snapshots
- `alerts` - Alert configurations
- `action_items` - Generated action items

## IAM Requirements

Service account needs these roles on monitored projects:
- `roles/monitoring.viewer`
- `roles/serviceusage.serviceUsageConsumer`
- `roles/run.viewer`
- `roles/compute.viewer`

On hosting project:
- `roles/cloudsql.client`
- `roles/run.invoker`

## Testing

```bash
# Test data collection
curl -X POST http://localhost:8080/api/v1/collect

# Get department reliability
curl http://localhost:8080/api/v1/department/reliability

# Get all projects
curl http://localhost:8080/api/v1/projects
```

## Monitoring

View logs:
```bash
gcloud logging read "resource.type=cloud_run_revision AND resource.labels.service_name=slo-backend" \
  --limit=50
```

## Troubleshooting

**Database connection issues:**
- Verify Cloud SQL instance is running
- Check service account has `cloudsql.client` role
- Verify connection string format: `/cloudsql/PROJECT:REGION:INSTANCE`

**Collection failures:**
- Check service account permissions on monitored projects
- Verify API is enabled: Cloud Monitoring API
- Check logs for specific error messages

## Support

See parent README for full setup instructions and architecture details.
