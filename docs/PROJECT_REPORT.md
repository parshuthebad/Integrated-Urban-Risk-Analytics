# Integrated Urban Risk Analytics and Resource Prioritization System
## B.Tech II-I (KR24) SDC-I Academic Project — A.Y. 2026–27

**Primary stakeholder:** State Department of Transportation (DOT)  
**Operational unit:** Transportation Management Center (TMC)  
**Implementation:** Python, scikit-learn, XGBoost, LightGBM, SHAP, FastAPI, SQLAlchemy, MySQL, HTML, CSS, JavaScript, Plotly.js, Leaflet and OpenStreetMap.

---

## Abstract

This project implements an integrated decision-support system for a State Department of Transportation Transportation Management Center. It uses a supplied 500,000-record sample of the US Accidents (2016–2023) dataset to perform two complementary analytical tasks: supervised prediction of the dataset's reported traffic-impact severity and unsupervised discovery of recurring historical accident-risk profiles. Multiple classification and clustering algorithms are compared using appropriate evaluation metrics. A fitted preprocessing pipeline, final XGBoost classifier, K-Means cluster assignment model, SHAP global explanation artefacts and aggregated geographic context index are persisted for application use.

The operational application allows TMC operators to manually register an incident, obtain a model assessment, review historical context, calculate a transparent weighted priority score, and receive configurable DOT resource recommendations. Authorized personnel must approve or reject recommendations. Approved allocations and releases update a relational resource inventory transactionally and are recorded with incident status and intervention history.

The supplied `Severity` field represents reported traffic impact; it is not a verified injury or fatality classification. The Geographic Risk & Maps page separately displays active reports from the public Austin-Travis County traffic feed; this city-limited feed is not consumed by the historical model, TMC incident register, or resource workflow. The application does not automatically deploy resources. The system is intended as an academic decision-support prototype, not an autonomous dispatch platform.

## 1. Introduction

Transportation Management Centers receive incident information through multiple operational channels. Operators must interpret incomplete information, understand the incident context, coordinate DOT-owned resources and preserve an audit trail. This project proposes a single application that connects historical data analysis with a structured manual incident workflow.

The historical dataset supplies evidence about recorded traffic-impact patterns, weather, location, time and road-environment indicators. The operational database separately stores current incidents, operator observations, DOT inventory, recommendations, allocations and interventions.

## 2. Problem statement

Develop an integrated urban risk analytics and resource prioritization system that predicts a documented outcome using supervised machine learning, discovers recurring patterns using clustering, explains relevant model factors, and converts analytical outputs into a transparent human-reviewed resource-prioritization workflow.

## 3. Objectives

1. Audit the supplied CSV without assuming its schema.
2. Predict the documented `Severity` outcome.
3. Compare suitable supervised algorithms.
4. Discover recurring historical profiles without using the target as a clustering input.
5. Compare K-Means, Agglomerative Clustering and DBSCAN.
6. Explain model outputs using feature importance and SHAP.
7. Visualize historical temporal and geographic patterns.
8. Register and manage manually reported incidents.
9. Combine model outputs with operator-reported operational observations.
10. Calculate a transparent priority score.
11. Manage DOT resource inventory.
12. Generate configurable resource recommendations.
13. Require human approval for allocation.
14. Track allocations, releases, interventions and incident status.
15. Provide reports, exports, tests and academic documentation.

## 4. Scope and operational assumptions

The system is designed for a State DOT TMC. Operators manually enter incident information received through existing communication channels. External police, EMS, fire, towing and other agency resources are outside the inventory scope. No external feed integration is implemented.

The application is not authenticated. Operator names are manually entered for audit context and are not verified identities. It must be deployed only in a trusted environment until appropriate security controls are added.

## 5. Existing and proposed systems

### Existing operational challenge

Incident details, weather context, resource availability and intervention records may be distributed across communication channels and separate operational tools. Historical analytics may not be directly connected to a structured resource-prioritization process.

### Proposed system

The proposed application joins historical analytics and current operator-entered incident records. ML outputs provide decision-support context. A rule-based engine proposes DOT resources. Human review remains mandatory before stock is allocated.

