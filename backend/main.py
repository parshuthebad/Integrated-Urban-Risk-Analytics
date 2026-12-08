"""FastAPI application for the State DOT/TMC incident decision-support prototype."""
from __future__ import annotations
import os,uuid,csv,io,json,math
from contextlib import asynccontextmanager
from datetime import datetime,timezone,timedelta
from pathlib import Path
from fastapi import FastAPI,Depends,HTTPException,Response
from fastapi.encoders import jsonable_encoder
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import select,func
from sqlalchemy.exc import IntegrityError
from .database import Base,engine,get_db,SessionLocal
from . import models
from .schemas.operations import (IncidentCreate,IncidentUpdate,ResourceCreate,ResourceUpdate,
    ReviewRecommendation,ReleaseAllocation,InterventionCreate,InterventionUpdate,StatusChange)
from .services.priority import DEFAULT_WEIGHTS,DEFAULT_THRESHOLDS,calculate_priority,severity_score
from .services.inference import InferenceService
from .services.recommendations import rule_matches

inference=InferenceService(os.getenv("MODEL_DIR","models"))
# Creates database tables and inserts default configuration and clearly labeled demo inventory.
def initialize_database():
    """Create missing tables and seed default configuration and demo inventory."""
    Base.metadata.create_all(bind=engine)
    db=SessionLocal()
    try:
        if not db.query(models.PriorityConfig).filter_by(config_key="weights").first():
            db.add(models.PriorityConfig(config_key="weights",config_value=DEFAULT_WEIGHTS))
        if not db.query(models.PriorityConfig).filter_by(config_key="thresholds").first():
            db.add(models.PriorityConfig(config_key="thresholds",config_value=DEFAULT_THRESHOLDS))
        defaults=[
          ("High-impact obstruction support",{"min_severity":3,"road_obstruction":True},"Road maintenance crews",1,"Predicted traffic-impact severity is high and operator reports an obstruction."),
          ("High disruption traffic control",{"min_disruption":60},"Traffic management personnel",2,"Operator-reported disruption is high; traffic management support may be useful."),
          ("Diversion signage for major disruption",{"min_disruption":70},"Traffic diversion equipment and signage",2,"High operator-reported disruption may require a diversion plan."),
          ("Weather-related inspection",{"weather_hazard":True},"Road inspection teams",1,"Operator reports a weather/environmental hazard requiring inspection.")
        ]
        for name,condition,category,qty,reason in defaults:
            if not db.query(models.RecommendationRule).filter_by(name=name).first():
                db.add(models.RecommendationRule(name=name,condition=condition,resource_category=category,quantity=qty,reason=reason))
        # Clearly labelled demonstration inventory; replace with the DOT's verified inventory.
        if db.query(models.Resource).count()==0:
            demo=[
              ("DEMO-PER-001","Traffic management personnel pool","Traffic management personnel",12),
              ("DEMO-INS-001","Road inspection team","Road inspection teams",4),
              ("DEMO-MNT-001","Road maintenance crew","Road maintenance crews",5),
              ("DEMO-VEH-001","DOT operational vehicle","DOT operational vehicles",8),
              ("DEMO-CLR-001","Road clearance equipment set","Road clearance and maintenance equipment",3),
              ("DEMO-TTC-001","Temporary traffic control kit","Temporary traffic control equipment",10),
              ("DEMO-DIV-001","Diversion signage set","Traffic diversion equipment and signage",6)]
            for code,name,category,qty in demo:
                db.add(models.Resource(resource_code=code,name=name,category=category,
                  description="DEMONSTRATION INVENTORY ONLY - replace with verified State DOT inventory.",
                  total_quantity=qty,available_quantity=qty,allocated_quantity=0,
                  location="Demo location - configure actual depot",operational_status="Operational"))
        db.commit()
    finally: db.close()


@asynccontextmanager
async def lifespan(app):
    """Initialize database state once before serving API requests."""
    initialize_database()
    yield

# Defines the valid incident workflow states and allowed transitions between them.
STATUSES=["Reported","Under Assessment","Awaiting Approval","Resources Allocated","In Progress","Resolved","Closed"]
TRANSITIONS={
 "Reported":{"Under Assessment","Awaiting Approval"},
 "Under Assessment":{"Awaiting Approval","Reported"},
 "Awaiting Approval":{"Resources Allocated","Under Assessment"},
 "Resources Allocated":{"In Progress","Resolved"},
 "In Progress":{"Resolved"},
 "Resolved":{"Closed","In Progress"},
 "Closed":set()
}
# Lists resource categories shared by API responses, forms, and recommendation rules.
RESOURCE_CATEGORIES=[
 "Traffic management personnel","Road inspection teams","Road maintenance crews",
 "DOT operational vehicles","Road clearance and maintenance equipment",
 "Temporary traffic control equipment","Traffic diversion equipment and signage"]


app=FastAPI(title="Integrated Urban Risk Analytics and Resource Prioritization System",
    version="1.0.0",description="State DOT Transportation Management Center decision-support application.",lifespan=lifespan)
# Allows browser requests only from the configured frontend origins.
origins=os.getenv("CORS_ORIGINS","http://127.0.0.1:5500,http://localhost:5500").split(",")
app.add_middleware(CORSMiddleware,allow_origins=origins,allow_credentials=False,allow_methods=["*"],allow_headers=["*"])

# Converts an ORM incident into the stable JSON structure used by API responses.
def _incident_dict(x):
    return {"id":x.id,"incident_code":x.incident_code,"report_time":x.report_time.isoformat(),
      "operator_name":x.operator_name,"description":x.description,"latitude":x.latitude,"longitude":x.longitude,
      "state":x.state,"city":x.city,"county":x.county,"status":x.status,
      "traffic_disruption_score":x.traffic_disruption_score,
      "accessibility_constraint_score":x.accessibility_constraint_score,"road_obstruction":x.road_obstruction,
      "weather_hazard":x.weather_hazard,"predicted_severity":x.predicted_severity,
      "severity_probabilities":x.severity_probabilities,"cluster_id":x.cluster_id,
      "cluster_profile":x.cluster_profile,"cluster_distance":x.cluster_distance,
      "priority_score":x.priority_score,"priority_level":x.priority_level,
      "priority_components":x.priority_components,"model_inputs":x.model_inputs,
      "created_at":x.created_at.isoformat() if x.created_at else None}

