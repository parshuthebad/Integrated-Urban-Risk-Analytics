"""Regression tests for API validation, CRUD, audit history, and allocation workflows."""
from datetime import datetime
import pytest
from fastapi.testclient import TestClient
from backend.database import Base,engine
import backend.main as appmod

@pytest.fixture()
def client(monkeypatch):
    """Create an isolated API client with inference disabled for workflow tests."""
    Base.metadata.drop_all(bind=engine)
    # Deterministic no-artifact test: verify operational workflow independently of model training.
    monkeypatch.setattr(appmod.inference,"assess",lambda inputs:{
      "severity":None,"probabilities":None,"cluster_id":None,"cluster_distance":None,
      "cluster_profile":None,"historical_profile_score":None,"warnings":["test model unavailable"]})
    with TestClient(appmod.app) as c:
        yield c
    Base.metadata.drop_all(bind=engine)

def incident_payload(**extra):
    """Return a valid synthetic incident request with optional field overrides."""
    data={"report_time":datetime(2026,1,1,12).isoformat(),"operator_name":"Test Operator",
      "description":"Synthetic test incident","latitude":34.0,"longitude":-118.0,
      "state":"CA","city":"Test City","traffic_disruption_score":80,
      "accessibility_constraint_score":40,"road_obstruction":True,"weather_hazard":None,
      "model_inputs":{}}
    data.update(extra); return data

def test_health_and_seeded_inventory(client):
    """Check API health and verify seeded inventory quantity invariants."""
    head = client.head("/")
    assert head.status_code == 200
    assert head.content == b""
    assert client.get("/health").status_code==200
    resources=client.get("/api/resources").json()
    assert len(resources)==7
    assert all(r["available_quantity"]+r["allocated_quantity"]<=r["total_quantity"] for r in resources)

def test_incident_crud_and_status(client):
    """Exercise incident registration, retrieval, update, transition, and deletion."""
    r=client.post("/api/incidents",json=incident_payload())
    assert r.status_code==201,r.text
    item=r.json()["incident"]; iid=item["id"]
    assert item["priority_level"] in ["High Priority","Critical Priority"]
    assert client.get(f"/api/incidents/{iid}").status_code==200
    assert client.put(f"/api/incidents/{iid}",json={"description":"Updated"}).status_code==200
    status=client.post(f"/api/incidents/{iid}/status",json={"status":"Under Assessment","operator_name":"Op"})
    assert status.status_code==200
    assert client.get("/api/status-history").json()
    assert client.delete(f"/api/incidents/{iid}").status_code==200

def test_change_history_tracks_crud_operations(client):
    """Verify audit records capture CRUD operations across core entities."""
    incident_response=client.post("/api/incidents",json=incident_payload())
    assert incident_response.status_code==201,incident_response.text
    incident=incident_response.json()["incident"]
    iid=incident["id"]
    assert client.put(f"/api/incidents/{iid}",json={"description":"Updated audit test incident"}).status_code==200

    resource_response=client.post("/api/resources",json={"resource_code":"HIST-RESOURCE",
      "name":"History test resource","category":"DOT operational vehicles",
      "total_quantity":2,"available_quantity":2,"allocated_quantity":0})
    assert resource_response.status_code==201,resource_response.text
    rid=resource_response.json()["id"]
    assert client.put(f"/api/resources/{rid}",json={"name":"Updated history test resource"}).status_code==200
    assert client.delete(f"/api/resources/{rid}").status_code==200

    rule_response=client.post("/api/rules",json={"name":"History test rule","condition":{},
      "resource_category":"DOT operational vehicles","quantity":1,"reason":"Audit test"})
    assert rule_response.status_code==201,rule_response.text
    rule_id=rule_response.json()["id"]
    assert client.put(f"/api/rules/{rule_id}",json={"reason":"Updated audit test"}).status_code==200
    assert client.delete(f"/api/rules/{rule_id}").status_code==200

    intervention_response=client.post(f"/api/incidents/{iid}/interventions",json={
      "intervention_type":"Inspection","notes":"Initial notes","operator_name":"Audit tester"})
    assert intervention_response.status_code==201,intervention_response.text
    intervention_id=intervention_response.json()["id"]
    assert client.put(f"/api/interventions/{intervention_id}",json={"notes":"Updated notes"}).status_code==200
    assert client.delete(f"/api/interventions/{intervention_id}").status_code==200
    assert client.delete(f"/api/incidents/{iid}").status_code==200

    history_response=client.get("/api/history?limit=500")
    assert history_response.status_code==200,history_response.text
    history=history_response.json()
    assert {("create","incident"),("update","incident"),("delete","incident"),
      ("create","resource"),("update","resource"),("delete","resource"),
      ("create","recommendation_rule"),("update","recommendation_rule"),("delete","recommendation_rule"),
      ("create","intervention"),("update","intervention"),("delete","intervention")} <= {
        (row["action"],row["entity_type"]) for row in history
      }

