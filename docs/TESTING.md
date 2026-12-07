# Testing and Verification Report

## Automated test execution

Command:

```bash
pytest -q
```

Result: **15 passed** in the build workspace.

The automated suite uses a temporary SQLite database for isolated API tests. It covers:

| Area | Test |
|---|---|
| API health | `/health` responds successfully |
| Input validation | Invalid coordinates and model-input ranges rejected |
| Inventory seed | Seven demonstration resource categories are available |
| Incident CRUD | Create, retrieve, update and delete |
| Filtering / exports | Date, severity, priority and status filters; incident CSV/PDF and model-comparison CSV download |
| Status workflow | Valid transition accepted; invalid transition rejected |
| Priority | Missing criteria are omitted and remaining weights are re-normalized |
| Priority configuration | Invalid threshold ordering rejected; changes record old/new values and operator |
| Resource integrity | Available + allocated cannot exceed total; allocated quantity is changed only by allocation/release workflow |
| Recommendation | Rules generate proposals, not allocations |
| Human review | Rejection does not change inventory |
| Allocation | Approval creates allocation and reduces available stock |
| Release | Release restores available stock and cannot be repeated |
| Rollback | Insufficient inventory returns conflict and stock remains unchanged |
| ML inference | Saved model returns classes 1–4 and probability sum approximately 1 |
| Clustering | Saved cluster assignment and profile are returned |
| Missing input | Missing model fields produce warnings |

## Live API integration smoke test

The FastAPI service was started with a temporary SQLite database and the actual persisted model artefacts. A synthetic operational incident was submitted through HTTP. This record was created solely to test the workflow; it is not a historical dataset record or a real DOT incident.

Observed workflow:
1. Incident registration returned HTTP 201.
2. Severity prediction returned class 2 and class probabilities.
3. K-Means assigned cluster 0 with the stored profile name.
4. Priority score was 54.76 (Medium Priority) using the test operator inputs.
5. Two resource recommendations were generated.
6. A supervisor-approved allocation reduced the traffic-management personnel inventory by one.
7. An intervention record was created.
8. Resource release restored inventory.
9. Status transitions to In Progress, Resolved and Closed succeeded.
10. Final inventory showed the released unit restored and allocated quantity zero.
11. A priority-configuration update created two audit records with old/new values, operator identifier and timestamp.

No real resource was deployed; all operational records in this smoke test were synthetic.

## Frontend checks

- Static frontend server returned HTTP 200.
- Dashboard HTML was served successfully.
- JavaScript syntax validation (`node --check frontend/js/dashboard.js`) passed.
- A browser screenshot could not be captured because the sandbox Chromium policy blocked navigation to local and file URLs. Therefore visual browser rendering and interactive browser acceptance testing remain pending on the user's Mac.

## MySQL limitation

No live MySQL server was available in the build environment. SQLAlchemy/SQLite tests validate business rules and API behaviour, but MySQL-specific connectivity, InnoDB row locks, concurrent allocation behaviour, schema execution and seed execution must be verified locally using MySQL 8+.

## Not executed

- Live MySQL integration and concurrent transaction tests.
- Cloud deployment test.
- External OSM tile loading from the target user's browser.
- Real State DOT inventory validation.
- Real operator acceptance test.
- Production security review.