# Adds a structured audit record for a create, update, delete, or workflow action.
def _record_change(db,action,entity_type,entity_id,actor,details):
    db.add(models.History(action=action,entity_type=entity_type,entity_id=str(entity_id),
      actor=(actor or "Unspecified operator")[:120],details=jsonable_encoder(details)))

# Serializes only the selected model fields for before-and-after audit snapshots.
def _record_values(item,fields):
    return jsonable_encoder({field:getattr(item,field) for field in fields})

# Reads a persisted configuration value, falling back to its application default.
def _config(db,key,default):
    row=db.query(models.PriorityConfig).filter_by(config_key=key).first()
    return row.config_value if row else default

def _assess(db,incident):
    """Combine stored incident inputs with known location/time before model assessment."""
    inputs=dict(incident.model_inputs or {})
    inputs.setdefault("Start_Time",incident.report_time.isoformat())
    if incident.latitude is not None: inputs.setdefault("Start_Lat",incident.latitude)
    if incident.longitude is not None: inputs.setdefault("Start_Lng",incident.longitude)
    if incident.state: inputs.setdefault("State",incident.state)
    output=inference.assess(inputs)
    incident.predicted_severity=output["severity"]
    incident.severity_probabilities=output["probabilities"]
    incident.cluster_id=output["cluster_id"]
    incident.cluster_profile=output.get("cluster_profile")
    incident.cluster_distance=output["cluster_distance"]
    geo_score=None
    if incident.latitude is not None and incident.longitude is not None:
        geo_path=Path("reports/eda/geo_grid.json")
        if geo_path.exists():
            grid=json.loads(geo_path.read_text())
            size=float(grid["grid_size_degrees"])
            latbin=(int(incident.latitude/size))*size
            lngbin=(int(incident.longitude/size))*size
            cell=grid["cells"].get(f"{latbin:.2f}|{lngbin:.2f}")
            if cell: geo_score=float(cell["score"])
            else: geo_score=None
    components={
      "severity":severity_score(output["severity"]),
      "traffic_disruption":incident.traffic_disruption_score,
      "geographical_context":geo_score,
      "historical_profile":output.get("historical_profile_score"),
      "weather_environment":(100.0 if incident.weather_hazard else 0.0) if incident.weather_hazard is not None else None,
      "accessibility_constraints":incident.accessibility_constraint_score
    }
    priority=calculate_priority(components,_config(db,"weights",DEFAULT_WEIGHTS),
                                _config(db,"thresholds",DEFAULT_THRESHOLDS))
    incident.priority_score=priority["score"]; incident.priority_level=priority["level"]
    incident.priority_components=priority
    db.add(models.IncidentAssessment(incident=incident,predicted_severity=output["severity"],
      probabilities=output["probabilities"],cluster_id=output["cluster_id"],
      cluster_distance=output["cluster_distance"],priority_score=priority["score"],
      priority_level=priority["level"],components=priority,warnings=output["warnings"]))
    return output,priority

@app.get("/")
# Provides a small API overview and documents the system's intended operational scope.
def root():
    return {"application":app.title,"status":"running","docs":"/docs","scope":"manual incident workflows; the frontend separately displays a keyless Austin-only public traffic feed; no automatic dispatch"}

@app.head("/")
# Answers platform availability probes without returning a response body.
def root_head():
    return Response(status_code=200)

@app.get("/health")
# Checks database connectivity and reports whether both inference artifacts loaded.
def health():
    from sqlalchemy import text as sql_text
    try:
        with engine.connect() as connection: connection.execute(sql_text("SELECT 1"))
        db_ok=True
    except Exception: db_ok=False
    return {"status":"ok" if db_ok else "degraded","database_connected":db_ok,
      "severity_model_loaded":inference.supervised is not None,
      "clustering_model_loaded":inference.cluster is not None}

@app.get("/api/meta")
# Returns supported incident statuses, resource categories, and model feature names.
def meta():
    return {"statuses":STATUSES,"resource_categories":RESOURCE_CATEGORIES,
      "model_features":["Start_Lat","Start_Lng","Temperature(F)","Humidity(%)","Pressure(in)","Visibility(mi)",
        "Wind_Speed(mph)","Precipitation(in)","Wind_Chill(F)","Start_Time","State","Weather_Condition",
        "Wind_Direction","Sunrise_Sunset","Amenity","Bump","Crossing","Give_Way","Junction","No_Exit",
        "Railway","Roundabout","Station","Stop","Traffic_Calming","Traffic_Signal","Turning_Loop"]}

@app.get("/api/dashboard")
# Aggregates current operations and historical analytics for the overview dashboard.
def dashboard(db:Session=Depends(get_db)):
    total=db.query(models.Incident).count()
    open_count=db.query(models.Incident).filter(models.Incident.status!="Closed").count()
    critical=db.query(models.Incident).filter(models.Incident.priority_level=="Critical Priority").count()
    resources=db.query(models.Resource).all()
    hist=Path("reports/eda/analytics.json")
    historical=json.loads(hist.read_text()) if hist.exists() else {}
    return {"historical":historical,"registered_incidents":total,"open_incidents":open_count,
      "critical_priority_incidents":critical,"resources_available":sum(r.available_quantity for r in resources),
      "resources_allocated":sum(r.allocated_quantity for r in resources),
      "incidents_by_status":{s:db.query(models.Incident).filter_by(status=s).count() for s in STATUSES},
      "incidents_by_priority":{s:db.query(models.Incident).filter_by(priority_level=s).count()
        for s in ["Critical Priority","High Priority","Medium Priority","Low Priority"]}}

# Builds the reusable incident query and validates optional date boundaries.
def _filtered_incident_query(db,status=None,priority=None,severity=None,date_from=None,date_to=None):
    q=db.query(models.Incident)
    if status: q=q.filter_by(status=status)
    if priority: q=q.filter_by(priority_level=priority)
    if severity is not None: q=q.filter_by(predicted_severity=severity)
    try:
        if date_from: q=q.filter(models.Incident.report_time>=datetime.fromisoformat(date_from))
        if date_to: q=q.filter(models.Incident.report_time<datetime.fromisoformat(date_to)+timedelta(days=1))
    except ValueError: raise HTTPException(422,"Dates must use YYYY-MM-DD format.")
    if date_from and date_to and datetime.fromisoformat(date_from)>datetime.fromisoformat(date_to):
        raise HTTPException(422,"date_from must be on or before date_to.")
    return q