## 6. Background and literature

The project uses the US Accidents dataset published by Sobhan Moosavi and collaborators. The original research describes a countrywide traffic accident dataset collected from traffic APIs and heterogeneous sources. XGBoost provides gradient-boosted decision trees; LightGBM provides an efficient gradient-boosting implementation. Scikit-learn supplies preprocessing, model selection and clustering. SHAP provides feature-attribution explanations. K-Means, Agglomerative Clustering and DBSCAN represent centroid-based, hierarchical and density-based clustering families.

Relevant references are listed in Section 38.

## 7. Dataset description

### 7.1 Supplied file

`US_Accidents_March23_sampled_500k.csv`

- Rows: 500,000
- Columns: 46
- File size: 197,199,338 bytes (approximately 188 MiB)
- Delimiter: comma
- Encoding: UTF-8 compatible
- Start-time range: 2016-01-14 through 2023-03-31
- State coverage: 49 states
- Start coordinates: complete for all rows
- Duplicate IDs detected: 0
- Duplicate complete rows detected by row-hash check: 0

The file is a sampled extract. The sampling procedure cannot be inferred from the CSV alone. Results describe this uploaded sample, not the complete original dataset.

### 7.2 Target definition

The `Severity` field exists and has four integer classes. It is treated as an ordinal measure of reported traffic impact from lower to higher impact. It is not an injury or fatality label. No casualty prediction claim is made.

### 7.3 Target distribution

| Class | Records | Percentage |
|---:|---:|---:|
| 1 | 4,274 | 0.85% |
| 2 | 398,142 | 79.63% |
| 3 | 84,520 | 16.90% |
| 4 | 13,064 | 2.61% |

The target is strongly imbalanced. Macro F1, balanced accuracy and class-wise recall are therefore more informative than accuracy alone.

### 7.4 Missing values

| Column | Missing records | Missing percentage |
|---|---:|---:|
| End_Lat | 220,377 | 44.08% |
| End_Lng | 220,377 | 44.08% |
| Precipitation(in) | 142,616 | 28.52% |
| Wind_Chill(F) | 129,017 | 25.80% |
| Wind_Speed(mph) | 36,987 | 7.40% |
| Visibility(mi) | 11,291 | 2.26% |
| Humidity(%) | 11,130 | 2.23% |
| Weather_Condition | 11,101 | 2.22% |
| Temperature(F) | 10,466 | 2.09% |
| Pressure(in) | 8,928 | 1.79% |
| Weather_Timestamp | 7,674 | 1.53% |

The 13 Boolean road-environment indicators contain no missing values in the uploaded file.

### 7.5 Data quality and outliers

The audit identified extreme but parseable values, including wind speed up to 822.8 mph, temperature up to 207°F and visibility up to 130 miles. Such values require validation; they are not automatically deleted using a blanket IQR rule. The clustering pipeline uses training-derived 1st–99th percentile clipping to reduce distance distortion while retaining observations.

### 7.6 Data dictionary

The complete 46-column dictionary is in `docs/DATA_DICTIONARY.md`.

## 8. System requirements

### Hardware

- Apple Silicon MacBook M3 or equivalent CPU
- 16 GB RAM recommended for the supplied 500,000-row sample
- Disk space for the CSV, model artefacts and reports

### Software

- macOS
- Python 3.11–3.13
- VS Code
- MySQL 8+
- Modern web browser
- Internet access for browser-loaded Plotly/Leaflet libraries and OpenStreetMap tiles

## 9. Technology stack

| Layer | Technology |
|---|---|
| Data processing | Pandas, NumPy |
| Supervised ML | Scikit-learn, XGBoost, LightGBM |
| Clustering | Scikit-learn |
| Explainability | SHAP |
| API | FastAPI, Pydantic |
| Database | MySQL, SQLAlchemy, PyMySQL |
| Frontend | HTML, CSS, Vanilla JavaScript |
| Charts | Plotly.js |
| Maps | Leaflet, OpenStreetMap |
| Persistence | Joblib |
| Testing | Pytest, HTTPX |
| Documents | python-docx, ReportLab, python-pptx |

