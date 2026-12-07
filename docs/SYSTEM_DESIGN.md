# System Design

## Operational boundary
The application is a decision-support tool for a State Department of Transportation (DOT) Transportation Management Center (TMC). Operators manually enter reports received through existing channels. The frontend separately reads the City of Austin's public, keyless active-incident feed for Austin-only situational context; that feed is not ingested into the API/database, model, priority score, or dispatch workflow. The application does not control police, fire, EMS, towing, or other external agencies.

## End-to-end workflow
1. Operator registers a reported road incident.
2. API validates fields and records the incident.
3. ML service predicts the dataset's reported traffic-impact Severity (classes 1–4) and class probabilities.
4. Clustering service assigns a historical profile only when the incident is within the fitted feature-space support; otherwise it returns an explicit out-of-distribution result.
5. Priority service calculates a transparent weighted score from six separately visible criteria.
6. Rule engine recommends suitable DOT resources based on incident context and current inventory.
7. An authorized human operator reviews, edits, approves, or rejects each recommendation.
8. Allocation service uses a database transaction and row-level inventory checks.
9. Intervention and status-history records capture operational progress and resource release.
10. Incident is resolved and closed by an operator.

## Architecture
```mermaid
flowchart TB
  UI[Vanilla HTML CSS JavaScript Dashboard] --> API[FastAPI REST API]
  API --> DB[(MySQL relational database)]
  API --> ML[Inference services]
  ML --> PRE[Persisted preprocessing]
  PRE --> SUP[Severity classifier]
  PRE --> CL[Historical cluster assignment]
  API --> PRI[Transparent priority scoring]
  API --> RULES[Configurable DOT resource rules]
  RULES --> INV[DOT inventory]
  API --> AUDIT[Allocation intervention and status history]
  DATA[Uploaded CSV] --> ETL[Chunked data preparation]
  ETL --> TRAIN[Model comparison and training]
  TRAIN --> ML
```

## Data roles
- Historical data: model training, retrospective analytics, cluster profiling and hotspot aggregation.
- Operator-entered incident: current assessment and workflow record.
- ML result: decision-support prediction, not a verified fact.
- Operator-reported disruption/accessibility: operational observations, not ML outputs.
- Resource recommendation: advisory proposal only.
- Resource allocation: separate human-approved transactional action.

## Leakage policy
Exclude ID, Severity from clustering, End_Time, End_Lat, End_Lng, Distance(mi), and free-text Description from initial online inference. Derive time features only from Start_Time. `Weather_Timestamp` is excluded from the current online feature set. Any future use must verify that the observation timestamp is not later than `Start_Time`. Never use post-incident information in a model advertised for initial incident assessment.

## Priority score
Each criterion is normalized to 0–100. With configured weights summing to 1:
`Priority = Σ(normalized_component_i × weight_i)`.
Default weights: severity 0.30, operator-reported disruption 0.25, geographical context 0.15, historical profile 0.15, weather/environment 0.10, accessibility/constraints 0.05. Missing components are excluded and the remaining weights are re-normalized; the UI must show which components were unavailable. This is a transparent decision-support score, not a probability of harm. Predicted severity and operator-reported disruption may overlap and are not assumed to be statistically independent. The UI displays missing criteria and component contributions.

Initial default bands: Critical 80–100, High 60–79.99, Medium 35–59.99, Low 0–34.99. Thresholds are configurable and validated as non-overlapping.

## Important interpretation
The US Accidents `Severity` field describes reported impact on traffic, from lower to higher impact. It is not a verified injury/fatality field. The operational disruption criterion is entered independently by the TMC operator; the UI must warn that these dimensions can overlap and must not imply statistical independence.

## Database transaction rules
Allocation approval and release must run in transactions. Check available quantity under a row lock where supported, reject quantities <= 0, prevent over-allocation, create immutable allocation history, and restore inventory only on a valid release transition. SQLite tests verify business rules; production instructions target MySQL/InnoDB. Priority-weight and threshold changes are stored in `priority_config_history` with previous/new JSON values, operator identifier and timestamp.

## Limitations
The historical CSV ends in March 2023 and has no injury/fatality ground truth. The Austin feed is geographically limited and depends on publisher freshness; there is no nationwide feed. The app's inventory and incident workflow are operational records entered by users, and there are no actual deployment/intervention outcomes.
