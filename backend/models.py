"""Relational tables for incident operations, inventory, approvals and audit history."""
from sqlalchemy import (Column,Integer,String,Float,Boolean,DateTime,ForeignKey,Text,JSON,
    CheckConstraint,UniqueConstraint,Index,func,text)
from sqlalchemy.orm import relationship
from .database import Base

class Incident(Base):
    """Stores the operator-reported incident and its latest model assessment."""
    __tablename__="incidents"
    id=Column(Integer,primary_key=True)
    incident_code=Column(String(40),unique=True,index=True,nullable=False)
    report_time=Column(DateTime,nullable=False)
    operator_name=Column(String(120),nullable=False)
    description=Column(Text,default="")
    latitude=Column(Float); longitude=Column(Float)
    state=Column(String(10)); city=Column(String(120)); county=Column(String(120))
    status=Column(String(40),default="Reported",nullable=False,index=True)
    # Operational observations are operator-reported, not model predictions.
    traffic_disruption_score=Column(Float)
    accessibility_constraint_score=Column(Float)
    road_obstruction=Column(Boolean,nullable=True,default=None)
    weather_hazard=Column(Boolean,nullable=True,default=None)
    model_inputs=Column(JSON,default=dict)
    predicted_severity=Column(Integer)
    severity_probabilities=Column(JSON)
    cluster_id=Column(Integer)
    cluster_profile=Column(String(120))
    cluster_distance=Column(Float)
    priority_score=Column(Float)
    priority_level=Column(String(30))
    priority_components=Column(JSON)
    created_at=Column(DateTime,server_default=text("CURRENT_TIMESTAMP"))
    updated_at=Column(DateTime,server_default=text("CURRENT_TIMESTAMP"),onupdate=func.now())
    assessments=relationship("IncidentAssessment",back_populates="incident",cascade="all, delete-orphan")
    recommendations=relationship("Recommendation",back_populates="incident")
    allocations=relationship("Allocation",back_populates="incident")
    interventions=relationship("Intervention",back_populates="incident")
    history=relationship("IncidentStatusHistory",back_populates="incident")

class IncidentAssessment(Base):
    """Keeps a historical snapshot of each prediction and priority assessment."""
    __tablename__="incident_assessments"
    id=Column(Integer,primary_key=True)
    incident_id=Column(Integer,ForeignKey("incidents.id",ondelete="CASCADE"),nullable=False,index=True)
    predicted_severity=Column(Integer)
    probabilities=Column(JSON)
    cluster_id=Column(Integer)
    cluster_profile=Column(String(120))
    cluster_distance=Column(Float)
    priority_score=Column(Float)
    priority_level=Column(String(30))
    components=Column(JSON)
    warnings=Column(JSON)
    created_at=Column(DateTime,server_default=text("CURRENT_TIMESTAMP"))
    incident=relationship("Incident",back_populates="assessments")

class Resource(Base):
    """Tracks DOT inventory quantities, location, and operational status."""
    __tablename__="resources"
    id=Column(Integer,primary_key=True)
    resource_code=Column(String(40),unique=True,index=True,nullable=False)
    name=Column(String(160),nullable=False)
    category=Column(String(80),nullable=False,index=True)
    description=Column(Text,default="")
    total_quantity=Column(Integer,nullable=False,default=0)
    available_quantity=Column(Integer,nullable=False,default=0)
    allocated_quantity=Column(Integer,nullable=False,default=0)
    location=Column(String(180))
    latitude=Column(Float); longitude=Column(Float)
    operational_status=Column(String(30),default="Operational",nullable=False)
    updated_at=Column(DateTime,server_default=text("CURRENT_TIMESTAMP"),onupdate=func.now())
    __table_args__=(
      CheckConstraint("total_quantity >= 0 AND available_quantity >= 0 AND allocated_quantity >= 0","ck_resource_nonnegative"),
      CheckConstraint("available_quantity + allocated_quantity <= total_quantity","ck_resource_inventory"),
    )

class Recommendation(Base):
    """Stores a proposed resource match awaiting human review."""
    __tablename__="recommendations"
    id=Column(Integer,primary_key=True)
    incident_id=Column(Integer,ForeignKey("incidents.id",ondelete="CASCADE"),nullable=False,index=True)
    resource_id=Column(Integer,ForeignKey("resources.id"),nullable=False,index=True)
    quantity=Column(Integer,nullable=False)
    reason=Column(Text,nullable=False)
    status=Column(String(30),default="Proposed",nullable=False,index=True)
    operator_note=Column(Text,default="")
    created_at=Column(DateTime,server_default=text("CURRENT_TIMESTAMP"))
    reviewed_at=Column(DateTime)
    incident=relationship("Incident",back_populates="recommendations")
    resource=relationship("Resource")
    __table_args__=(CheckConstraint("quantity > 0","ck_recommendation_positive"),)

