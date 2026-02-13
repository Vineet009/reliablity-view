from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import date
from typing import Dict, List, Optional

from app.database import Project, CUJ, SLO, SLOMetric


class ReliabilityAggregator:
    """Calculates and aggregates reliability metrics across levels"""
    
    def __init__(self, db: Session):
        self.db = db
        self.today = date.today()
    
    def get_department_reliability(self) -> Dict:
        """Calculate overall department reliability (average of all projects)"""
        projects = self.get_all_projects_with_reliability()
        
        if not projects:
            return {
                "reliability": 0.0,
                "total_projects": 0,
                "compliant_projects": 0,
                "at_risk_projects": 0,
                "breached_projects": 0
            }
        
        total_reliability = sum(p["reliability"] for p in projects)
        avg_reliability = total_reliability / len(projects)
        
        # Count projects by status
        compliant = sum(1 for p in projects if p["status"] == "compliant")
        at_risk = sum(1 for p in projects if p["status"] == "at_risk")
        breached = sum(1 for p in projects if p["status"] == "breached")
        
        return {
            "reliability": round(avg_reliability, 2),
            "total_projects": len(projects),
            "compliant_projects": compliant,
            "at_risk_projects": at_risk,
            "breached_projects": breached,
            "projects": projects
        }
    
    def get_all_projects_with_reliability(self) -> List[Dict]:
        """Get all projects with their reliability scores"""
        projects = self.db.query(Project).all()
        
        result = []
        for project in projects:
            reliability = self._calculate_project_reliability(project.id)
            
            result.append({
                "id": project.id,
                "gcp_project_id": project.gcp_project_id,
                "name": project.project_name,
                "description": project.description,
                "owner_email": project.owner_email,
                "reliability": reliability["reliability"],
                "status": reliability["status"],
                "total_cujs": reliability["total_cujs"],
                "error_budget_remaining": reliability["error_budget_remaining"]
            })
        
        return result
    
    def get_project_detail(self, project_id: int) -> Optional[Dict]:
        """Get detailed project information with reliability"""
        project = self.db.query(Project).filter(Project.id == project_id).first()
        
        if not project:
            return None
        
        reliability = self._calculate_project_reliability(project_id)
        cujs = self.get_project_cujs(project_id)
        
        return {
            "id": project.id,
            "gcp_project_id": project.gcp_project_id,
            "name": project.project_name,
            "description": project.description,
            "owner_email": project.owner_email,
            "reliability": reliability["reliability"],
            "status": reliability["status"],
            "total_cujs": reliability["total_cujs"],
            "error_budget_remaining": reliability["error_budget_remaining"],
            "cujs": cujs
        }
    
    def get_project_cujs(self, project_id: int) -> List[Dict]:
        """Get all CUJs for a project with reliability"""
        cujs = self.db.query(CUJ).filter(CUJ.project_id == project_id).all()
        
        result = []
        for cuj in cujs:
            reliability = self._calculate_cuj_reliability(cuj.id)
            
            result.append({
                "id": cuj.id,
                "project_id": cuj.project_id,
                "name": cuj.cuj_name,
                "description": cuj.description,
                "reliability": reliability["reliability"],
                "status": reliability["status"],
                "total_slos": reliability["total_slos"],
                "error_budget_remaining": reliability["error_budget_remaining"]
            })
        
        return result
    
    def get_cuj_detail(self, cuj_id: int) -> Optional[Dict]:
        """Get detailed CUJ information with reliability"""
        cuj = self.db.query(CUJ).filter(CUJ.id == cuj_id).first()
        
        if not cuj:
            return None
        
        reliability = self._calculate_cuj_reliability(cuj_id)
        slos = self.get_cuj_slos(cuj_id)
        
        return {
            "id": cuj.id,
            "project_id": cuj.project_id,
            "name": cuj.cuj_name,
            "description": cuj.description,
            "reliability": reliability["reliability"],
            "status": reliability["status"],
            "total_slos": reliability["total_slos"],
            "error_budget_remaining": reliability["error_budget_remaining"],
            "slos": slos
        }
    
    def get_cuj_slos(self, cuj_id: int) -> List[Dict]:
        """Get all SLOs for a CUJ with current metrics"""
        slos = self.db.query(SLO).filter(SLO.cuj_id == cuj_id).all()
        
        result = []
        for slo in slos:
            metrics = self._get_latest_slo_metrics(slo.id)
            
            result.append({
                "id": slo.id,
                "cuj_id": slo.cuj_id,
                "name": slo.slo_name,
                "type": slo.slo_type,
                "target_percentage": slo.target_percentage,
                "current_sli": metrics.get("current_sli", 0.0),
                "error_budget_remaining": metrics.get("error_budget_remaining", 0.0),
                "error_budget_consumed": metrics.get("error_budget_consumed", 0.0),
                "status": metrics.get("compliance_status", "unknown"),
                "gcp_resource_name": slo.gcp_resource_name,
                "gcp_resource_type": slo.gcp_resource_type
            })
        
        return result
    
    def _calculate_project_reliability(self, project_id: int) -> Dict:
        """Calculate project reliability (average of all CUJs)"""
        cujs = self.db.query(CUJ).filter(CUJ.project_id == project_id).all()
        
        if not cujs:
            return {
                "reliability": 0.0,
                "status": "unknown",
                "total_cujs": 0,
                "error_budget_remaining": 0.0
            }
        
        cuj_reliabilities = [self._calculate_cuj_reliability(cuj.id) for cuj in cujs]
        
        total_reliability = sum(cr["reliability"] for cr in cuj_reliabilities)
        avg_reliability = total_reliability / len(cuj_reliabilities)
        
        total_error_budget = sum(cr["error_budget_remaining"] for cr in cuj_reliabilities)
        avg_error_budget = total_error_budget / len(cuj_reliabilities)
        
        # Determine overall status
        status = self._determine_status(avg_reliability, avg_error_budget)
        
        return {
            "reliability": round(avg_reliability, 2),
            "status": status,
            "total_cujs": len(cujs),
            "error_budget_remaining": round(avg_error_budget, 2)
        }
    
    def _calculate_cuj_reliability(self, cuj_id: int) -> Dict:
        """Calculate CUJ reliability (average of all SLOs)"""
        slos = self.db.query(SLO).filter(SLO.cuj_id == cuj_id).all()
        
        if not slos:
            return {
                "reliability": 0.0,
                "status": "unknown",
                "total_slos": 0,
                "error_budget_remaining": 0.0
            }
        
        slo_metrics = [self._get_latest_slo_metrics(slo.id) for slo in slos]
        
        total_sli = sum(m.get("current_sli", 0.0) for m in slo_metrics)
        avg_sli = total_sli / len(slo_metrics)
        
        total_error_budget = sum(m.get("error_budget_remaining", 0.0) for m in slo_metrics)
        avg_error_budget = total_error_budget / len(slo_metrics)
        
        # Determine overall status
        status = self._determine_status(avg_sli, avg_error_budget)
        
        return {
            "reliability": round(avg_sli, 2),
            "status": status,
            "total_slos": len(slos),
            "error_budget_remaining": round(avg_error_budget, 2)
        }
    
    def _get_latest_slo_metrics(self, slo_id: int) -> Dict:
        """Get the latest metrics for an SLO"""
        metric = self.db.query(SLOMetric).filter(
            SLOMetric.slo_id == slo_id
        ).order_by(SLOMetric.collection_date.desc()).first()
        
        if not metric:
            return {
                "current_sli": 0.0,
                "error_budget_remaining": 0.0,
                "error_budget_consumed": 0.0,
                "compliance_status": "unknown"
            }
        
        return {
            "current_sli": metric.current_sli,
            "error_budget_remaining": metric.error_budget_remaining,
            "error_budget_consumed": metric.error_budget_consumed,
            "compliance_status": metric.compliance_status
        }
    
    def _determine_status(self, reliability: float, error_budget_remaining: float) -> str:
        """Determine status based on reliability and error budget"""
        if reliability >= 99.5 and error_budget_remaining >= 50:
            return "compliant"
        elif reliability >= 98.0 and error_budget_remaining >= 20:
            return "at_risk"
        else:
            return "breached"