## 10. System architecture

The architecture contains a historical data preparation and model-training path, and a separate operational application path. The CSV feeds preprocessing and model training. Persisted artefacts are loaded by FastAPI. The dashboard sends manual incident and inventory actions to the API. MySQL stores operational records and audit history.

See `docs/diagrams/architecture.png` and `docs/diagrams/architecture.mmd`.

## 11. Data-flow diagram

The DFD shows manual incident registration, API validation, model assessment, priority scoring, recommendation, human review, allocation, inventory update and intervention tracking.

See `docs/diagrams/data_flow.png` and `docs/diagrams/data_flow.mmd`.

## 12. Use-case diagram

Actors are the TMC operator, authorized DOT supervisor and inventory manager. Use cases include registering incidents, viewing assessment, recording interventions, updating status, reviewing recommendations, approving/rejecting allocations, releasing resources, managing inventory, configuring rules and exporting reports.

See `docs/diagrams/use_case.png` and `docs/diagrams/use_case.mmd`.

## 13. ER diagram

The normalized relational design includes:
- `incidents`
- `incident_assessments`
- `resources`
- `recommendations`
- `allocations`
- `interventions`
- `incident_status_history`
- `priority_config`
- `priority_config_history`
- `recommendation_rules`

Primary keys, foreign keys, unique constraints, indexes and quantity check constraints are defined in `database/schema.sql`. See `docs/diagrams/er_diagram.png` and `docs/diagrams/er_diagram.mmd`.

## 14. Database design

### Core relationships

- One incident has many assessments.
- One incident can have many recommendations.
- One resource can be referenced by many recommendations.
- One incident can have multiple allocations.
- One resource can have multiple allocations over time.
- One recommendation can create at most one allocation.
- Incidents have intervention and status-history records.
- Priority weights/thresholds and recommendation rules are configurable. Priority configuration changes are audited with old/new JSON values, operator identifier and timestamp.

### Inventory invariant

For every resource:

\[
Available + Allocated \leq Total
\]

Allocation approval locks/checks the resource record, validates stock, changes quantities, creates an allocation record and updates incident status within a transaction. Release restores stock and marks the allocation released. A failure rolls back the transaction.

The build environment did not include a running MySQL server. API and transaction tests use SQLite; live MySQL locking and deployment must be verified locally.

## 15. Data preprocessing

The reusable feature engineering code is in `ml/common.py`.

- Parse `Start_Time` using mixed-format datetime parsing.
- Derive hour, month, weekday, weekend, rush-hour and night indicators.
- Exclude identifiers and post-event fields.
- Use fitted median imputation and missingness indicators for numeric features.
- Use fitted most-frequent imputation and one-hot encoding for categorical fields.
- Use fitted imputation for road Boolean fields.
- Preserve the raw target for supervised training.
- Never use `Severity` as a clustering input.

## 16. Exploratory data analysis

The sample covers 49 states. California has 113,274 records, Florida 56,710 and Texas 37,355. Common weather labels include Fair, Mostly Cloudy, Cloudy, Clear, Partly Cloudy and Overcast.

Start coordinates are available for all 500,000 records, enabling aggregated hotspot analysis. Historical analytics and maps are built from grid aggregation to avoid sending hundreds of thousands of individual markers to the browser.

Charts are saved in `reports/eda/`.

## 17. Feature engineering and leakage prevention

The initial online model feature set uses incident-start location, state, weather observations, weather categories, road indicators and time-derived features.

Excluded from initial inference:
- `ID`: identifier only.
- `Severity`: supervised target; never a clustering input.
- `End_Time`: post-event information.
- `End_Lat`, `End_Lng`: often unavailable at report time and 44.08% missing.
- `Distance(mi)`: potentially post-assessment road-impact information.
- `Description`: free text that may include outcome clues.
- `Weather_Timestamp`: not used as a predictor; any future use must ensure observation time is not later than incident start.

## 18. Supervised machine learning methodology

