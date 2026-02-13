from sqlalchemy import create_engine, Column, Integer, String, Float, Date, DateTime, ForeignKey, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from datetime import datetime
import os

# Database configuration
DATABASE_URL = f"postgresql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}@{os.getenv('DB_HOST')}/{os.getenv('DB_NAME')}"

engine = create_engine(DATABASE_URL, pool_pre_ping=True, pool_size=10, max_overflow=20)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


# Database Models
class Project(Base):
    __tablename__ = "projects"
    
    id = Column(Integer, primary_key=True, index=True)
    gcp_project_id = Column(String(255), unique=True, nullable=False, index=True)
    project_name = Column(String(255), nullable=False)
    description = Column(Text)
    owner_email = Column(String(255))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    cujs = relationship("CUJ", back_populates="project")


class CUJ(Base):
    __tablename__ = "cujs"
    
    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(Integer, ForeignKey("projects.id"), nullable=False, index=True)
    cuj_name = Column(String(255), nullable=False)
    description = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    project = relationship("Project", back_populates="cujs")
    slos = relationship("SLO", back_populates="cuj")


class SLO(Base):
    __tablename__ = "slos"
    
    id = Column(Integer, primary_key=True, index=True)
    cuj_id = Column(Integer, ForeignKey("cujs.id"), nullable=False, index=True)
    slo_name = Column(String(255), nullable=False)
    slo_type = Column(String(50), nullable=False)  # availability, latency, error_rate, throughput
    target_percentage = Column(Float)
    gcp_resource_name = Column(String(500))
    gcp_resource_type = Column(String(100))  # cloud_run, load_balancer, gke_service
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    cuj = relationship("CUJ", back_populates="slos")
    metrics = relationship("SLOMetric", back_populates="slo")
    alerts = relationship("Alert", back_populates="slo")


class SLOMetric(Base):
    __tablename__ = "slo_metrics"
    
    id = Column(Integer, primary_key=True, index=True)
    slo_id = Column(Integer, ForeignKey("slos.id"), nullable=False, index=True)
    collection_date = Column(Date, nullable=False, index=True)
    current_sli = Column(Float)
    error_budget_remaining = Column(Float)
    error_budget_consumed = Column(Float)
    compliance_status = Column(String(20))  # compliant, at_risk, breached
    created_at = Column(DateTime, default=datetime.utcnow)
    
    slo = relationship("SLO", back_populates="metrics")


class Alert(Base):
    __tablename__ = "alerts"
    
    id = Column(Integer, primary_key=True, index=True)
    slo_id = Column(Integer, ForeignKey("slos.id"), nullable=False, index=True)
    alert_name = Column(String(255))
    alert_condition = Column(Text)
    firing_count = Column(Integer, default=0)
    last_fired_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    slo = relationship("SLO", back_populates="alerts")


class ActionItem(Base):
    __tablename__ = "action_items"
    
    id = Column(Integer, primary_key=True, index=True)
    level = Column(String(20), nullable=False, index=True)  # department, project, cuj
    entity_id = Column(Integer, index=True)
    priority = Column(String(20))  # critical, high, medium, low
    title = Column(String(255))
    description = Column(Text)
    status = Column(String(20), default='open')  # open, in_progress, resolved
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


# Dependency to get DB session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