def test_priority_missing_and_weight_config(client):
    """Check missing score components and reject invalid priority thresholds."""
    r=client.post("/api/priority-score",json={"components":{"severity":None,"traffic_disruption":50}})
    assert r.status_code==200
    assert r.json()["score"]==50
    assert r.json()["missing_components"]
    empty=client.post("/api/priority-score",json={"components":{}})
    assert empty.status_code==200 and len(empty.json()["missing_components"])==6
    bad=client.put("/api/priority-config",json={"thresholds":{"critical":50,"high":60,"medium":20}})
    assert bad.status_code==422

def test_resource_integrity(client):
    """Reject resource quantities that violate total inventory constraints."""
    bad=client.post("/api/resources",json={"resource_code":"BAD","name":"Bad","category":"DOT operational vehicles",
      "total_quantity":3,"available_quantity":3,"allocated_quantity":1})
    assert bad.status_code==422
    good=client.post("/api/resources",json={"resource_code":"R-TEST","name":"Test vehicle","category":"DOT operational vehicles",
      "total_quantity":2,"available_quantity":2,"allocated_quantity":0})
    assert good.status_code==201
    rid=good.json()["id"]
    assert client.put(f"/api/resources/{rid}",json={"available_quantity":5}).status_code==422

def test_human_approval_allocation_and_release(client):
    """Verify approval updates inventory and release restores it exactly once."""
    created=client.post("/api/incidents",json=incident_payload())
    iid=created.json()["incident"]["id"]
    recs=client.post(f"/api/incidents/{iid}/recommendations",json={})
    assert recs.status_code==200 and len(recs.json())>=1
    rec=recs.json()[0]
    approved=client.post(f"/api/recommendations/{rec['id']}/review",json={
      "operator_name":"Supervisor","approved":True,"quantity":1,"note":"Approved for test"})
    assert approved.status_code==200,approved.text
    allocation_id=approved.json()["allocation_id"]
    active=client.get("/api/allocations").json()
    allocation=next(x for x in active if x["id"]==allocation_id)
    assert allocation["status"]=="Active"
    released=client.post(f"/api/allocations/{allocation_id}/release",json={"operator_name":"Supervisor","notes":"Test complete"})
    assert released.status_code==200,released.text
    assert client.post(f"/api/allocations/{allocation_id}/release",json={"operator_name":"Supervisor"}).status_code==409
    audit=client.get("/api/history").json()
    assert any(x["action"]=="approve" and x["entity_type"]=="recommendation" for x in audit)
    assert any(x["action"]=="create" and x["entity_type"]=="allocation" for x in audit)
    assert any(x["action"]=="release" and x["entity_type"]=="allocation" for x in audit)