@app.get("/api/incidents")
# Searches, filters, sorts, and paginates incident records for the register.
def list_incidents(search:str|None=None,status:str|None=None,priority:str|None=None,severity:int|None=None,
                   date_from:str|None=None,date_to:str|None=None,sort_by:str="created_at",sort_order:str="desc",
                   limit:int=100,offset:int=0,db:Session=Depends(get_db)):
    q=_filtered_incident_query(db,status,priority,severity,date_from,date_to)
    if search:
        term=f"%{search}%"; q=q.filter((models.Incident.incident_code.like(term))|
          (models.Incident.description.like(term))|(models.Incident.city.like(term)))
    allowed={"created_at":models.Incident.created_at,"report_time":models.Incident.report_time,
      "priority_score":models.Incident.priority_score,"predicted_severity":models.Incident.predicted_severity,
      "status":models.Incident.status,"incident_code":models.Incident.incident_code}
    if sort_by not in allowed or sort_order not in {"asc","desc"}:
        raise HTTPException(422,"Unsupported incident sort field or order.")
    column=allowed[sort_by]
    ordering=column.asc() if sort_order=="asc" else column.desc()
    return [_incident_dict(x) for x in q.order_by(ordering).offset(offset).limit(min(limit,500)).all()]

@app.post("/api/incidents",status_code=201)
# Creates an incident, records its initial assessment, and audits the registration.
def create_incident(payload:IncidentCreate,db:Session=Depends(get_db)):
    code=payload.incident_code or f"TMC-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    incident=models.Incident(incident_code=code,**payload.model_dump(exclude={"incident_code"}))
    db.add(incident)
    try:
        db.flush()
        output,priority=_assess(db,incident)
        db.add(models.IncidentStatusHistory(incident=incident,from_status=None,to_status="Reported",
            operator_name=incident.operator_name,note="Incident registered"))
        _record_change(db,"create","incident",incident.id,incident.operator_name,
          {"incident_code":incident.incident_code,"values":payload.model_dump()})
        db.commit(); db.refresh(incident)
        return {"incident":_incident_dict(incident),"assessment":output,"priority":priority}
    except IntegrityError:
        db.rollback(); raise HTTPException(409,"Incident code already exists.")
    except Exception as exc:
        db.rollback(); raise HTTPException(400,f"Incident could not be assessed or saved: {exc}")

@app.get("/api/incidents/{incident_id}")
# Returns one incident together with its assessment and related workflow history.
def get_incident(incident_id:int,db:Session=Depends(get_db)):
    x=db.get(models.Incident,incident_id)
    if not x: raise HTTPException(404,"Incident not found")
    return {"incident":_incident_dict(x),
      "assessments":[{"id":a.id,"created_at":a.created_at.isoformat(),"severity":a.predicted_severity,
        "probabilities":a.probabilities,"cluster_id":a.cluster_id,"priority_score":a.priority_score,
        "priority_level":a.priority_level,"components":a.components,"warnings":a.warnings} for a in x.assessments],
      "recommendations":[{"id":r.id,"resource":r.resource.name,"quantity":r.quantity,"reason":r.reason,"status":r.status} for r in x.recommendations],
      "allocations":[{"id":a.id,"resource":a.resource.name,"quantity":a.quantity,"status":a.status} for a in x.allocations],
      "interventions":[{"id":i.id,"type":i.intervention_type,"notes":i.notes,"operator":i.operator_name,"created_at":i.created_at.isoformat()} for i in x.interventions],
      "status_history":[{"from":h.from_status,"to":h.to_status,"note":h.note,"operator":h.operator_name,"created_at":h.created_at.isoformat()} for h in x.history]}

@app.put("/api/incidents/{incident_id}")
# Updates an incident, reruns assessment, and records the changed values.
def update_incident(incident_id:int,payload:IncidentUpdate,db:Session=Depends(get_db)):
    x=db.get(models.Incident,incident_id)
    if not x: raise HTTPException(404,"Incident not found")
    data=payload.model_dump(exclude_unset=True)
    before=_record_values(x,data.keys())
    for k,v in data.items(): setattr(x,k,v)
    try:
        _assess(db,x)
        _record_change(db,"update","incident",x.id,payload.operator_name,
          {"before":before,"after":data})
        db.commit(); db.refresh(x); return _incident_dict(x)
    except Exception as exc: db.rollback(); raise HTTPException(400,str(exc))

@app.delete("/api/incidents/{incident_id}")
# Deletes an incident only when allocation history does not require preserving it.
def delete_incident(incident_id:int,db:Session=Depends(get_db)):
    x=db.get(models.Incident,incident_id)
    if not x: raise HTTPException(404,"Incident not found")
    if x.allocations:
        raise HTTPException(409,"Cannot delete an incident with allocation history; preserve the audit trail.")
    deleted_values=_record_values(x,["incident_code","report_time","operator_name","description","city","state","status"])
    for child in list(x.recommendations):
        _record_change(db,"delete","recommendation",child.id,x.operator_name,
          _record_values(child,["resource_id","quantity","reason","status"]))
        db.delete(child)
    for child in list(x.interventions):
        _record_change(db,"delete","intervention",child.id,x.operator_name,
          _record_values(child,["intervention_type","notes","operator_name"]))
        db.delete(child)
    for child in list(x.history): db.delete(child)
    for child in list(x.assessments): db.delete(child)
    db.delete(x)
    _record_change(db,"delete","incident",x.id,x.operator_name,deleted_values)
    db.commit(); return {"deleted":True,"incident_id":incident_id}

