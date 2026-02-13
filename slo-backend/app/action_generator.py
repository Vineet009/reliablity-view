from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import List, Dict, Optional
from datetime import date

from app.database import ActionItem, Project, CUJ, SLO, SLOMetric


class ActionItemGenerator:
    """Generates actionable insights based on SLO data"""
    
    def __init__(self, db: Session):
        self.db = db
        self.today = date.today()
    
    def generate_all_action_items(self):
        """Generate action items for all levels"""
        # Clear existing action items for today
        self.db.query(ActionItem).delete()
        self.db.commit()
        
        # Generate department-level action items
        self._generate_department_actions()
        
        # Generate project-level action items
        projects = self.db.query(Project).all()
        for project in projects:
            self._generate_project_actions(project.id)
        
        # Generate CUJ-level action items
        cujs = self.db.query(CUJ).all()
        for cuj in cujs:
            self._generate_cuj_actions(cuj.id)
        
        self.db.commit()
    
    def get_action_items(self, level: str, entity_id: Optional[int] = None) -> List[Dict]:
        """Get action items for a specific level"""
        query = self.db.query(ActionItem).filter(ActionItem.level == level)
        
        if entity_id is not None:
            query = query.filter(ActionItem.entity_id == entity_id)
        
        items = query.order_by(
            ActionItem.priority.desc(),
            ActionItem.created_at.desc()
        ).all()
        
        return [
            {
                "id": item.id,
                "level": item.level,
                "entity_id": item.entity_id,
                "priority": item.priority,
                "title": item.title,
                "description": item.description,
                "status": item.status
            }
            for item in items
        ]
    
    def _generate_department_actions(self):
        """Generate department-level action items"""
        # Find projects with low reliability
        projects = self.db.query(Project).all()
        
        low_reliability_projects = []
        for project in projects:
            avg_sli = self._get_project_avg_sli(project.id)
            if avg_sli < 99.5:
                low_reliability_projects.append({
                    "name": project.project_name,
                    "reliability": avg_sli
                })
        
        if low_reliability_projects:
            project_names = ", ".join([p["name"] for p in low_reliability_projects[:3]])
            action = ActionItem(
                level="department",
                priority="high",
                title=f"{len(low_reliability_projects)} projects below 99.5% target",
                description=f"Projects requiring attention: {project_names}. "
                           f"Review with application owners to identify root causes and improvement plans.",
                status="open"
            )
            self.db.add(action)
        
        # Check for error budget burn trends
        total_projects = len(projects)
        if total_projects > 0:
            action = ActionItem(
                level="department",
                priority="medium",
                title="Review error budget burn rate trends",
                description="Analyze error budget consumption patterns across all projects to identify systemic issues.",
                status="open"
            )
            self.db.add(action)
    
    def _generate_project_actions(self, project_id: int):
        """Generate project-level action items"""
        project = self.db.query(Project).filter(Project.id == project_id).first()
        if not project:
            return
        
        cujs = self.db.query(CUJ).filter(CUJ.project_id == project_id).all()
        
        at_risk_cujs = []
        for cuj in cujs:
            avg_sli = self._get_cuj_avg_sli(cuj.id)
            if avg_sli < 99.0:
                at_risk_cujs.append({
                    "name": cuj.cuj_name,
                    "reliability": avg_sli
                })
        
        if at_risk_cujs:
            cuj_names = ", ".join([c["name"] for c in at_risk_cujs[:2]])
            action = ActionItem(
                level="project",
                entity_id=project_id,
                priority="critical" if len(at_risk_cujs) > 2 else "high",
                title=f"{len(at_risk_cujs)} CUJs at risk or breached",
                description=f"Critical user journeys needing attention: {cuj_names}. "
                           f"Coordinate with SRE team to investigate and remediate.",
                status="open"
            )
            self.db.add(action)
        
        # Check for specific patterns
        avg_sli = self._get_project_avg_sli(project_id)
        if avg_sli < 98.0:
            action = ActionItem(
                level="project",
                entity_id=project_id,
                priority="critical",
                title="Project reliability critically low",
                description=f"Overall project reliability at {avg_sli:.2f}%. "
                           f"Immediate action required. Review recent changes and deployment history.",
                status="open"
            )
            self.db.add(action)
    
    def _generate_cuj_actions(self, cuj_id: int):
        """Generate CUJ-level action items"""
        cuj = self.db.query(CUJ).filter(CUJ.id == cuj_id).first()
        if not cuj:
            return
        
        slos = self.db.query(SLO).filter(SLO.cuj_id == cuj_id).all()
        
        breached_slos = []
        at_risk_slos = []
        
        for slo in slos:
            metrics = self._get_latest_slo_metrics(slo.id)
            if metrics and metrics.compliance_status == "breached":
                breached_slos.append(slo)
            elif metrics and metrics.compliance_status == "at_risk":
                at_risk_slos.append(slo)
        
        # Critical: Breached SLOs
        if breached_slos:
            slo_names = ", ".join([s.slo_name for s in breached_slos[:2]])
            metrics = self._get_latest_slo_metrics(breached_slos[0].id)
            eb_remaining = metrics.error_budget_remaining if metrics else 0
            
            action = ActionItem(
                level="cuj",
                entity_id=cuj_id,
                priority="critical",
                title=f"{len(breached_slos)} SLO(s) breached",
                description=f"Breached SLOs: {slo_names}. "
                           f"Error budget: {eb_remaining:.1f}% remaining. "
                           f"Immediate investigation required. Check recent deployments, infrastructure changes, and dependency health.",
                status="open"
            )
            self.db.add(action)
        
        # High: At-risk SLOs
        if at_risk_slos:
            slo_names = ", ".join([s.slo_name for s in at_risk_slos[:2]])
            action = ActionItem(
                level="cuj",
                entity_id=cuj_id,
                priority="high",
                title=f"{len(at_risk_slos)} SLO(s) at risk",
                description=f"At-risk SLOs: {slo_names}. "
                           f"Monitor closely and prepare mitigation plans.",
                status="open"
            )
            self.db.add(action)
        
        # Specific technical actions
        for slo in slos:
            metrics = self._get_latest_slo_metrics(slo.id)
            if metrics and metrics.error_budget_remaining < 20:
                if slo.slo_type == "latency":
                    action = ActionItem(
                        level="cuj",
                        entity_id=cuj_id,
                        priority="high",
                        title="Latency trending up - investigate database",
                        description="P95 latency SLO at risk. Check database query performance, connection pools, and indexes.",
                        status="open"
                    )
                    self.db.add(action)
                elif slo.slo_type == "availability":
                    action = ActionItem(
                        level="cuj",
                        entity_id=cuj_id,
                        priority="high",
                        title="Review recent deployment changes",
                        description="Availability SLO degraded. Correlate with recent deployments or configuration changes.",
                        status="open"
                    )
                    self.db.add(action)
    
    def _get_project_avg_sli(self, project_id: int) -> float:
        """Calculate average SLI for a project"""
        cujs = self.db.query(CUJ).filter(CUJ.project_id == project_id).all()
        if not cujs:
            return 0.0
        
        total = sum(self._get_cuj_avg_sli(cuj.id) for cuj in cujs)
        return total / len(cujs)
    
    def _get_cuj_avg_sli(self, cuj_id: int) -> float:
        """Calculate average SLI for a CUJ"""
        slos = self.db.query(SLO).filter(SLO.cuj_id == cuj_id).all()
        if not slos:
            return 0.0
        
        total = 0.0
        count = 0
        for slo in slos:
            metrics = self._get_latest_slo_metrics(slo.id)
            if metrics:
                total += metrics.current_sli
                count += 1
        
        return total / count if count > 0 else 0.0
    
    def _get_latest_slo_metrics(self, slo_id: int) -> Optional[SLOMetric]:
        """Get latest metrics for an SLO"""
        return self.db.query(SLOMetric).filter(
            SLOMetric.slo_id == slo_id
        ).order_by(SLOMetric.collection_date.desc()).first()
