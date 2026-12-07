# API Reference

FastAPI Swagger UI: `http://127.0.0.1:8000/docs`

All JSON endpoints are served by the FastAPI application. The frontend uses the same API. Error responses use HTTP status codes and a `detail` message.

## Health and dashboard

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Application information |
| GET | `/health` | Database connection and model-artifact status |
| GET | `/api/meta` | Incident statuses, resource categories and model features |
| GET | `/api/dashboard` | Historical and current operational KPIs |
| GET | `/api/analytics` | Historical analytics aggregates |
| GET | `/api/model-results` | Supervised comparison and final evaluation |
| GET | `/api/clustering-results` | Clustering comparison and cluster profiles |

## Incidents

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/incidents` | Search/filter/list incidents |
| POST | `/api/incidents` | Register and assess an incident |
| GET | `/api/incidents/{id}` | Incident, assessments, recommendations, allocations and history |
| PUT | `/api/incidents/{id}` | Update operational/model inputs and reassess |
| DELETE | `/api/incidents/{id}` | Delete only when allocation history does not exist |
| POST | `/api/incidents/{id}/status` | Apply a valid status transition |
| POST | `/api/incidents/{id}/interventions` | Record an intervention |
| POST | `/api/incidents/{id}/recommendations` | Generate rule-based recommendations |

Incident list query parameters: `search`, `status`, `priority`, `severity`, `date_from`, `date_to`, `limit`, `offset`. CSV and PDF exports accept `status`, `priority`, `severity`, `date_from`, and `date_to` filters.

### Incident registration example

```json
{
  "report_time": "2026-12-07T09:00:00",
  "operator_name": "TMC Operator",
  "description": "Reported obstruction near junction",
  "latitude": 34.05,
  "longitude": -118.24,
  "state": "CA",
  "city": "Los Angeles",
  "traffic_disruption_score": 75,
  "accessibility_constraint_score": 40,
  "road_obstruction": true,
  "weather_hazard": null,
  "model_inputs": {
    "Start_Time": "2026-12-07 09:00:00",
    "Start_Lat": 34.05,
    "Start_Lng": -118.24,
    "State": "CA",
    "Temperature(F)": 65,
    "Humidity(%)": 60,
    "Visibility(mi)": 10,
    "Wind_Speed(mph)": 5,
    "Precipitation(in)": 0,
    "Weather_Condition": "Clear",
    "Wind_Direction": "W",
    "Sunrise_Sunset": "Day",
    "Traffic_Signal": true,
    "Crossing": false
  }
}
```

All model fields are optional except the application report timestamp and operator name. Missing model features are handled by the fitted training pipeline and reported as warnings. The example is illustrative, not a historical observation. `road_obstruction` and `weather_hazard` accept `true`, `false` or `null` (unknown).

## Prediction, clustering and priority

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/predict` | Return predicted reported traffic-impact severity and class probabilities |
| POST | `/api/cluster` | Assign a supported historical cluster or return unassigned/OOD |
| POST | `/api/priority-score` | Calculate a priority score from supplied components |
| GET | `/api/priority-config` | Read configured weights and thresholds |
| PUT | `/api/priority-config` | Update weights and priority thresholds; records operator and old/new values |\n| GET | `/api/priority-config/history` | Read priority configuration change history |

`/api/predict` and `/api/cluster` accept the dataset feature names used by the saved pipeline. Prediction output is not a casualty probability.

## DOT inventory

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/resources` | List DOT resource inventory |
| POST | `/api/resources` | Create a resource |
| PUT | `/api/resources/{id}` | Update resource metadata and permitted quantities |
| DELETE | `/api/resources/{id}` | Delete only when no recommendation/allocation history prevents it |
| GET | `/api/maps/resources` | Return resource locations where coordinates exist |

Allocated quantity is changed only by the allocation/release workflow. The API prevents manual edits that would desynchronize allocation history.

## Recommendations and allocation

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/recommendations` | List proposals |
| POST | `/api/recommendations/{id}/review` | Approve/modify or reject a proposal |
| GET | `/api/allocations` | List allocation history |
| POST | `/api/allocations/{id}/release` | Release an active allocation and restore stock |

Approval example:

```json
{
  "operator_name": "DOT Supervisor",
  "approved": true,
  "quantity": 1,
  "note": "Approved after TMC review"
}
```

Rejection example:

```json
{
  "operator_name": "DOT Supervisor",
  "approved": false,
  "note": "Not required at this time"
}
```

## Rules, interventions and status history

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/rules` | List configurable recommendation rules |
| POST | `/api/rules` | Create a recommendation rule |
| PUT | `/api/rules/{id}` | Update rule |
| DELETE | `/api/rules/{id}` | Delete rule |
| GET | `/api/interventions` | List interventions |
| GET | `/api/status-history` | List status transitions |

## Maps and exports

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/maps/historical` | Aggregated historical hotspot cells |
| GET | `/api/maps/incidents` | Registered incident coordinates |
| GET | `/api/maps/resources` | Resource coordinates and availability |
| GET | `/api/reports/incidents.csv` | Incident CSV export |
| GET | `/api/reports/summary.pdf` | Filterable incident PDF summary |
| GET | `/api/reports/dataset-audit.json` | Download dataset audit |
| GET | `/api/reports/final-model-metrics.json` | Download final test metrics |
| GET | `/api/reports/model-evaluation.csv` | Download classifier comparison |
| GET | `/api/reports/clustering-comparison.csv` | Download clustering comparison |
| GET | `/api/reports/cluster-profiles.csv` | Download selected cluster profiles |
| GET | `/api/reports/shap-importance.csv` | Download SHAP global importance |
| GET | `/api/reports/temporal-validation.json` | Download chronological holdout result |

## Incident statuses

Valid statuses:
1. Reported
2. Under Assessment
3. Awaiting Approval
4. Resources Allocated
5. In Progress
6. Resolved
7. Closed

Only configured transitions are accepted. Invalid transitions return HTTP 409.
