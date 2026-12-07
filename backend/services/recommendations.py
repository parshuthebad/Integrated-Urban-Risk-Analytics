"""Rule-based recommendation service; proposals never allocate inventory."""
def rule_matches(rule,incident):
    """Check every condition in a rule without allocating its recommended resource."""
    c=rule.condition or {}
    if "min_severity" in c and (incident.predicted_severity is None or incident.predicted_severity<int(c["min_severity"])): return False
    if "min_disruption" in c and (incident.traffic_disruption_score is None or incident.traffic_disruption_score<float(c["min_disruption"])): return False
    if "road_obstruction" in c and bool(incident.road_obstruction)!=bool(c["road_obstruction"]): return False
    if "weather_hazard" in c and bool(incident.weather_hazard)!=bool(c["weather_hazard"]): return False
    if "priority_levels" in c and incident.priority_level not in c["priority_levels"]: return False
    return True