@app.post("/api/incidents/{incident_id}/recommendations")
# Creates matching resource proposals without allocating inventory.
def generate_recommendations(incident_id:int,db:Session=Depends(get_db)):
    x=db.get(models.Incident,incident_id)
    if not x: raise HTTPException(404,"Incident not found")
    rules=db.query(models.RecommendationRule).filter_by(enabled=True).all()
    created=[]
    for rule in rules:
        if not rule_matches(rule,x): continue
        resources=db.query(models.Resource).filter_by(category=rule.resource_category,operational_status="Operational").all()
        for resource in resources:
            if resource.available_quantity<=0: continue
            existing=db.query(models.Recommendation).filter_by(incident_id=x.id,resource_id=resource.id,status="Proposed").first()
            if existing: continue
            rec=models.Recommendation(incident_id=x.id,resource_id=resource.id,
              quantity=min(rule.quantity,resource.available_quantity),reason=rule.reason,status="Proposed")
            db.add(rec); created.append(rec)
    if created:
        db.flush()
        for rec in created:
            _record_change(db,"create","recommendation",rec.id,"Recommendation engine",
              {"incident_code":x.incident_code,"resource":rec.resource.name,
               "quantity":rec.quantity,"reason":rec.reason})
    old_status=x.status
    if created and x.status in ["Reported","Under Assessment"]: x.status="Awaiting Approval"
    if x.status!=old_status:
        _record_change(db,"update","incident",x.id,"Recommendation engine",
          {"before":{"status":old_status},"after":{"status":x.status}})
    db.commit()
    return [{"id":r.id,"resource_id":r.resource_id,"resource":r.resource.name,"category":r.resource.category,"quantity":r.quantity,
      "available":r.resource.available_quantity,"reason":r.reason,"status":r.status} for r in created]

@app.get("/api/recommendations")
# Lists proposed and reviewed recommendations, optionally filtered by status.
def list_recommendations(status:str|None=None,db:Session=Depends(get_db)):
    q=db.query(models.Recommendation)
    if status: q=q.filter_by(status=status)
    return [{"id":r.id,"incident_id":r.incident_id,"incident_code":r.incident.incident_code,
      "resource_id":r.resource_id,"resource":r.resource.name,"category":r.resource.category,
      "quantity":r.quantity,"available":r.resource.available_quantity,"reason":r.reason,"status":r.status}
      for r in q.order_by(models.Recommendation.created_at.desc()).all()]

@app.delete("/api/recommendations/{recommendation_id}")
# Removes a proposal only while it is still pending human review.
def delete_recommendation(recommendation_id:int,db:Session=Depends(get_db)):
    rec=db.get(models.Recommendation,recommendation_id)
    if not rec: raise HTTPException(404,"Recommendation not found")
    if rec.status!="Proposed": raise HTTPException(409,"Only proposed recommendations can be deleted.")
    deleted_values=_record_values(rec,["incident_id","resource_id","quantity","reason","status"])
    db.delete(rec)
    _record_change(db,"delete","recommendation",recommendation_id,"Unspecified operator",deleted_values)
    db.commit()
    return {"deleted":True,"recommendation_id":recommendation_id}

@app.post("/api/recommendations/{recommendation_id}/review")
def review_recommendation(recommendation_id:int,payload:ReviewRecommendation,db:Session=Depends(get_db)):
    """Record a human decision; approval reserves inventory and updates status atomically."""
    rec=db.query(models.Recommendation).filter_by(id=recommendation_id).with_for_update().first()
    if not rec: raise HTTPException(404,"Recommendation not found")
    if rec.status!="Proposed": raise HTTPException(409,"Only proposed recommendations can be reviewed.")
    if not payload.approved:
        before=_record_values(rec,["status","quantity","operator_note"])
        rec.status="Rejected"; rec.operator_note=payload.note; rec.reviewed_at=datetime.now(timezone.utc).replace(tzinfo=None)
        _record_change(db,"reject","recommendation",rec.id,payload.operator_name,
          {"before":before,"after":{"status":rec.status,"quantity":rec.quantity,"operator_note":rec.operator_note}})
        db.commit(); return {"status":"Rejected"}
    qty=payload.quantity or rec.quantity
    if qty<=0: raise HTTPException(422,"Allocation quantity must be positive.")
    resource=db.query(models.Resource).filter_by(id=rec.resource_id).with_for_update().first()
    if not resource or resource.operational_status!="Operational": raise HTTPException(409,"Resource is not operational.")
    if resource.available_quantity<qty: raise HTTPException(409,"Insufficient available inventory.")
    try:
        rec_before=_record_values(rec,["status","quantity","operator_note"])
        resource_before=_record_values(resource,["available_quantity","allocated_quantity"])
        resource.available_quantity-=qty; resource.allocated_quantity+=qty
        rec.quantity=qty; rec.status="Allocated"; rec.operator_note=payload.note; rec.reviewed_at=datetime.now(timezone.utc).replace(tzinfo=None)
        allocation=models.Allocation(recommendation_id=rec.id,incident_id=rec.incident_id,resource_id=resource.id,
          quantity=qty,operator_name=payload.operator_name,allocation_notes=payload.note,status="Active")
        db.add(allocation)
        incident=rec.incident
        old=incident.status; incident.status="Resources Allocated"
        db.add(models.IncidentStatusHistory(incident=incident,from_status=old,to_status=incident.status,
          note="Resource recommendation approved and allocated",operator_name=payload.operator_name))
        db.flush()
        _record_change(db,"approve","recommendation",rec.id,payload.operator_name,
          {"before":rec_before,"after":{"status":rec.status,"quantity":rec.quantity,"operator_note":rec.operator_note}})
        _record_change(db,"create","allocation",allocation.id,payload.operator_name,
          {"incident_id":incident.id,"resource_id":resource.id,"quantity":qty,"status":allocation.status})
        _record_change(db,"update","resource",resource.id,payload.operator_name,
          {"before":resource_before,"after":{"available_quantity":resource.available_quantity,
           "allocated_quantity":resource.allocated_quantity}})
        _record_change(db,"update","incident",incident.id,payload.operator_name,
          {"before":{"status":old},"after":{"status":incident.status}})
        db.commit(); db.refresh(allocation)
        return {"allocation_id":allocation.id,"status":"Allocated","available_quantity":resource.available_quantity}
    except Exception as exc:
        db.rollback(); raise HTTPException(400,f"Allocation transaction rolled back: {exc}")