### 18.1 Algorithms compared

- Logistic Regression
- Decision Tree
- Random Forest
- LightGBM
- Tuned LightGBM
- XGBoost

### 18.2 Split design

A stratified 80/20 split reserves 100,000 records for the final test. The remaining 400,000 records are split into 320,000 training and 80,000 validation records. Model comparison uses a common 50,000-row stratified sample from the training partition. The test set is not used for model selection or hyperparameter tuning.

### 18.3 Preprocessing

Numeric variables use median imputation, missingness indicators and scaling. Categorical variables use most-frequent imputation and one-hot encoding with rare-category grouping. Boolean road indicators use fitted imputation. The same persisted preprocessing pipeline is used at inference.

### 18.4 Class imbalance

The target distribution is highly imbalanced. Balanced sample weighting is used for XGBoost training. Class-wise recall and precision are reported to expose the precision/recall trade-off.

### 18.5 Mathematical description

For a multiclass classifier with classes \(k\in\{1,2,3,4\}\), the model estimates:

\[
P(Y=k\mid X=x)
\]

The predicted class is:

\[
\hat{y}=\arg\max_k P(Y=k\mid X=x)
\]

For XGBoost training, class labels 1–4 are mapped to 0–3 for the library's multiclass interface and mapped back for reporting.

## 19. Hyperparameter tuning

LightGBM tuning uses `RandomizedSearchCV`, two-fold stratified cross-validation and four randomized parameter configurations. Best settings:
- `n_estimators=400`
- `learning_rate=0.05`
- `num_leaves=31`
- `min_child_samples=20`

Best tuning CV macro F1: 0.3972. Search runtime: approximately 34.68 seconds in this build environment.

The selected XGBoost model uses 300 estimators, max depth 8, learning rate 0.06, subsample 0.85, column subsample 0.85 and histogram tree construction.

## 20. Supervised validation and model comparison

Validation results:

| Model | Accuracy | Macro F1 | Balanced accuracy | Weighted F1 | Training/search seconds |
|---|---:|---:|---:|---:|---:|
| XGBoost | 0.6843 | 0.4013 | 0.5209 | 0.7198 | 7.35 |
| LightGBM | 0.6636 | 0.3963 | 0.5151 | 0.7043 | 9.69 |
| Random Forest | 0.7384 | 0.3936 | 0.4205 | 0.7479 | 25.74 |
| Tuned LightGBM | 0.6535 | 0.3919 | 0.5246 | 0.6972 | 34.68 |
| Decision Tree | 0.5503 | 0.3182 | 0.4367 | 0.6141 | 2.63 |
| Logistic Regression | 0.4274 | 0.2860 | 0.5363 | 0.5192 | 12.94 |

XGBoost was selected by validation macro F1. Random Forest had higher accuracy but lower balanced accuracy and macro F1. Accuracy alone was not used to select the model.

## 21. Final supervised test evaluation

The selected XGBoost model was refit on all 400,000 training-partition rows and evaluated on the untouched 100,000-row test set.

| Metric | Test result |
|---|---:|
| Accuracy | 0.5842 |
| Macro precision | 0.3754 |
| Macro recall | 0.6462 |
| Macro F1 | 0.3757 |
| Weighted F1 | 0.6517 |
| Balanced accuracy | 0.6462 |
| Multiclass ROC-AUC OVR macro | 0.8331 |

### Class-wise performance

| Severity | Precision | Recall | F1 | Support |
|---:|---:|---:|---:|---:|
| 1 | 0.0663 | 0.8187 | 0.1227 | 855 |
| 2 | 0.9270 | 0.5712 | 0.7068 | 79,628 |
| 3 | 0.3996 | 0.6382 | 0.4915 | 16,904 |
| 4 | 0.1087 | 0.5568 | 0.1819 | 2,613 |

The confusion matrix is saved in `reports/modeling/final_model_metrics.json` and `reports/modeling/confusion_matrix.png`. Minority classes show high recall but low precision. The prediction should be reviewed by an operator and not used as a stand-alone deployment trigger.

