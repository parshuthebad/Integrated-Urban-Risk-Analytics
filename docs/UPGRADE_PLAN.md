# Upgrade Plan

## Phase 0: Repository audit

This plan is based on the current repository inventory. No application code,
database schema, or model artifact is changed in Phase 0.

### Existing stack and entry points

- Backend: FastAPI in `backend/main.py`; SQLAlchemy models in
  `backend/models.py`; MySQL configuration in `backend/database.py`.
- Frontend: plain HTML in `frontend/index.html`, CSS in
  `frontend/css/style.css`, and browser code in `frontend/js/config.js` and
  `frontend/js/dashboard.js`. Plotly and Leaflet are loaded by the browser.
- ML: XGBoost severity pipeline, K-Means assignment pipeline, feature/data
  helpers, training, validation, and explanation scripts under `ml/`.
- Tests: pytest API, model, and traffic-feed tests under `tests/`. The current
  suite contains 17 test functions; the supplied upgrade request refers to
  15 historical tests, so the existing suite must be preserved as it stands.
- Run scripts: `run_project.sh` and `run_ml_pipeline.sh`.
- No frontend package manifest or existing Playwright test suite is present in
  the audited project file list.

### Existing frontend sections

All sections are in `frontend/index.html`; sidebar navigation targets the
matching section IDs:

1. `overview` — operational KPIs, historical/current charts, recent incidents.
2. `incidents` — incident registration, filters, and CRUD register.
3. `assessment` — combined incident assessment table.
4. `priority` — editable scoring weights, thresholds, and configuration history.
5. `historical` — historical time, geography, weather, and severity analysis.
6. `prediction` — standalone severity prediction form.
7. `clustering` — historical cluster summaries and profile assignment.
8. `cluster-compare` — clustering algorithm comparison.
9. `geography` — separate Austin public feed, historical risk map, incidents,
   and resource maps.
10. `inventory` — resource creation and inventory table.
11. `recommendations` — recommendations, configurable rules, and allocations.
12. `interventions` — intervention entry and incident/status history.
13. `models` — saved supervised comparison, final model, and confusion matrix.
14. `reports` — filtered exports and research artefact links.
15. `history` — paginated general change history.

Shared elements include the responsive sidebar, topbar/breadcrumb, toast,
project/team/responsible-use footer, and CRUD dialog. There is currently no
separate landing page, About/Methodology section, 404 view, notification
center, profile control, or global search.

### Existing API routes

Every application route is currently declared in `backend/main.py`:

| Area | Routes |
| --- | --- |
| Service | `GET /`, `HEAD /`, `GET /health`, `GET /api/meta`, `GET /api/dashboard` |
| Incidents | `GET /api/incidents`, `POST /api/incidents`, `GET /api/incidents/{incident_id}`, `PUT /api/incidents/{incident_id}`, `DELETE /api/incidents/{incident_id}`, `POST /api/incidents/{incident_id}/recommendations`, `POST /api/incidents/{incident_id}/interventions`, `POST /api/incidents/{incident_id}/status` |
| Recommendations and allocation | `GET /api/recommendations`, `DELETE /api/recommendations/{recommendation_id}`, `POST /api/recommendations/{recommendation_id}/review`, `GET /api/allocations`, `POST /api/allocations/{allocation_id}/release` |
| Interventions and history | `PUT /api/interventions/{intervention_id}`, `DELETE /api/interventions/{intervention_id}`, `GET /api/interventions`, `GET /api/status-history`, `GET /api/history` |
| Resources and rules | `GET /api/resources`, `POST /api/resources`, `PUT /api/resources/{resource_id}`, `DELETE /api/resources/{resource_id}`, `GET /api/rules`, `POST /api/rules`, `PUT /api/rules/{rule_id}`, `DELETE /api/rules/{rule_id}` |
| Priority | `GET /api/priority-config`, `PUT /api/priority-config`, `GET /api/priority-config/history`, `POST /api/priority-score` |
| Analytics and inference | `GET /api/analytics`, `POST /api/predict`, `POST /api/cluster`, `GET /api/model-results`, `GET /api/clustering-results` |
| Maps | `GET /api/maps/historical`, `GET /api/maps/incidents`, `GET /api/maps/resources` |
| Operational exports | `GET /api/reports/incidents.csv`, `GET /api/reports/summary.pdf` |
| Model/data artefact downloads | `GET /api/reports/dataset-audit.json`, `GET /api/reports/final-model-metrics.json`, `GET /api/reports/model-evaluation.csv`, `GET /api/reports/clustering-comparison.csv`, `GET /api/reports/cluster-profiles.csv`, `GET /api/reports/shap-importance.csv`, `GET /api/reports/temporal-validation.json` |

There are 52 routes in total. The Austin live-traffic feed is fetched separately
by the frontend and is not part of the TMC incident or model workflow.

### Existing database tables

The SQLAlchemy models and `database/schema.sql` define these 11 tables:

1. `incidents`
2. `incident_assessments`
3. `resources`
4. `recommendations`
5. `allocations`
6. `interventions`
7. `incident_status_history`
8. `priority_config`
9. `priority_config_history`
10. `history`
11. `recommendation_rules`

The resource inventory constraint enforces
`available_quantity + allocated_quantity <= total_quantity`; application
workflows also control transactional approval and release. No schema change
is planned without explicit approval.