@app.get("/api/allocations")
# Lists allocations with their incident, resource, operator, and release details.
def list_allocations(db:Session=Depends(get_db)):
    return [{"id":a.id,"incident_id":a.incident_id,"incident_code":a.incident.incident_code,
      "resource_id":a.resource_id,"resource":a.resource.name,"quantity":a.quantity,"status":a.status,
      "operator":a.operator_name,"allocated_at":a.allocated_at.isoformat(),"released_at":a.released_at.isoformat() if a.released_at else None}
      for a in db.query(models.Allocation).order_by(models.Allocation.allocated_at.desc()).all()]

@app.post("/api/allocations/{allocation_id}/release")
# Releases an active allocation and restores its quantity in one transaction.
def release_allocation(allocation_id:int,payload:ReleaseAllocation,db:Session=Depends(get_db)):
    a=db.query(models.Allocation).filter_by(id=allocation_id).with_for_update().first()
    if not a: raise HTTPException(404,"Allocation not found")
    if a.status!="Active": raise HTTPException(409,"Allocation is already released or inactive.")
    r=db.query(models.Resource).filter_by(id=a.resource_id).with_for_update().first()
    if not r: raise HTTPException(409,"Allocated resource record is missing.")
    try:
        allocation_before=_record_values(a,["status","quantity","release_notes"])
        resource_before=_record_values(r,["available_quantity","allocated_quantity"])
        r.available_quantity+=a.quantity; r.allocated_quantity-=a.quantity
        if r.allocated_quantity<0 or r.available_quantity+r.allocated_quantity>r.total_quantity:
            raise ValueError("Inventory integrity check failed.")
        a.status="Released"; a.released_at=datetime.now(timezone.utc).replace(tzinfo=None); a.release_notes=payload.notes
        intervention=models.Intervention(incident_id=a.incident_id,allocation_id=a.id,
          intervention_type="Resource Released",notes=payload.notes or "Resource returned to inventory",
          operator_name=payload.operator_name)
        db.add(intervention)
        db.flush()
        _record_change(db,"release","allocation",a.id,payload.operator_name,
          {"before":allocation_before,"after":{"status":a.status,"quantity":a.quantity,
           "release_notes":a.release_notes}})
        _record_change(db,"update","resource",r.id,payload.operator_name,
          {"before":resource_before,"after":{"available_quantity":r.available_quantity,
           "allocated_quantity":r.allocated_quantity}})
        _record_change(db,"create","intervention",intervention.id,payload.operator_name,
          {"incident_id":a.incident_id,"allocation_id":a.id,
           "intervention_type":intervention.intervention_type,"notes":intervention.notes})
        db.commit()
        return {"status":"Released","available_quantity":r.available_quantity}
    except Exception as exc: db.rollback(); raise HTTPException(400,f"Release transaction rolled back: {exc}")

@app.post("/api/incidents/{incident_id}/interventions",status_code=201)
# Adds an operator-recorded intervention to an existing incident.
def add_intervention(incident_id:int,payload:InterventionCreate,db:Session=Depends(get_db)):
    x=db.get(models.Incident,incident_id)
    if not x: raise HTTPException(404,"Incident not found")
    item=models.Intervention(incident_id=incident_id,**payload.model_dump())
    db.add(item); db.flush()
    _record_change(db,"create","intervention",item.id,payload.operator_name,payload.model_dump())
    db.commit(); db.refresh(item)
    return {"id":item.id,"incident_id":incident_id,"created_at":item.created_at.isoformat()}

@app.put("/api/interventions/{intervention_id}")
# Updates the supplied fields of an existing intervention and records an audit event.
def update_intervention(intervention_id:int,payload:InterventionUpdate,db:Session=Depends(get_db)):
    item=db.get(models.Intervention,intervention_id)
    if not item: raise HTTPException(404,"Intervention not found")
    data=payload.model_dump(exclude_unset=True)
    if not data: raise HTTPException(422,"At least one intervention field is required.")
    before=_record_values(item,data.keys())
    for key,value in data.items():
        setattr(item,key,value)
    _record_change(db,"update","intervention",item.id,payload.operator_name,
      {"before":before,"after":data})
    db.commit(); db.refresh(item)
    return {"id":item.id,"incident_id":item.incident_id,"intervention_type":item.intervention_type,
            "notes":item.notes,"operator_name":item.operator_name,"updated":True}

@app.delete("/api/interventions/{intervention_id}")
# Deletes an intervention record while preserving its prior values in the audit log.
def delete_intervention(intervention_id:int,db:Session=Depends(get_db)):
    item=db.get(models.Intervention,intervention_id)
    if not item: raise HTTPException(404,"Intervention not found")
    deleted_values=_record_values(item,["incident_id","allocation_id","intervention_type","notes","operator_name"])
    db.delete(item)
    _record_change(db,"delete","intervention",intervention_id,item.operator_name,deleted_values)
    db.commit()
    return {"deleted":True,"intervention_id":intervention_id}

@app.post("/api/incidents/{incident_id}/status")
# Validates and records an allowed incident status transition.
def change_status(incident_id:int,payload:StatusChange,db:Session=Depends(get_db)):
    x=db.get(models.Incident,incident_id)
    if not x: raise HTTPException(404,"Incident not found")
    if payload.status not in STATUSES: raise HTTPException(422,"Unknown incident status.")
    if payload.status not in TRANSITIONS.get(x.status,set()):
        raise HTTPException(409,f"Invalid status transition: {x.status} -> {payload.status}")
    old=x.status; x.status=payload.status
    db.add(models.IncidentStatusHistory(incident=x,from_status=old,to_status=x.status,
      note=payload.note,operator_name=payload.operator_name))
    _record_change(db,"update","incident",x.id,payload.operator_name,
      {"before":{"status":old},"after":{"status":x.status,"note":payload.note}})
    db.commit(); return {"incident_id":x.id,"status":x.status}

@app.get("/api/resources")
# Lists DOT resources in category and name order.
def list_resources(db:Session=Depends(get_db)):
    return [{"id":r.id,"resource_code":r.resource_code,"name":r.name,"category":r.category,
      "description":r.description,"total_quantity":r.total_quantity,"available_quantity":r.available_quantity,
      "allocated_quantity":r.allocated_quantity,"location":r.location,"latitude":r.latitude,
      "longitude":r.longitude,"operational_status":r.operational_status}
      for r in db.query(models.Resource).order_by(models.Resource.category,models.Resource.name).all()]