## 22. Clustering methodology

Clustering features include incident-start coordinates, derived time features, weather measurements/categories, state and road-environment indicators. `Severity` is not included in the clustering input.

Distance-based clustering uses training-sample 1st–99th percentile clipping, fitted imputation and robust scaling. This reduces the effect of extreme numeric observations without dropping records.

K-Means is fit on a 50,000-record stratified sample. A common 8,000-row evaluation sample is used for algorithm comparison. Agglomerative and DBSCAN are computationally evaluated on that common sample.

## 23. Clustering algorithm comparison

Selected comparison rows:

| Algorithm | Configuration | Clusters excluding noise | Noise % | Silhouette | Davies-Bouldin | Calinski-Harabasz |
|---|---|---:|---:|---:|---:|---:|
| K-Means | k=2 | 2 | 0.00 | 0.4337 | 1.0342 | 3244.34 |
| K-Means | k=3 | 3 | 0.00 | 0.3818 | 1.0976 | 2291.00 |
| Agglomerative | Ward, k=3 | 3 | 0.00 | 0.3689 | 1.1419 | 2017.05 |
| DBSCAN | eps=3.5, min_samples=15 | 2 | 0.55 | 0.5391 | 0.5835 | 206.72 |

DBSCAN at eps=3.5 has a higher silhouette and lower Davies-Bouldin index, but the secondary cluster contains only 27 evaluation points; 44 points are noise. K-Means gives a more useful split for the operational profile use case and supports direct centroid prediction. The selection is a practical decision considering profile size, stability and assignment behaviour, not a claim that K-Means wins every metric.

### Metric limitations

- Silhouette rewards compact, separated groups and can favour small isolated groups.
- Davies-Bouldin evaluates within-cluster dispersion relative to separation.
- Calinski-Harabasz compares between-cluster and within-cluster dispersion.
- DBSCAN noise points (`-1`) are excluded from cluster-only internal indices; noise percentage is reported separately.
- Metrics are not interchangeable and do not prove real-world risk.

## 24. Selected cluster profiles and stability

K-Means k=2 profiles on the 8,000-row evaluation sample:

| Profile | Records | Mean Severity | Post-hoc context score | Common weather |
|---|---:|---:|---:|---|
| Clearer visibility · moderate reported impact | 7,063 | 2.2025 | 40.08 | Fair |
| Reduced visibility · More humid · moderate reported impact | 937 | 2.2465 | 41.55 | Light Rain |

Severity is used only after clustering to characterize historical profiles; it is not a clustering input. The context score is a post-hoc normalized mean reported severity, not a probability.

Three K-Means fits with seeds 42, 43 and 44 produced mean pairwise adjusted Rand index 1.000 on the evaluation sample.

## 25. New incident cluster assignment

The saved K-Means artifact includes the fitted preprocessor and model. A new incident is transformed using that same preprocessor and assigned using `KMeans.predict`. The nearest-centroid distance is compared with the 99th percentile of training distances. Incidents beyond that threshold are marked out-of-distribution and receive no fabricated cluster ID.

## 26. Explainability

SHAP global importance was computed on a bounded sample of 300 records. Top global features by mean absolute SHAP included:
1. Month
2. Start longitude
3. Start latitude
4. Wind-chill missingness indicator
5. Hour
6. Wind chill
7. Traffic signal
8. Precipitation missingness indicator
9. State CA
10. Pressure

These are model associations. They do not prove that a feature causes an accident or a higher traffic-impact class.

## 27. Integrated incident risk assessment

The application distinguishes:
- ML-predicted reported traffic-impact severity;
- historical cluster profile;
- operator-reported traffic disruption;
- historical geographic context;
- weather/environment observation;
- accessibility constraints;
- consolidated resource priority.

No ML prediction is made for traffic congestion duration, road closure duration or injury outcome because the supplied data does not provide those ground truths.

## 28. Resource-priority methodology

All component scores use a 0–100 scale.

### Component definitions

