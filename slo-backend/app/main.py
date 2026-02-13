from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from typing import List
import os
from datetime import date

from app.database import get_db, engine
from app import models
from app.services.collector import SLOCollector
from app.services.aggregator import ReliabilityAggregator
from app.services.action_generator import ActionItemGenerator

# Create database tables
models.Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="SLO Monitoring API",
    description="Backend API for SLO monitoring dashboard",
    version="1.0.0"
)

# CORS configuration
origins = os.getenv("CORS_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def read_root():
    return {"message": "SLO Monitoring API", "version": "1.0.0"}


@app.get("/api/v1/health")
def health_check():
    return {"status": "healthy", "service": "slo-backend"}


@app.get("/api/v1/department/reliability")
def get_department_reliability(db: Session = Depends(get_db)):
    """Get overall department reliability (Level 1)"""
    aggregator = ReliabilityAggregator(db)
    return aggregator.get_department_reliability()


@app.get("/api/v1/projects")
def get_projects(db: Session = Depends(get_db)):
    """Get all projects with reliability (Level 1)"""
    aggregator = ReliabilityAggregator(db)
    return aggregator.get_all_projects_with_reliability()


@app.get("/api/v1/projects/{project_id}")
def get_project_detail(project_id: int, db: Session = Depends(get_db)):
    """Get project detail with reliability (Level 2)"""
    aggregator = ReliabilityAggregator(db)
    result = aggregator.get_project_detail(project_id)
    if not result:
        raise HTTPException(status_code=404, detail="Project not found")
    return result


@app.get("/api/v1/projects/{project_id}/cujs")
def get_project_cujs(project_id: int, db: Session = Depends(get_db)):
    """Get all CUJs for a project with reliability (Level 2)"""
    aggregator = ReliabilityAggregator(db)
    return aggregator.get_project_cujs(project_id)


@app.get("/api/v1/cujs/{cuj_id}")
def get_cuj_detail(cuj_id: int, db: Session = Depends(get_db)):
    """Get CUJ detail with reliability (Level 3)"""
    aggregator = ReliabilityAggregator(db)
    result = aggregator.get_cuj_detail(cuj_id)
    if not result:
        raise HTTPException(status_code=404, detail="CUJ not found")
    return result


@app.get("/api/v1/cujs/{cuj_id}/slos")
def get_cuj_slos(cuj_id: int, db: Session = Depends(get_db)):
    """Get all SLOs for a CUJ with current metrics (Level 3)"""
    aggregator = ReliabilityAggregator(db)
    return aggregator.get_cuj_slos(cuj_id)


@app.get("/api/v1/action-items/{level}")
def get_action_items(level: str, entity_id: int = None, db: Session = Depends(get_db)):
    """Get action items for a specific level (department, project, cuj)"""
    generator = ActionItemGenerator(db)
    
    if level not in ["department", "project", "cuj"]:
        raise HTTPException(status_code=400, detail="Invalid level")
    
    return generator.get_action_items(level, entity_id)


@app.post("/api/v1/collect")
async def trigger_collection(db: Session = Depends(get_db)):
    """Manually trigger SLO data collection from all monitored projects"""
    collector = SLOCollector(db)
    
    try:
        result = await collector.collect_all_projects()
        
        # Generate action items after collection
        generator = ActionItemGenerator(db)
        generator.generate_all_action_items()
        
        return {
            "status": "success",
            "message": "Data collection completed",
            "projects_processed": result.get("projects_processed", 0),
            "slos_updated": result.get("slos_updated", 0)
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Collection failed: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8080)