@app.post("/api/resources",status_code=201)
# Creates a resource after checking its available and allocated quantities.
def create_resource(payload:ResourceCreate,db:Session=Depends(get_db)):
    if payload.available_quantity+payload.allocated_quantity>payload.total_quantity:
        raise HTTPException(422,"Available + allocated quantity cannot exceed total quantity.")
    item=models.Resource(**payload.model_dump()); db.add(item)
    try:
        db.flush()
        _record_change(db,"create","resource",item.id,"Unspecified operator",payload.model_dump())
        db.commit(); db.refresh(item); return {"id":item.id,"resource_code":item.resource_code}
    except IntegrityError: db.rollback(); raise HTTPException(409,"Resource code already exists.")

@app.put("/api/resources/{resource_id}")
# Updates resource details while keeping inventory changes within workflow rules.
def update_resource(resource_id:int,payload:ResourceUpdate,db:Session=Depends(get_db)):
    item=db.get(models.Resource,resource_id)
    if not item: raise HTTPException(404,"Resource not found")
    data=payload.model_dump(exclude_unset=True)
    proposed={k:data.get(k,getattr(item,k)) for k in ["total_quantity","available_quantity","allocated_quantity"]}
    if "allocated_quantity" in data and proposed["allocated_quantity"]!=item.allocated_quantity:
        raise HTTPException(409,"Allocated quantity is managed by the allocation/release workflow.")
    if proposed["available_quantity"]+proposed["allocated_quantity"]>proposed["total_quantity"]:
        raise HTTPException(422,"Available + allocated quantity cannot exceed total quantity.")
    before=_record_values(item,data.keys())
    for k,v in data.items(): setattr(item,k,v)
    try:
        _record_change(db,"update","resource",item.id,"Unspecified operator",
          {"before":before,"after":data})
        db.commit(); return {"updated":True,"id":item.id}
    except IntegrityError:
        db.rollback(); raise HTTPException(409,"Resource update conflicts with existing inventory records.")

@app.delete("/api/resources/{resource_id}")
# Prevents deleting inventory that is allocated or referenced by recommendations.
def delete_resource(resource_id:int,db:Session=Depends(get_db)):
    item=db.get(models.Resource,resource_id)
    if not item: raise HTTPException(404,"Resource not found")
    if item.allocated_quantity>0:
        raise HTTPException(409,"Cannot delete a resource with allocation history or active allocations.")
    if db.query(models.Recommendation).filter_by(resource_id=resource_id).count():
        raise HTTPException(409,"Cannot delete a resource referenced by recommendations.")
    deleted_values=_record_values(item,["resource_code","name","category","total_quantity",
      "available_quantity","allocated_quantity","location","operational_status"])
    db.delete(item)
    _record_change(db,"delete","resource",item.id,"Unspecified operator",deleted_values)
    db.commit(); return {"deleted":True}

@app.get("/api/priority-config")
# Returns the active scoring weights and priority thresholds.
def get_priority_config(db:Session=Depends(get_db)):
    return {"weights":_config(db,"weights",DEFAULT_WEIGHTS),"thresholds":_config(db,"thresholds",DEFAULT_THRESHOLDS)}

@app.put("/api/priority-config")
# Validates and saves new scoring weights or thresholds with change history.
def update_priority_config(payload:dict,db:Session=Depends(get_db)):
    weights=payload.get("weights"); thresholds=payload.get("thresholds")
    changed_by=str(payload.get("operator_name") or "Unspecified operator")
    if weights is not None:
        if set(weights)!=set(DEFAULT_WEIGHTS) or any(float(v)<0 for v in weights.values()) or sum(map(float,weights.values()))<=0:
            raise HTTPException(422,"Weights must contain the six configured criteria, be nonnegative, and sum to a positive value.")
        row=db.query(models.PriorityConfig).filter_by(config_key="weights").first()
        old_value=row.config_value
        new_value={k:float(v)/sum(map(float,weights.values())) for k,v in weights.items()}
        row.config_value=new_value
        db.add(models.PriorityConfigHistory(config_key="weights",old_value=old_value,new_value=new_value,changed_by=changed_by))
        _record_change(db,"update","priority_config","weights",changed_by,
          {"before":old_value,"after":new_value})
    if thresholds is not None:
        try: c,h,m=[float(thresholds[k]) for k in ["critical","high","medium"]]
        except Exception: raise HTTPException(422,"Thresholds require critical, high, and medium.")
        if not (0<=m<h<c<=100): raise HTTPException(422,"Require 0 <= medium < high < critical <= 100.")
        row=db.query(models.PriorityConfig).filter_by(config_key="thresholds").first()
        old_value=row.config_value
        new_value={"critical":c,"high":h,"medium":m}
        row.config_value=new_value
        db.add(models.PriorityConfigHistory(config_key="thresholds",old_value=old_value,new_value=new_value,changed_by=changed_by))
        _record_change(db,"update","priority_config","thresholds",changed_by,
          {"before":old_value,"after":new_value})
    db.commit(); return get_priority_config(db)

@app.get("/api/rules")
# Lists the configurable rules that generate resource recommendations.
def list_rules(db:Session=Depends(get_db)):
    return [{"id":r.id,"name":r.name,"condition":r.condition,"resource_category":r.resource_category,
      "quantity":r.quantity,"reason":r.reason,"enabled":r.enabled} for r in db.query(models.RecommendationRule).all()]

@app.put("/api/rules/{rule_id}")
# Updates a recommendation rule and rejects invalid quantities or duplicate names.
def update_rule(rule_id:int,payload:dict,db:Session=Depends(get_db)):
    r=db.get(models.RecommendationRule,rule_id)
    if not r: raise HTTPException(404,"Rule not found")
    before=_record_values(r,["name","condition","resource_category","quantity","reason","enabled"])
    for key in ["name","condition","resource_category","quantity","reason","enabled"]:
        if key in payload: setattr(r,key,payload[key])
    if r.quantity<=0: raise HTTPException(422,"Rule quantity must be positive.")
    try:
        after=_record_values(r,["name","condition","resource_category","quantity","reason","enabled"])
        _record_change(db,"update","recommendation_rule",r.id,"Unspecified operator",
          {"before":before,"after":after})
        db.commit(); return {"updated":True,"id":r.id}
    except IntegrityError:
        db.rollback(); raise HTTPException(409,"Rule name already exists.")