### Existing model and generated artefacts

Persisted inference artifacts under `models/`:

- `models/supervised/severity_pipeline.joblib` — fitted severity pipeline.
- `models/clustering/cluster_assignment.joblib` — fitted clustering pipeline
  and cluster profile metadata.

Current generated results include:

- `reports/eda/`: analytics, dataset audit/runtime audit, geographic risk grid,
  dataset inspection notes, and year/severity plots.
- `reports/modeling/`: final metrics, model comparisons, temporal validation,
  feature importance, SHAP importance/explanation status, and plots.
- `reports/clustering/`: algorithm comparisons, cluster profiles/sizes, and
  comparison plots.
- `reports/testing/TEST_RESULTS.md`.
- The source CSV is not present in the audited `data/raw/` directory; only its
  placeholder file is present. Retraining therefore requires the user-provided
  dataset.

The audit did not open or copy local environment-variable values or credentials.

## Proposed implementation phases

Each phase is a separate change set and commit. Run the existing pytest suite
after each phase, add narrowly scoped tests for new behavior, and run browser
smoke checks for frontend phases. Stop and report results after each phase.

### Phase 1 — Dark neumorphic design system

- Replace the existing light CSS theme with documented design tokens and
  reusable dark raised/inset surfaces, controls, tables, dialogs, badges,
  loading/empty states, and focus states.
- Keep the plain HTML/CSS/JS stack; preserve the present DOM hooks and responsive
  behavior.
- Validate keyboard focus, reduced-motion behavior, narrow viewport layout, and
  WCAG AA text contrast; use borders and explicit state indicators in addition
  to shadows.

**Primary risk:** broad CSS changes can hide controls or reduce contrast.
Preserve working behavior and inspect at 360, 768, 1280, and 1920 CSS pixels.

### Phase 2 — Header, landing, navigation, and footer

- Build the requested sticky navigation, mobile drawer, active state,
  breadcrumb, search/notification/profile affordances, landing content, and
  four-column footer while retaining the existing operational pages.
- Add keyboard and responsive behavior; connect only controls backed by
  existing data/actions and do not imply that demo data is live.
- Before implementing the reference-matched header, obtain the user's chosen
  template screenshot or Figma link. No reference screenshot/link accompanied
  the pasted specification, which explicitly requires asking before this phase.

**Primary risk:** replacing the current dashboard navigation can strand one of
the 15 existing sections or break its JavaScript selectors.

### Phase 3 — Surface project outputs in the website

- Organize existing dashboard and report data into clear Overview, Incidents,
  Risk & Maps, Resources, ML Insights, Reports, and About/Methodology views.
- Add new charts only when backed by API-served report/data files; preserve
  the Austin-only live-feed boundary and current human-approval wording.
- Add a what-if view only after confirming its inputs can be supported by the
  current inference and scoring API without writing incident records.
- Prefer incremental organization of current browser code over a risky
  wholesale JavaScript/module rewrite; introduce URL routing only with
  navigation/back-button tests.

**Primary risk:** missing reports or raw data can make new views appear empty;
show explicit unavailable states rather than fabricated values.

### Phase 4 — Measured ML and backend improvements

- Establish a reproducible baseline and keep the held-out test data untouched.
- Run candidate feature/imbalance/model/calibration/clustering experiments
  without overwriting the two current model artifacts. Compare measured
  metrics, including per-class performance and temporal behavior, before
  proposing a model replacement.
- Add model card and before/after results with known limitations, including
  weak minority-class precision and the limited temporal holdout.
- Assess API pagination, caching, logging, errors, authentication/roles,
  rate limits, CORS, and event updates as separately testable additions.
- Do not add DB schema/migrations or enforce auth until compatibility and
  access-role behavior are specified and tested. Keep allocation approval
  human-authorized and atomic.

**Primary risks:** class/temporal leakage, model regression, data migration,
incompatible API clients, and accidental authorization gaps. No training
artifact is replaced without explicit user approval and backup.

### Phase 5 — Quality, deployment, and documentation

- Add only supported, reproducible smoke/CI checks; keep current pytest tests.
- Add container/deployment files only after verifying the local configuration
  and required services, and keep secrets outside source control.
- Update run instructions, system architecture, model card/metrics, limitations,
  and screenshots only from verified outputs.

**Primary risks:** MySQL-vs-SQLite behavioral differences, deployment secrets,
and deployment configuration drift. Validate both test DB behavior and the
chosen hosting configuration before declaring readiness.

## Baseline and safeguards

- Baseline validation is currently blocked: `pytest -q` produced no test result
  after 180 seconds; a verbose rerun remained on
  `tests/test_api.py::test_health_and_seeded_inventory` for more than 120
  seconds. An isolated `TestClient` request to `/health` also did not return
  within 90 seconds. These commands were stopped; the cause is undiagnosed.
  Resolve the test/API startup hang and establish a passing baseline before
  beginning Phase 1.
- Preserve current working tree changes: this audit and plan do not modify
  existing application files or stage unrelated changes.
- Keep advisory-only language, human approval, inventory constraints and
  transactional allocate/release behavior as acceptance criteria in every
  affected phase.
- No framework replacement, schema migration, destructive action, or
  production model overwrite is authorized by this plan.
