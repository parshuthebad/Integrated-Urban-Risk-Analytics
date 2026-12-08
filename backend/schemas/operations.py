"""Request schemas and boundary validation for incident and resource operations."""
from datetime import datetime
from typing import Optional, Any
from pydantic import BaseModel, Field, ConfigDict, model_validator

def _validate_model_inputs(values):
    """Reject malformed timestamps and out-of-range model features at the API boundary."""
    start=values.get("Start_Time")
    if start is not None:
        try: datetime.fromisoformat(str(start).replace("Z","+00:00"))
        except ValueError: raise ValueError("Start_Time must be a valid ISO-style timestamp.")
    limits={"Start_Lat":(-90,90),"Start_Lng":(-180,180),"Humidity(%)":(0,100),
            "Visibility(mi)":(0,None),"Wind_Speed(mph)":(0,None),"Precipitation(in)":(0,None)}
    for key,(low,high) in limits.items():
        value=values.get(key)
        if value is None: continue
        if (low is not None and float(value)<low) or (high is not None and float(value)>high):
            raise ValueError(f"{key} is outside its valid range.")

class IncidentCreate(BaseModel):
    """Validates operator input for registering a new incident."""
    model_config=ConfigDict(extra="forbid")
    incident_code: Optional[str]=None
    report_time: datetime
    operator_name: str=Field(min_length=1,max_length=120)
    description: str=""
    latitude: Optional[float]=Field(default=None,ge=-90,le=90)
    longitude: Optional[float]=Field(default=None,ge=-180,le=180)
    state: Optional[str]=None
    city: Optional[str]=None
    county: Optional[str]=None
    traffic_disruption_score: Optional[float]=Field(default=None,ge=0,le=100)
    accessibility_constraint_score: Optional[float]=Field(default=None,ge=0,le=100)
    road_obstruction: Optional[bool]=None
    weather_hazard: Optional[bool]=None
    model_inputs: dict[str,Any]=Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_model_input_ranges(self):
        """Validate optional model features after the request fields are parsed."""
        _validate_model_inputs(self.model_inputs)
        return self

class IncidentUpdate(BaseModel):
    """Validates partial updates to an incident record."""
    operator_name: Optional[str]=None
    description: Optional[str]=None
    latitude: Optional[float]=Field(default=None,ge=-90,le=90)
    longitude: Optional[float]=Field(default=None,ge=-180,le=180)
    state: Optional[str]=None
    city: Optional[str]=None
    county: Optional[str]=None
    traffic_disruption_score: Optional[float]=Field(default=None,ge=0,le=100)
    accessibility_constraint_score: Optional[float]=Field(default=None,ge=0,le=100)
    road_obstruction: Optional[bool]=None
    weather_hazard: Optional[bool]=None
    model_inputs: Optional[dict[str,Any]]=None

    @model_validator(mode="after")
    def validate_model_input_ranges(self):
        """Recheck supplied model features while allowing partial incident updates."""
        if self.model_inputs is not None: _validate_model_inputs(self.model_inputs)
        return self

class ResourceCreate(BaseModel):
    """Validates a new resource and its inventory quantities."""
    resource_code: str
    name: str
    category: str
    description: str=""
    total_quantity: int=Field(ge=0)
    available_quantity: int=Field(ge=0)
    allocated_quantity: int=Field(ge=0)
    location: Optional[str]=None
    latitude: Optional[float]=Field(default=None,ge=-90,le=90)
    longitude: Optional[float]=Field(default=None,ge=-180,le=180)
    operational_status: str="Operational"

class ResourceUpdate(BaseModel):
    """Validates editable resource fields while enforcing quantity bounds."""
    name: Optional[str]=None
    category: Optional[str]=None
    description: Optional[str]=None
    total_quantity: Optional[int]=Field(default=None,ge=0)
    available_quantity: Optional[int]=Field(default=None,ge=0)
    allocated_quantity: Optional[int]=Field(default=None,ge=0)
    location: Optional[str]=None
    latitude: Optional[float]=Field(default=None,ge=-90,le=90)
    longitude: Optional[float]=Field(default=None,ge=-180,le=180)
    operational_status: Optional[str]=None

class ReviewRecommendation(BaseModel):
    """Captures a human approval or rejection decision for a proposal."""
    operator_name: str
    approved: bool
    quantity: Optional[int]=Field(default=None,gt=0)
    note: str=""

class ReleaseAllocation(BaseModel):
    """Captures operator and notes when an allocation is returned to inventory."""
    operator_name: str
    notes: str=""

class InterventionCreate(BaseModel):
    """Validates a new operator-recorded intervention."""
    intervention_type: str
    notes: str=Field(min_length=1)
    operator_name: str
    allocation_id: Optional[int]=None

class InterventionUpdate(BaseModel):
    """Validates the fields that may be changed on an intervention."""
    intervention_type: Optional[str]=None
    notes: Optional[str]=Field(default=None,min_length=1)
    operator_name: Optional[str]=None

class StatusChange(BaseModel):
    """Captures the requested workflow status and operator-provided note."""
    status: str
    operator_name: str
    note: str=""