@app.get("/api/analytics")
# Serves the prepared historical analytics report or a clear pending status.
def analytics():
    path=Path("reports/eda/analytics.json")
    if not path.exists(): return {"status":"pending","message":"Run ml/build_analytics.py after placing the CSV."}
    return json.loads(path.read_text())

@app.get("/api/reports/incidents.csv")
# Exports filtered operational incidents as a downloadable CSV file.
def export_incidents(status:str|None=None,priority:str|None=None,severity:int|None=None,
                     date_from:str|None=None,date_to:str|None=None,db:Session=Depends(get_db)):
    rows=_filtered_incident_query(db,status,priority,severity,date_from,date_to).order_by(models.Incident.created_at.desc()).all()
    buf=io.StringIO(); w=csv.writer(buf)
    w.writerow(["incident_code","report_time","status","severity_prediction","cluster_id","priority_score","priority_level","city","state","operator"])
    for x in rows: w.writerow([x.incident_code,x.report_time,x.status,x.predicted_severity,x.cluster_id,x.priority_score,x.priority_level,x.city,x.state,x.operator_name])
    return Response(buf.getvalue(),media_type="text/csv",headers={"Content-Disposition":"attachment; filename=incident_report.csv"})

@app.get("/api/reports/summary.pdf")
# Creates a printable PDF summary from the currently filtered incidents.
def export_summary_pdf(status:str|None=None,priority:str|None=None,severity:int|None=None,
                       date_from:str|None=None,date_to:str|None=None,db:Session=Depends(get_db)):
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
    from reportlab.lib.units import mm
    buf=io.BytesIO(); c=canvas.Canvas(buf,pagesize=A4)
    c.setFont("Helvetica-Bold",15); c.drawString(20*mm,280*mm,"State DOT TMC - Incident Summary")
    c.setFont("Helvetica",9); y=267*mm
    for x in _filtered_incident_query(db,status,priority,severity,date_from,date_to).order_by(models.Incident.created_at.desc()).limit(100):
        line=f"{x.incident_code} | {x.status} | Sev {x.predicted_severity or 'N/A'} | {x.priority_level or 'Unassessed'}"
        c.drawString(15*mm,y,line[:110]); y-=7*mm
        if y<15*mm: c.showPage(); y=280*mm
    c.save(); buf.seek(0)
    return Response(buf.read(),media_type="application/pdf",headers={"Content-Disposition":"attachment; filename=incident_summary.pdf"})


@app.post("/api/predict")
# Predicts reported traffic-impact severity without saving a new incident.
def predict_severity(payload:dict):
    """Return the reported-impact severity prediction without creating an incident record."""
    result=inference.assess(payload)
    if result["severity"] is None: raise HTTPException(503,"Severity model is not available. Train it first.")
    return {"predicted_severity":result["severity"],"class_probabilities":result["probabilities"],
            "warnings":result["warnings"],"interpretation":"Predicted reported traffic-impact severity; not injury/fatality severity."}

@app.post("/api/cluster")
# Assigns a historical cluster when the input is within the model's supported range.
def assign_cluster(payload:dict):
    """Return a supported historical cluster or an explicit out-of-distribution result."""
    result=inference.assess(payload)
    if result["cluster_id"] is None:
        return {"assigned":False,"cluster_id":None,"cluster_profile":None,
                "distance":result["cluster_distance"],"warnings":result["warnings"]}
    return {"assigned":True,"cluster_id":result["cluster_id"],"cluster_profile":result["cluster_profile"],
            "historical_profile_score":result["historical_profile_score"],"distance":result["cluster_distance"]}

@app.post("/api/priority-score")
# Calculates a priority score from supplied components and current saved configuration.
def score_priority(payload:dict,db:Session=Depends(get_db)):
    components=payload.get("components",{})
    result=calculate_priority(components,_config(db,"weights",DEFAULT_WEIGHTS),
                              _config(db,"thresholds",DEFAULT_THRESHOLDS))
    return result

@app.get("/api/maps/historical")
# Returns historical grid hotspots prepared from the model dataset.
def historical_map():
    path=Path("reports/eda/analytics.json")
    if not path.exists(): raise HTTPException(503,"Run ml/build_analytics.py to create historical hotspot data.")
    data=json.loads(path.read_text())
    return {"grid_size_degrees":data.get("grid_size_degrees"),"hotspots":data.get("hotspots",[])}

@app.get("/api/maps/incidents")
# Returns coordinates and status fields for incidents that have map locations.
def incident_map(db:Session=Depends(get_db)):
    rows=db.query(models.Incident).filter(models.Incident.latitude.isnot(None),
      models.Incident.longitude.isnot(None)).all()
    return [{"id":x.id,"incident_code":x.incident_code,"latitude":x.latitude,"longitude":x.longitude,
      "status":x.status,"priority_level":x.priority_level,"predicted_severity":x.predicted_severity}
      for x in rows]

@app.get("/api/maps/resources")
# Returns map-ready details for resources with configured depot coordinates.
def resource_map(db:Session=Depends(get_db)):
    rows=db.query(models.Resource).filter(models.Resource.latitude.isnot(None),
      models.Resource.longitude.isnot(None)).all()
    return [{"id":x.id,"name":x.name,"category":x.category,"latitude":x.latitude,"longitude":x.longitude,
      "available_quantity":x.available_quantity,"allocated_quantity":x.allocated_quantity,
      "operational_status":x.operational_status} for x in rows]

@app.get("/api/interventions")
# Lists intervention records with their related incident codes.
def list_interventions(db:Session=Depends(get_db)):
    return [{"id":x.id,"incident_id":x.incident_id,"incident_code":x.incident.incident_code,
      "allocation_id":x.allocation_id,"type":x.intervention_type,"notes":x.notes,
      "operator":x.operator_name,"created_at":x.created_at.isoformat()}
      for x in db.query(models.Intervention).order_by(models.Intervention.created_at.desc()).all()]

@app.get("/api/status-history")
# Lists the audit trail of incident status transitions.
def list_status_history(db:Session=Depends(get_db)):
    return [{"id":x.id,"incident_id":x.incident_id,"incident_code":x.incident.incident_code,
      "from_status":x.from_status,"to_status":x.to_status,"note":x.note,
      "operator":x.operator_name,"created_at":x.created_at.isoformat()}
      for x in db.query(models.IncidentStatusHistory).order_by(models.IncidentStatusHistory.created_at.desc()).all()]

