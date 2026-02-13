# SLO Frontend Service

React TypeScript SPA for visualizing SLO data across multiple organizational levels.

## Features

- 3-level dashboard (Department → Project → CUJ → SLO)
- Real-time reliability metrics
- Interactive navigation
- Context-aware action items
- Responsive design
- Professional UI with status indicators

## Project Structure

```
slo-frontend/
├── .github/workflows/
│   └── deploy.yml              # CI/CD pipeline
├── src/
│   ├── components/
│   │   ├── Level1/            # Department overview
│   │   ├── Level2/            # Project detail
│   │   ├── Level3/            # CUJ/SLO detail
│   │   └── shared/            # Shared components
│   ├── services/
│   │   └── api.ts             # Backend API client
│   ├── App.tsx                # Main app component
│   └── index.tsx              # Entry point
├── nginx/
│   └── nginx.conf             # Production server config
├── public/
├── Dockerfile
├── package.json
└── .env.example
```

## Local Development

1. **Install dependencies:**
```bash
npm install
```

2. **Configure environment:**
```bash
cp .env.example .env
# Edit .env with backend URL
```

3. **Run development server:**
```bash
npm start
```

4. **Access application:**
- App: http://localhost:3000

## Environment Variables

Create `.env` file:

```env
REACT_APP_API_URL=http://localhost:8080
REACT_APP_ENV=development
REACT_APP_DEPARTMENT_NAME=Engineering
```

## Available Scripts

- `npm start` - Start development server
- `npm build` - Build for production
- `npm test` - Run tests
- `npm run eject` - Eject from Create React App

## Dashboard Levels

### Level 1 - Department Overview
**Audience:** Management, Department Heads

**Features:**
- Overall department reliability gauge
- Project count and status breakdown
- All projects grid with cards
- High-level action items

**Navigation:** Click project card → Level 2

### Level 2 - Project Detail
**Audience:** Product Owners, Application Owners

**Features:**
- Project reliability score
- CUJ breakdown
- Error budget status
- Project-specific action items

**Navigation:** Click CUJ card → Level 3

### Level 3 - CUJ/SLO Detail
**Audience:** SRE, DevOps, Engineers

**Features:**
- Individual SLO metrics
- Availability, Latency, Error Rate, Throughput
- Resource information
- Technical action items

## Component Structure

### Shared Components
- `ReliabilityGauge` - Circular reliability gauge
- `StatusBadge` - Color-coded status indicator
- `ErrorBudgetBar` - Progress bar for error budget
- `LoadingSpinner` - Loading state
- `Navigation` - Breadcrumb navigation

### Level Components
Each level has:
- Main container component
- Card components for items
- Action items section

## API Integration

Backend API is called via `src/services/api.ts`:

```typescript
import { fetchDepartmentReliability } from './services/api';

const data = await fetchDepartmentReliability();
```

## Styling

Uses CSS modules for component-specific styles:
- Global styles in `src/styles/globals.css`
- Component styles in `ComponentName.css`

## Build for Production

```bash
npm run build
```

Builds to `build/` directory with optimized production bundle.

## Deployment

### Via GitHub Actions

Push to `main`, `staging`, or `dev` branch:

```bash
git push origin main
```

### Manual Deployment

```bash
# Build Docker image
docker build -t slo-frontend .

# Deploy to Cloud Run
gcloud run deploy slo-frontend \
  --image slo-frontend \
  --region us-central1 \
  --project your-project-id
```

## Docker Build

Multi-stage build:
1. **Build stage:** Compiles React app
2. **Production stage:** Serves via nginx

Build args:
- `REACT_APP_API_URL` - Backend URL
- `REACT_APP_ENV` - Environment name

## Nginx Configuration

Production server uses custom nginx config:
- SPA routing (serves index.html for all routes)
- Static asset caching
- Gzip compression
- Security headers
- Health check endpoint at `/health`

## Testing Locally with Docker

```bash
# Build
docker build \
  --build-arg REACT_APP_API_URL=http://localhost:8080 \
  -t slo-frontend .

# Run
docker run -p 80:80 slo-frontend

# Access
open http://localhost
```

## Browser Support

- Chrome/Edge (latest)
- Firefox (latest)
- Safari (latest)

## Responsive Design

- Desktop: Full multi-column grid
- Tablet: Adaptive column layout
- Mobile: Single column stack

## Troubleshooting

**Can't connect to backend:**
- Verify `REACT_APP_API_URL` is correct
- Check CORS settings on backend
- Verify backend is running

**Build fails:**
- Clear node_modules: `rm -rf node_modules && npm install`
- Check Node version: Node 18+ required

**Deployment fails:**
- Verify build args are set in GitHub workflow
- Check service account permissions

## Support

See parent README for full setup instructions and architecture details.