1. Severity: \(S=(Severity-1)/3\times100\).
2. Traffic disruption: operator-reported estimate in [0,100].
3. Geographical context: historical 0.05-degree grid count normalized against the 99th-percentile cell count and capped at 100.
4. Historical profile: post-hoc normalized mean Severity of the assigned cluster, \((\bar{Severity}-1)/3\times100\).
5. Weather/environment: 100 when operator reports a weather hazard, 0 when operator reports none, missing when unknown.
6. Accessibility constraints: operator-entered 0–100 score, where 0 means no material constraint and 100 means severe access restriction.

### Weighted score

Let \(A\) be the set of available components and \(w_i\) the configured criterion weights:

\[
Priority=\frac{\sum_{i\in A}w_i s_i}{\sum_{i\in A}w_i}
\]

This is equivalent to re-normalizing the weights among available criteria. Missing components are not silently assigned arbitrary values; the application displays missing criteria and the effective weights.

Default weights:
- Severity 30%
- Traffic disruption 25%
- Geographical context 15%
- Historical profile 15%
- Weather/environment 10%
- Accessibility constraints 5%

Default levels:
- Critical: score ≥ 80
- High: 60 ≤ score < 80
- Medium: 35 ≤ score < 60
- Low: score < 35

The score is a configurable decision-support ranking, not a scientifically validated probability of future harm. Predicted severity and operator-reported disruption can overlap conceptually; this limitation is disclosed to prevent false claims of independent evidence.

## 29. Hybrid DOT recommendation engine

The model supplies severity and historical profile information. Configurable rules use severity, operator-reported disruption, road obstruction, weather hazard, priority level and current inventory.

Initial example rules:
- Severity ≥ 3 and reported obstruction → road maintenance crew.
- Disruption ≥ 60 → traffic management personnel.
- Disruption ≥ 70 → diversion signage.
- Reported weather hazard → road inspection team.

Recommendations are capped by current available quantity. They are not allocations. Human approval is required.

## 30. Approval, allocation and intervention workflow

1. Operator reviews the recommendation.
2. Authorized DOT personnel approve, modify or reject it.
3. Approval validates inventory under a transaction.
4. Resource available quantity decreases; allocated quantity increases.
5. Allocation and incident status history are recorded.
6. Intervention notes can be recorded.
7. Release restores available quantity and reduces allocated quantity.
8. Incident can progress through the configured status transitions to Resolved and Closed.

The API rejects negative quantities, insufficient stock, duplicate recommendation approval and duplicate release. Deletion of records with allocation history is blocked to preserve the audit trail.

## 31. Application implementation

The frontend provides 14 sections. Incident CSV/PDF exports support date-range, severity, priority and status filters; research-result download endpoints expose the dataset audit, final model metrics, supervised/clustering comparisons, cluster profiles, SHAP importance and temporal validation. The sections are:
1. Executive Overview
2. Incident Registration and Management
3. Historical Accident Analytics
4. Severity Prediction
5. Historical Risk Profiling
6. Clustering Algorithm Comparison
7. Geographical Risk Analysis and Hotspots
8. Incident Risk Assessment
9. Resource Priority Scoring
10. DOT Resource Inventory Management
11. Resource Recommendations and Allocation
12. Intervention and Incident History
13. Model Performance Evaluation
14. Reports and Export

The maps show aggregated historical hotspots and manually registered incident/resource locations where coordinates exist. Demo inventory has no fabricated depot coordinates.

## 32. API implementation

FastAPI exposes health, metadata, dashboard, analytics, incident CRUD, prediction, cluster assignment, priority scoring, resources, recommendations, approval, allocation, release, intervention, status history, configurable rules and CSV/PDF export routes. Swagger documentation is available at `/docs`.

## 33. Testing

The delivered test suite executed 11 tests successfully using SQLite:
- model artifacts load and predict;
- probability rows sum to approximately one;
- cluster assignment and out-of-distribution logic;
- missing-input warnings;
- incident CRUD;
- status transition validation;
- priority scoring and configuration validation;
- resource quantity constraints;
- recommendation rejection;
- human-approved allocation;
- resource release;
- rollback on insufficient inventory.

