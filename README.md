# Integrated Urban Risk Analytics and Resource Prioritization System

**Academic project:** B.Tech II-I (KR24, 2025–26 Admitted), SDC-I, A.Y. 2026–27  
**Operational stakeholder:** State Department of Transportation (DOT)  
**Operational unit:** Transportation Management Center (TMC)

This repository contains a decision-support application for manually reported road incidents. It combines historical traffic-impact severity prediction, historical risk-profile clustering, transparent priority scoring, configurable DOT resource recommendations, human-approved allocation, and intervention tracking.

> **Operational boundary:** The Geographic Risk & Maps section includes a separate, keyless public feed of active Austin-Travis County traffic reports. Coverage is limited to Austin, and those reports are not added to the historical model, TMC incident register, priority score, or resource dispatch workflow. TMC personnel still register operational incidents manually. Recommendations are advisory; an authorized human must approve every allocation. Police, fire, EMS, towing and other external agency resources are outside the application's inventory scope.

The Austin feed is served by the City of Austin Socrata dataset [Real-Time Traffic Incident Reports](https://data.austintexas.gov/d/dx9v-zd7x), which the publisher says is updated approximately every five minutes. The browser requests its public JSON endpoint without an API key. Feed availability and freshness depend on the city publisher; verify conditions with the relevant local or state DOT before operational use. This is not a nationwide feed.

## 1. Dataset used

The supplied primary dataset is:

`US_Accidents_March23_sampled_500k.csv`

- 500,000 rows and 46 columns
- approximately 188 MiB
- start-time coverage: 2016-01-14 through 2023-03-31
- 49 US states
- `Severity` target present, classes 1–4
- no duplicate IDs or duplicate full rows detected in the uploaded sample
- start coordinates present for every row

The target describes **reported traffic-impact severity**, not verified injury or fatality severity. The uploaded file is a sampled 500,000-row extract; the sample-selection procedure is not encoded in the CSV. The current severity model was fit on a separate random sample of 510,000 valid rows streamed from the 7.7-million-row source CSV. Only those 510,000 rows were used for the deployment refit; this is not a model trained on all 7.7 million records. Historical dashboard aggregates still use the supplied 500,000-row sample.

The dataset is distributed for non-commercial research under CC BY-NC-SA 4.0. Cite the Kaggle dataset page and the original Moosavi et al. research papers when using it. Dataset page: https://www.kaggle.com/datasets/sobhanmoosavi/us-accidents/metadata

**The raw CSV is intentionally not included in this ZIP.**

## 2. Current model results

### Supervised learning

- Algorithms compared: Logistic Regression, Decision Tree, Random Forest, LightGBM, tuned LightGBM and XGBoost.
- Selection: XGBoost, selected by validation macro F1.
- Final model: `models/supervised/severity_pipeline.joblib`.
- Training sample: 510,000 valid rows randomly sampled from the full source; the saved deployment model was refit on all 510,000.
- Holdout evaluation split: 408,000 training / 81,600 validation / 102,000 test records. Model comparison used 30,000 training rows.
- Held-out test accuracy: 0.5762.
- Held-out test macro F1: 0.3738.
- Held-out test balanced accuracy: 0.6465.
- Held-out test weighted F1: 0.6448.
- Held-out test multiclass ROC-AUC OVR macro: 0.8316.

The previous 500,000-row workflow reported accuracy 0.5842, macro F1 0.3757, balanced accuracy 0.6462 and ROC-AUC 0.8331. The current scores are similar but do not show a measurable improvement; the runs used different random samples and holdout splits, so this is not a controlled comparison. More training rows do not guarantee better predictions.

Minority-class precision is low; see `reports/modeling/final_model_metrics.json` and the report. This model is decision support only.

### Clustering

- Selected operational assignment algorithm: K-Means, k=2.
- Fit sample: 50,000 records.
- Common algorithm evaluation sample: 8,000 records.
- Silhouette: 0.4337.
- Davies-Bouldin: 1.0342.
- Calinski-Harabasz: 3244.34.
- Mean pairwise adjusted Rand index across seeds 42, 43, 44: 1.000.
- Cluster artifact: `models/clustering/cluster_assignment.joblib`.

DBSCAN and Agglomerative are comparison experiments. DBSCAN's higher silhouette at one tested setting isolated a very small secondary group; K-Means provided more balanced and repeatable operational profiles. Cluster profile names and summaries are saved in `reports/clustering/`.

### Explainability and temporal experiment

SHAP global explanations were generated using 300 sampled rows. Feature contributions are associations, not causal effects.

A chronological holdout trains through 2022 and tests January–March 2023. That short holdout contains only target classes 2 and 4, so it is explicitly limited and is not used to select the final model.

## 3. Repository structure

```text
Integrated_Urban_Risk_Analytics/
├── backend/
│   ├── main.py
│   ├── database.py
│   ├── models.py
│   ├── schemas/
│   └── services/
├── frontend/
│   ├── index.html
│   ├── css/style.css
│   └── js/
├── ml/
│   ├── inspect_data.py
│   ├── common.py
│   ├── preprocess.py
│   ├── build_analytics.py
│   ├── train_supervised.py
│   ├── evaluate_saved_model.py
│   ├── tune_lightgbm.py
│   ├── train_clustering.py
│   ├── explainability.py
│   ├── temporal_validation.py
│   └── generate_plots.py
├── database/
│   ├── schema.sql
│   └── seed.sql
├── data/
│   ├── raw/                 # Put the CSV here; excluded from ZIP
│   └── processed/           # Generated features; excluded from ZIP
├── models/
│   ├── supervised/
│   └── clustering/
├── reports/
│   ├── eda/
│   ├── modeling/
│   ├── clustering/
│   └── prioritization/
├── docs/
│   ├── diagrams/
│   ├── DATA_DICTIONARY.md
│   └── SYSTEM_DESIGN.md
├── tests/
├── requirements.txt
├── .env.example
├── run_project.sh
└── run_ml_pipeline.sh
```

## 4. MacBook M3 setup

### 4.1 Prerequisites

- macOS on Apple Silicon
- Python 3.11–3.13 (the build and experiments in this workspace used Python 3.13.5)
- VS Code
- MySQL 8+
- Terminal

Check Python:

```bash
python3 --version
```

### 4.2 Place the dataset

Download the sampled CSV from the Kaggle dataset page (or use the exact supplied file) and place it here:

```text
Integrated_Urban_Risk_Analytics/data/raw/US_Accidents_March23_sampled_500k.csv
```

Do not rename the file unless you also pass the new path to the scripts.

### 4.3 Create and activate a virtual environment

From the project root:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

In VS Code, select the interpreter at `.venv/bin/python`.

### 4.4 Configure MySQL

Install/start MySQL with Homebrew if it is not already installed:

```bash
brew install mysql
brew services start mysql
```

Connect to MySQL:

```bash
mysql -u root -p
```

Create a dedicated local application user. Replace the example password with your own; do not commit it:

```sql
CREATE USER 'urban_user'@'localhost' IDENTIFIED BY 'CHANGE_THIS_PASSWORD';
GRANT ALL PRIVILEGES ON urban_risk.* TO 'urban_user'@'localhost';
FLUSH PRIVILEGES;
```

Exit MySQL, then create the database and tables:

```bash
mysql -u root -p < database/schema.sql
```

Optionally insert the demonstration inventory and rules:

```bash
mysql -u root -p urban_risk < database/seed.sql
```

The API also creates tables and inserts demonstration inventory/configuration if the database is empty. The seed inventory is clearly labelled **DEMONSTRATION ONLY**. Replace its quantities and depot coordinates with verified DOT inventory before any operational use.

### 4.5 Configure environment variables

```bash
cp .env.example .env
```

Open `.env` and set:

```dotenv
DATABASE_URL=mysql+pymysql://urban_user:CHANGE_THIS_PASSWORD@127.0.0.1:3306/urban_risk
API_HOST=127.0.0.1
API_PORT=8000
CORS_ORIGINS=http://127.0.0.1:5500,http://localhost:5500
DATASET_PATH=data/raw/US_Accidents_March23_sampled_500k.csv
MODEL_DIR=models
REPORT_DIR=reports
```

Do not place real credentials in source files or the ZIP.

## 5. Run the data science pipeline

Activate the virtual environment and run from the project root.

### 5.1 Dataset inspection

```bash
python ml/inspect_data.py --input data/raw/US_Accidents_March23_sampled_500k.csv
```

The original inspection report is in `reports/eda/DATASET_INSPECTION.md`; the machine-readable audit is `reports/eda/dataset_audit.json`.

### 5.2 Preprocessing

```bash
python ml/preprocess.py
```

Creates `data/processed/model_features.csv`. This generated data file is not included in the ZIP.

### 5.3 Historical analytics and geographic index

```bash
python ml/build_analytics.py
```

Creates dashboard-ready historical aggregates and a grid-based geographic context index under `reports/eda/`.

### 5.4 Supervised training and model comparison

```bash
python ml/train_supervised.py --compare-rows 50000
```

This:
1. creates a stratified train/test split;
2. reserves a validation partition for model selection;
3. compares multiple classifiers on a common training sample;
4. tunes LightGBM using training-only cross-validation;
5. performs three-fold macro-F1 validation for the selected model;
6. refits the selected model on the complete training partition;
7. saves the final pipeline.

To use the full original dataset for the deployable severity model, run this Windows PowerShell command (replace the path if the CSV is stored elsewhere):

```powershell
python ml/train_supervised.py --input "C:\Users\paras\Downloads\US_Accidents_March23.csv" --compare-rows 50000 --refit-all-rows
```

The script evaluates on a stratified 20% holdout first, then refits the saved deployment pipeline on every row with a valid `Severity` value. The holdout metrics remain from before that refit. Full-data training may require substantial memory and time; more rows do not guarantee better performance, so compare the held-out metrics. Do not run `evaluate_saved_model.py` on the same input after an all-row refit; it will reject that potentially leaky evaluation.

Without `--refit-all-rows`, evaluate the saved training-partition model on its untouched test split:

```bash
python ml/evaluate_saved_model.py
```

### 5.5 Clustering

```bash
python ml/train_clustering.py
```

Compares K-Means, Agglomerative and DBSCAN on a common evaluation sample. The saved K-Means assignment artifact uses a 99th-percentile centroid-distance threshold; out-of-distribution incidents are not assigned a fabricated cluster.

### 5.6 Explainability

```bash
python ml/explainability.py
```

Produces feature importance and SHAP global importance outputs. SHAP is limited to a bounded sample to control runtime and memory.

### 5.7 Temporal validation and plots

```bash
python ml/temporal_validation.py
python ml/generate_plots.py
```

The temporal experiment is a short-window check only; see its JSON report for the missing target classes.

### 5.8 Run the pipeline in one command

```bash
./run_ml_pipeline.sh
```

The script expects the CSV at the default path. An alternate path can be supplied as the first argument.

## 6. Start the application

### Option A: Combined startup

After MySQL, `.env`, and model training are ready:

```bash
./run_project.sh
```

This script creates/activates the virtual environment, installs dependencies, starts FastAPI and serves the static frontend.

Open:

- Dashboard: http://127.0.0.1:5500
- Swagger API documentation: http://127.0.0.1:8000/docs
- Health check: http://127.0.0.1:8000/health

Press Control-C to stop both local servers.

### Option B: Start services separately

Terminal 1 — backend:

```bash
source .venv/bin/activate
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```

Terminal 2 — frontend:

```bash
cd frontend
python3 -m http.server 5500
```

Open http://127.0.0.1:5500.

### Model availability

If model artifacts are missing, the API remains available but prediction/cluster fields are reported as unavailable. Run the training scripts; the application does not fabricate a model result.

## 7. Application workflow

1. Register a manually reported incident.
2. Supply available dataset-supported weather, location, time and road features.
3. Review severity probabilities and missing-input warnings.
4. Review the historical cluster assignment or out-of-distribution message.
5. Review the priority score and each component contribution.
6. Generate DOT resource recommendations.
7. A human operator approves, modifies or rejects each recommendation.
8. Approval creates a transactional allocation and updates inventory.
9. Record interventions and incident status changes.
10. Release resources when no longer required.
11. Resolve and close the incident.

The six default priority weights are severity 30%, operator-reported disruption 25%, geographical context 15%, historical profile 15%, weather/environment 10%, and accessibility constraints 5%. Available criteria are normalized to a common 0–100 scale; missing criteria are excluded and the remaining weights are re-normalized. The score is not a probability of harm.

## 8. Database and integrity

The relational schema includes incidents, assessments, resources, recommendations, allocations, interventions, incident status history, priority configuration, priority-change audit history and recommendation rules.

Inventory invariant:

`available_quantity + allocated_quantity <= total_quantity`

Allocations and releases run inside database transactions. The API prevents negative stock, duplicate approval of the same recommendation, release of an already released allocation, and deletion of records that have allocation history.

The automated tests use SQLite for fast isolated tests. **A live MySQL server was not available in the build environment, so MySQL connection, locking and deployment integration must still be verified locally.** Production use should use MySQL/InnoDB.

## 9. Rebuild academic documents and diagrams

The editable report, PDF, viva Q&A and PowerPoint are already included. To regenerate them after changing project results:

```bash
brew install graphviz
python docs/diagrams/render_diagrams.py
python docs/build_academic_package.py
python docs/build_viva.py
python presentation/build_presentation.py
```

## 10. Tests

Run:

```bash
source .venv/bin/activate
pytest -q
```

The delivered test suite covers saved-model inference, probability sums, cluster assignment, missing-input warnings, incident CRUD, inventory validation, priority configuration, human approval/rejection, allocation/release, rollback on insufficient stock and status transitions.

Tests run in the build workspace: 15 passed. The tests use SQLite, not a live MySQL server.

## 11. Reports and exports

- Dataset audit: `reports/eda/`
- Supervised comparison and final metrics: `reports/modeling/`
- SHAP global importance: `reports/modeling/shap_global_importance.csv`
- Clustering comparison and profiles: `reports/clustering/`
- Architecture and ER diagram sources/images: `docs/diagrams/`
- Operational CSV/PDF exports: dashboard Reports section

The dashboard Reports section supports date, severity, priority and status filters for incident CSV/PDF exports, plus downloads for dataset audit, final model metrics, supervised/clustering comparisons, cluster profiles, SHAP importance and temporal validation. The project report, presentation and viva materials are in `docs/` and `presentation/`.

## 12. Deployment notes

First verify the full local workflow. The following are example deployment paths, not a completed cloud deployment.

### Option A: Free demonstration hosting

- **Frontend:** a free static-site service such as Render Static Sites.
- **API:** a free Python web service such as Render Web Services. Render currently lists 750 free instance hours per workspace per month, but free web services spin down after 15 minutes without inbound traffic and can take about a minute to wake. The free filesystem is ephemeral, so keep model artifacts in the deployment package rather than writing them as persistent state. The 512 MB free service may be too small for some ML runtime combinations; monitor memory and move to a larger plan if needed. See https://render.com/docs/free and https://render.com/hosting/fastapi.
- **MySQL:** Oracle Cloud Infrastructure currently lists a standalone MySQL HeatWave Always Free database with up to 50 GB storage and 50 GB backup storage. It is a single-node, no-SLA service with limitations; it is suitable for learning/prototyping, not production. See https://www.oracle.com/mysql/free/ and https://docs.oracle.com/en-us/iaas/mysql-database/doc/features-mysql-heatwave-service.html.

### Option B: Low-cost managed MySQL

Use a paid MySQL 8+ managed database if you need predictable availability, backups, support or larger resources. Check current provider pricing. Aiven's MySQL free tier is not a current new-account option: new free instances stopped being available on 6 November 2026 and remaining free services are scheduled to end on 21 December 2026. See https://aiven.io/changelog/507f8b1b-dd8f-4841-ac4a-940ac492b688.

### Deployment steps

1. Push the project repository to a Git provider. The original CSV is excluded; the two required trained model artifacts are included in Git. `.python-version` pins Render builds to Python 3.13.5, which is compatible with the project's pinned SHAP dependencies.
2. Create the MySQL database and run `database/schema.sql`. Optionally run `database/seed.sql`.
3. Create a Python web service with build command `pip install -r requirements.txt` and start command:

   ```bash
   uvicorn backend.main:app --host 0.0.0.0 --port $PORT
   ```

4. Configure `DATABASE_URL`, `CORS_ORIGINS`, `MODEL_DIR=models`, and `REPORT_DIR=reports` as service environment variables. Use the database provider's TLS connection settings and never commit credentials.
5. Create a static-site service with publish directory `frontend`.
6. Edit `frontend/js/config.js` so `window.API_BASE_URL` points to the public API origin.
7. Set the API's `CORS_ORIGINS` to the exact static frontend origin.
8. Confirm `/health`, Swagger, database connectivity, model loading and a complete test incident workflow.

Free services can sleep, restart, impose storage/network quotas or change their terms. The free Oracle MySQL option has no high-availability SLA. Do not use these tiers for real operational dispatch or sensitive production data. Cloud deployment was not executed in this build environment.

OpenStreetMap tiles and the Plotly/Leaflet browser libraries are loaded from public CDNs, so the map/chart experience requires browser internet access.

## 13. Academic and operational limitations

- Only the supplied 500,000-record sample was used.
- Historical model data ends in March 2023. The separate Austin public feed is not used for model training or inference.
- The target is reported traffic impact, not injury/fatality severity.
- Minority-class precision is weak and must be disclosed.
- The temporal holdout lacks two target classes.
- Geographic context is historical sample concentration, not a future-risk probability.
- Cluster labels summarize patterns and do not establish causes.
- Demo resource quantities/locations are placeholders and must be replaced.
- No real DOT dispatch, emergency-agency integration or automated deployment is implemented.
- The application is not authenticated; it must be used only in a trusted local/controlled environment until an appropriate security layer is added.

## 14. References

1. Moosavi, S., Samavatian, M. H., Parthasarathy, S., & Ramnath, R. (2019). *A Countrywide Traffic Accident Dataset*.  
2. Moosavi, S., Samavatian, M. H., Parthasarathy, S., Teodorescu, R., & Ramnath, R. (2019). *Accident Risk Prediction based on Heterogeneous Sparse Data: New Dataset and Insights*. ACM SIGSPATIAL.  
3. Kaggle. *US Accidents (2016–2023)*. https://www.kaggle.com/datasets/sobhanmoosavi/us-accidents/metadata  
4. Pedregosa, F. et al. (2011). Scikit-learn: Machine Learning in Python. *JMLR*, 12, 2825–2830.  
5. Chen, T., & Guestrin, C. (2016). XGBoost: A Scalable Tree Boosting System. *KDD*.  
6. Ke, G. et al. (2017). LightGBM: A Highly Efficient Gradient Boosting Decision Tree. *NeurIPS*.  
7. Lundberg, S. M., & Lee, S.-I. (2017). A Unified Approach to Interpreting Model Predictions. *NeurIPS*.  
8. Ester, M. et al. (1996). A Density-Based Algorithm for Discovering Clusters in Large Spatial Databases with Noise. *KDD*.  
9. MacQueen, J. (1967). Some Methods for Classification and Analysis of Multivariate Observations. *Proceedings of the Fifth Berkeley Symposium*.  
10. SQLAlchemy documentation: https://docs.sqlalchemy.org/  
11. FastAPI documentation: https://fastapi.tiangolo.com/
