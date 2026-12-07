"""Transparent weighted priority score. Missing components trigger visible re-normalization."""
DEFAULT_WEIGHTS={
 "severity":0.30,"traffic_disruption":0.25,"geographical_context":0.15,
 "historical_profile":0.15,"weather_environment":0.10,"accessibility_constraints":0.05}
DEFAULT_THRESHOLDS={"critical":80.0,"high":60.0,"medium":35.0}

def severity_score(value):
    """Map reported severity classes 1–4 onto a 0–100 priority component."""
    if value is None: return None
    return max(0.0,min(100.0,(float(value)-1.0)/3.0*100.0))

def calculate_priority(components,weights=None,thresholds=None):
    """Combine available criteria and re-normalize weights when inputs are missing."""
    weights=weights or DEFAULT_WEIGHTS
    thresholds=thresholds or DEFAULT_THRESHOLDS
    active={k:float(v) for k,v in components.items() if v is not None and k in weights}
    if not active: return {"score":None,"level":"Unassessed","components":components,"contributions":{},"weights_used":{},"missing_components":[k for k in weights]}
    total=sum(float(weights[k]) for k in active)
    if total<=0: raise ValueError("At least one available criterion must have a positive weight.")
    normalized={k:float(weights[k])/total for k in active}
    contributions={k:active[k]*normalized[k] for k in active}
    score=max(0.0,min(100.0,sum(contributions.values())))
    if score>=float(thresholds["critical"]): level="Critical Priority"
    elif score>=float(thresholds["high"]): level="High Priority"
    elif score>=float(thresholds["medium"]): level="Medium Priority"
    else: level="Low Priority"
    return {"score":round(score,2),"level":level,"components":components,
            "contributions":{k:round(v,2) for k,v in contributions.items()},
            "weights_used":normalized,"missing_components":[k for k in weights if k not in active]}