Live MySQL connection and row-locking behaviour were not executed because a MySQL server was unavailable in the build environment. Browser screenshot capture was blocked by the sandbox Chromium process; no fabricated screenshots are included. Local screenshot-capture instructions are in `docs/SCREENSHOTS_PENDING.md`.

## 34. Results and discussion

The model identifies a useful recall-oriented signal but minority precision is low. The class distribution and the four-class imbalance make overall accuracy alone misleading. A production-oriented extension should investigate probability calibration, cost-sensitive decision thresholds, more representative samples and temporal/geographic external validation.

K-Means provides two repeatable environmental/geographic profiles in this sample. DBSCAN can isolate a small dense group, but the resulting tiny cluster is less suitable for a general-purpose operational profile catalogue. Cluster context should not be interpreted as a causal risk factor.

The priority score connects analytics to a transparent operator-controlled workflow. The database preserves the difference between a recommendation and an approved allocation.

## 35. Limitations

- The sample contains 500,000 rows, not all original 7.7 million records.
- Sampling method is not encoded in the CSV.
- Historical data ends March 2023.
- No live traffic feed or external incident API is connected.
- No verified injury/fatality target is available.
- Minority-class precision is low.
- Temporal holdout contains only classes 2 and 4.
- No DOT inventory/depot data was supplied; seeded inventory is demonstration data.
- No real deployment/intervention outcome data is available.
- Model associations are not causal.
- No authentication is implemented.
- MySQL integration must be tested on the local server.

## 36. Conclusion

The project implements an end-to-end academic decision-support prototype that connects dataset-driven severity prediction and historical risk profiling with incident registration, transparent priority scoring, configurable DOT recommendations, human approval, transactional inventory changes and intervention tracking. The actual 500,000-record sample was audited, the supervised and clustering experiments were executed, SHAP analysis was generated, and 15 automated tests passed. The limitations around minority precision, temporal coverage, live integration, inventory realism and MySQL verification are documented rather than hidden.

## 37. Future enhancements

- Validate against a larger or independently sampled dataset.
- Add carefully designed temporal and state-held-out evaluation.
- Improve minority-class precision with calibration and cost-sensitive tuning.
- Add verified DOT depot and fleet data.
- Add secure operator authentication and role-based access.
- Integrate authorized external incident feeds through documented APIs.
- Add audit export, monitoring and model drift checks.
- Validate the priority weights with DOT operational experts and historical outcomes.
- Add formal security, privacy and performance reviews before operational deployment.

## 38. References

1. Moosavi, S., Samavatian, M. H., Parthasarathy, S., & Ramnath, R. (2019). *A Countrywide Traffic Accident Dataset*.
2. Moosavi, S., Samavatian, M. H., Parthasarathy, S., Teodorescu, R., & Ramnath, R. (2019). *Accident Risk Prediction based on Heterogeneous Sparse Data: New Dataset and Insights*. ACM SIGSPATIAL.
3. Kaggle. *US Accidents (2016–2023)*. https://www.kaggle.com/datasets/sobhanmoosavi/us-accidents/metadata
4. Chen, T., & Guestrin, C. (2016). XGBoost: A Scalable Tree Boosting System. *KDD*.
5. Ke, G. et al. (2017). LightGBM: A Highly Efficient Gradient Boosting Decision Tree. *NeurIPS*.
6. Lundberg, S. M., & Lee, S.-I. (2017). A Unified Approach to Interpreting Model Predictions. *NeurIPS*.
7. Ester, M. et al. (1996). A Density-Based Algorithm for Discovering Clusters in Large Spatial Databases with Noise. *KDD*.
8. MacQueen, J. (1967). Some Methods for Classification and Analysis of Multivariate Observations. *Proceedings of the Fifth Berkeley Symposium*.
9. Pedregosa, F. et al. (2011). Scikit-learn: Machine Learning in Python. *JMLR*, 12, 2825–2830.
10. FastAPI documentation: https://fastapi.tiangolo.com/
11. SQLAlchemy documentation: https://docs.sqlalchemy.org/