def test_reject_recommendation_does_not_allocate(client):
    """Ensure rejecting a proposal leaves resource inventory unchanged."""
    iid=client.post("/api/incidents",json=incident_payload()).json()["incident"]["id"]
    rec=client.post(f"/api/incidents/{iid}/recommendations",json={}).json()[0]
    before=client.get("/api/resources").json()
    item=next(x for x in before if x["id"]==rec["resource_id"])
    r=client.post(f"/api/recommendations/{rec['id']}/review",json={"operator_name":"Supervisor","approved":False,"note":"Not required"})
    assert r.status_code==200
    after=client.get("/api/resources").json()
    item2=next(x for x in after if x["id"]==rec["resource_id"])
    assert item["available_quantity"]==item2["available_quantity"]


def test_allocation_over_available_stock_rolls_back(client):
    """Ensure an oversized approval is rejected without partial inventory changes."""
    iid=client.post("/api/incidents",json=incident_payload()).json()["incident"]["id"]
    rec=client.post(f"/api/incidents/{iid}/recommendations",json={}).json()[0]
    before=client.get("/api/resources").json()
    resource=next(x for x in before if x["id"]==rec["resource_id"])
    response=client.post(f"/api/recommendations/{rec['id']}/review",json={
      "operator_name":"Supervisor","approved":True,"quantity":resource["available_quantity"]+1})
    assert response.status_code==409
    after=client.get("/api/resources").json()
    resource_after=next(x for x in after if x["id"]==rec["resource_id"])
    assert resource_after["available_quantity"]==resource["available_quantity"]
    assert resource_after["allocated_quantity"]==resource["allocated_quantity"]

def test_invalid_status_transition_is_rejected(client):
    """Reject a workflow transition that is not allowed from the current status."""
    iid=client.post("/api/incidents",json=incident_payload()).json()["incident"]["id"]
    response=client.post(f"/api/incidents/{iid}/status",json={
      "status":"Closed","operator_name":"Operator"})
    assert response.status_code==409


def test_allocated_quantity_is_only_changed_by_allocation_workflow(client):
    """Prevent direct edits to quantities managed by allocation transactions."""
    resource=client.get("/api/resources").json()[0]
    response=client.put(f"/api/resources/{resource['id']}",json={
      "allocated_quantity":resource["allocated_quantity"]+1})
    assert response.status_code==409


def test_invalid_model_input_ranges_are_rejected(client):
    """Reject out-of-range model features at the API request boundary."""
    bad=client.post("/api/incidents",json=incident_payload(model_inputs={"Start_Lat":120}))
    assert bad.status_code==422


def test_priority_config_changes_are_audited(client):
    """Confirm scoring configuration changes record old and new values and actor."""
    current=client.get("/api/priority-config").json()
    response=client.put("/api/priority-config",json={
      "operator_name":"Config Test Operator","weights":current["weights"],
      "thresholds":current["thresholds"]})
    assert response.status_code==200
    history=client.get("/api/priority-config/history").json()
    assert len(history)==2
    assert {x["config_key"] for x in history}=={"weights","thresholds"}
    assert all(x["changed_by"]=="Config Test Operator" for x in history)


def test_incident_date_status_priority_filters_and_exports(client):
    """Check incident filters and the CSV and PDF export endpoints."""
    created=client.post("/api/incidents",json=incident_payload()).json()["incident"]
    params={"status":"Reported","date_from":"2026-01-01","date_to":"2026-12-31"}
    rows=client.get("/api/incidents",params=params).json()
    assert any(x["id"]==created["id"] for x in rows)
    csv_response=client.get("/api/reports/incidents.csv",params=params)
    assert csv_response.status_code==200 and "incident_code" in csv_response.text
    pdf_response=client.get("/api/reports/summary.pdf",params=params)
    assert pdf_response.status_code==200 and pdf_response.content.startswith(b"%PDF")
    model_export=client.get("/api/reports/model-evaluation.csv")
    assert model_export.status_code==200 and "macro_f1" in model_export.text
    invalid=client.get("/api/incidents",params={"date_from":"2027-12-31","date_to":"2026-01-01"})
    assert invalid.status_code==422