@app.get("/api/history")
# Returns paginated audit history, optionally limited to one entity type.
def list_change_history(limit:int=200,offset:int=0,entity_type:str|None=None,db:Session=Depends(get_db)):
    q=db.query(models.History)
    if entity_type: q=q.filter_by(entity_type=entity_type)
    rows=q.order_by(models.History.created_at.desc(),models.History.id.desc())\
      .offset(max(offset,0)).limit(min(max(limit,1),1000)).all()
    return [{"id":x.id,"action":x.action,"entity_type":x.entity_type,"entity_id":x.entity_id,
      "actor":x.actor,"details":x.details,"created_at":x.created_at.isoformat() if x.created_at else None}
      for x in rows]


@app.get("/api/model-results")
# Serves saved supervised-model metrics and comparison rows for the model page.
def model_results():
    import pandas as pd
    base=Path("reports/modeling")
    metrics=base/"final_model_metrics.json"; comparison=base/"supervised_model_comparison.csv"
    if not metrics.exists() or not comparison.exists():
        return {"status":"pending","message":"Run ml/train_supervised.py after placing the CSV."}
    return {"status":"available","final":json.loads(metrics.read_text()),
            "comparison":pd.read_csv(comparison).replace({float("nan"):None}).to_dict(orient="records")}

@app.get("/api/clustering-results")
# Serves saved cluster comparison metrics and profile summaries.
def clustering_results():
    path=Path("reports/clustering/clustering_comparison.json")
    model_path=Path("models/clustering/cluster_assignment.joblib")
    if not path.exists(): return {"status":"pending","message":"Run ml/train_clustering.py after placing the CSV."}
    result=json.loads(path.read_text())
    if model_path.exists():
        import joblib
        artifact=joblib.load(model_path)
        result["cluster_profiles"]=artifact.get("cluster_profiles",{})
    return result


@app.post("/api/rules",status_code=201)
# Creates a validated recommendation rule and records the new rule in the audit log.
def create_rule(payload:dict,db:Session=Depends(get_db)):
    required=["name","condition","resource_category","quantity","reason"]
    if any(k not in payload for k in required): raise HTTPException(422,"Rule fields missing.")
    if int(payload["quantity"])<=0: raise HTTPException(422,"Rule quantity must be positive.")
    item=models.RecommendationRule(name=payload["name"],condition=payload["condition"],
      resource_category=payload["resource_category"],quantity=int(payload["quantity"]),
      reason=payload["reason"],enabled=bool(payload.get("enabled",True)))
    db.add(item)
    try:
        db.flush()
        _record_change(db,"create","recommendation_rule",item.id,"Unspecified operator",
          _record_values(item,["name","condition","resource_category","quantity","reason","enabled"]))
        db.commit(); db.refresh(item); return {"id":item.id}
    except IntegrityError: db.rollback(); raise HTTPException(409,"Rule name already exists.")

@app.delete("/api/rules/{rule_id}")
# Deletes a recommendation rule and preserves its fields in the audit log.
def delete_rule(rule_id:int,db:Session=Depends(get_db)):
    item=db.get(models.RecommendationRule,rule_id)
    if not item: raise HTTPException(404,"Rule not found")
    deleted_values=_record_values(item,["name","condition","resource_category","quantity","reason","enabled"])
    db.delete(item)
    _record_change(db,"delete","recommendation_rule",item.id,"Unspecified operator",deleted_values)
    db.commit(); return {"deleted":True}


@app.get("/api/priority-config/history")
# Lists historical changes to priority weights and thresholds.
def priority_config_history(db:Session=Depends(get_db)):
    return [{"id":x.id,"config_key":x.config_key,"old_value":x.old_value,"new_value":x.new_value,
      "changed_by":x.changed_by,"changed_at":x.changed_at.isoformat()}
      for x in db.query(models.PriorityConfigHistory).order_by(models.PriorityConfigHistory.changed_at.desc()).all()]


# Delivers an existing generated report or returns a clear error if it is absent.
def _report_download(relative_path,filename,media_type):
    path=Path(relative_path)
    if not path.exists(): raise HTTPException(404,"Report artefact is not available; run the corresponding ML script.")
    return FileResponse(path,media_type=media_type,filename=filename)

@app.get("/api/reports/dataset-audit.json")
# Downloads the saved audit summary for the source dataset.
def download_dataset_audit():
    return _report_download("reports/eda/dataset_audit.json","dataset_audit.json","application/json")

@app.get("/api/reports/final-model-metrics.json")
# Downloads evaluation metrics for the selected final severity model.
def download_final_model_metrics():
    return _report_download("reports/modeling/final_model_metrics.json","final_model_metrics.json","application/json")

@app.get("/api/reports/model-evaluation.csv")
# Downloads the supervised model comparison table.
def download_model_comparison():
    return _report_download("reports/modeling/supervised_model_comparison.csv","supervised_model_comparison.csv","text/csv")

@app.get("/api/reports/clustering-comparison.csv")
# Downloads metrics used to compare clustering algorithms.
def download_clustering_comparison():
    return _report_download("reports/clustering/clustering_comparison.csv","clustering_comparison.csv","text/csv")

@app.get("/api/reports/cluster-profiles.csv")
# Downloads descriptive profiles for the fitted clusters.
def download_cluster_profiles():
    return _report_download("reports/clustering/kmeans_cluster_profiles.csv","kmeans_cluster_profiles.csv","text/csv")

@app.get("/api/reports/shap-importance.csv")
# Downloads global feature-importance values from the SHAP analysis.
def download_shap_importance():
    return _report_download("reports/modeling/shap_global_importance.csv","shap_global_importance.csv","text/csv")

@app.get("/api/reports/temporal-validation.json")
# Downloads saved temporal validation results for the supervised model.
def download_temporal_validation():
    return _report_download("reports/modeling/temporal_validation.json","temporal_validation.json","application/json")

from pathlib import Path
from fastapi.staticfiles import StaticFiles
app.mount("/app", StaticFiles(directory=Path(__file__).resolve().parent.parent / "frontend", html=True), name="frontend")
