# Database Design

Production database: MySQL 8+ with InnoDB. ORM: SQLAlchemy 2.x. Connection string is supplied through `DATABASE_URL`; credentials are not stored in source code.

| Table | Purpose | Main relationships / constraints |
|---|---|---|
| `incidents` | Manually reported TMC incidents, operator observations and latest assessment | Unique incident code; indexed status and coordinates |
| `incident_assessments` | Immutable assessment snapshots | FK to incidents; stores probabilities, cluster and priority components |
| `resources` | DOT-only resource inventory | Unique resource code; nonnegative quantities; available + allocated <= total |
| `recommendations` | Rule-generated proposals for human review | FKs to incident and resource; positive quantity |
| `allocations` | Human-approved stock allocations and release state | Unique recommendation FK; FKs to incident/resource; positive quantity |
| `interventions` | Operator-entered intervention notes | FK to incident; optional allocation FK |
| `incident_status_history` | Validated incident status transitions | FK to incident; operator and timestamp |
| `priority_config` | Configurable weights and priority thresholds | Unique config key; JSON value |\n| `priority_config_history` | Audit history of weight/threshold changes | Old/new JSON values, operator identifier and timestamp |
| `recommendation_rules` | Configurable rule conditions, category, quantity and reason | Unique rule name; positive quantity |

## Important constraints

- Inventory quantity checks are enforced in SQL and application logic.
- A recommendation can be allocated at most once because `allocations.recommendation_id` is unique.
- An allocation can be released only while its status is Active.
- Incident records with allocation history are not deleted; audit history is preserved.
- Resource records referenced by recommendations cannot be deleted.
- Priority weights must be nonnegative with positive total; API normalizes them.
- Priority thresholds must satisfy `0 <= medium < high < critical <= 100`.

## Transactional allocation

1. Lock/read recommendation and resource rows.
2. Verify recommendation status is Proposed.
3. Verify resource is operational and available quantity is sufficient.
4. Decrease available quantity and increase allocated quantity.
5. Mark recommendation Allocated.
6. Insert allocation record.
7. Update incident status and insert status-history record.
8. Commit all changes together; rollback on failure.

## Transactional release

1. Lock/read allocation and resource.
2. Verify allocation status is Active.
3. Restore available quantity and reduce allocated quantity.
4. Verify the inventory invariant.
5. Mark allocation Released and record release details.
6. Insert an intervention/audit event.
7. Commit; rollback on failure.

`database/schema.sql` contains the MySQL DDL. `database/seed.sql` contains optional demonstration inventory, default priority configuration and recommendation rules. The API can also create tables and seed demo records on first startup. Demo inventory values are not verified DOT inventory.