class Allocation(Base):
    """Records approved resource assignments and their release lifecycle."""
    __tablename__="allocations"
    id=Column(Integer,primary_key=True)
    recommendation_id=Column(Integer,ForeignKey("recommendations.id"),nullable=False,unique=True)
    incident_id=Column(Integer,ForeignKey("incidents.id"),nullable=False,index=True)
    resource_id=Column(Integer,ForeignKey("resources.id"),nullable=False,index=True)
    quantity=Column(Integer,nullable=False)
    status=Column(String(20),default="Active",nullable=False,index=True)
    operator_name=Column(String(120),nullable=False)
    allocation_notes=Column(Text,default="")
    allocated_at=Column(DateTime,server_default=text("CURRENT_TIMESTAMP"))
    released_at=Column(DateTime)
    release_notes=Column(Text,default="")
    incident=relationship("Incident",back_populates="allocations")
    resource=relationship("Resource")
    recommendation=relationship("Recommendation")
    __table_args__=(CheckConstraint("quantity > 0","ck_allocation_positive"),)

class Intervention(Base):
    """Stores operator-recorded actions taken for an incident."""
    __tablename__="interventions"
    id=Column(Integer,primary_key=True)
    incident_id=Column(Integer,ForeignKey("incidents.id",ondelete="CASCADE"),nullable=False,index=True)
    allocation_id=Column(Integer,ForeignKey("allocations.id"))
    intervention_type=Column(String(80),nullable=False)
    notes=Column(Text,nullable=False)
    operator_name=Column(String(120),nullable=False)
    created_at=Column(DateTime,server_default=text("CURRENT_TIMESTAMP"))
    incident=relationship("Incident",back_populates="interventions")

class IncidentStatusHistory(Base):
    """Audits each change to an incident's workflow status."""
    __tablename__="incident_status_history"
    id=Column(Integer,primary_key=True)
    incident_id=Column(Integer,ForeignKey("incidents.id",ondelete="CASCADE"),nullable=False,index=True)
    from_status=Column(String(40)); to_status=Column(String(40),nullable=False)
    note=Column(Text,default="")
    operator_name=Column(String(120),nullable=False)
    created_at=Column(DateTime,server_default=text("CURRENT_TIMESTAMP"))
    incident=relationship("Incident",back_populates="history")

class PriorityConfig(Base):
    """Persists the active priority scoring weights and thresholds."""
    __tablename__="priority_config"
    id=Column(Integer,primary_key=True)
    config_key=Column(String(80),unique=True,nullable=False)
    config_value=Column(JSON,nullable=False)
    updated_at=Column(DateTime,server_default=text("CURRENT_TIMESTAMP"),onupdate=func.now())


class PriorityConfigHistory(Base):
    """Stores old and new values whenever priority configuration changes."""
    __tablename__="priority_config_history"
    id=Column(Integer,primary_key=True)
    config_key=Column(String(80),nullable=False,index=True)
    old_value=Column(JSON)
    new_value=Column(JSON,nullable=False)
    changed_by=Column(String(120),nullable=False)
    changed_at=Column(DateTime,server_default=text("CURRENT_TIMESTAMP"))

class History(Base):
    """Provides a general audit trail for changes to operational records."""
    __tablename__="history"
    id=Column(Integer,primary_key=True)
    action=Column(String(30),nullable=False,index=True)
    entity_type=Column(String(60),nullable=False,index=True)
    entity_id=Column(String(80),nullable=False,index=True)
    actor=Column(String(120),nullable=False,default="Unspecified operator")
    details=Column(JSON,nullable=False,default=dict)
    created_at=Column(DateTime,server_default=text("CURRENT_TIMESTAMP"),nullable=False,index=True)

class RecommendationRule(Base):
    """Defines configurable conditions for generating resource proposals."""
    __tablename__="recommendation_rules"
    id=Column(Integer,primary_key=True)
    name=Column(String(160),nullable=False,unique=True)
    condition=Column(JSON,nullable=False)
    resource_category=Column(String(80),nullable=False)
    quantity=Column(Integer,nullable=False)
    reason=Column(Text,nullable=False)
    enabled=Column(Boolean,default=True,nullable=False)
    __table_args__=(CheckConstraint("quantity > 0","ck_rule_positive"),)

Index("ix_incident_geo", Incident.latitude, Incident.longitude)
