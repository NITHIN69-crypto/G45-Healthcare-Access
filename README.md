# G45 - Healthcare Access Barrier Grouping

This repository contains the research pipeline for grouping household profiles by reported healthcare access barriers in NSS 80th Round Health Schedule 25.0 data. It does not diagnose or predict disease, and it does not measure objective geographic access. Exact distance and travel-time features require separately sourced geographic and facility data.

## Current implementation

The research pipeline and Phases 0–3 are complete. Phase 1 validates and links the seven level-wise NSS files using the complete 16-field household key, documents missingness and data quality, and builds household features. Phases 2 and 2B create eligibility-aware barrier analyses and compare exploratory clustering methods; the reference is a three-class StepMix LCA. Phase 3 evaluates PSU-held-out stability and documents model limitations.

Phase 4 adds a read-only FastAPI backend backed locally by Python's built-in SQLite. It serves aggregate research results and saved reference-model metadata when the aggregate store has been seeded. The repository also contains the implemented React/TypeScript/Vite frontend under `frontend/`; it consumes real aggregate API responses and keeps household inference visibly disabled because no public prediction endpoint exists.

The reference LCA is provisional and internally promising, not externally validated. Its 3,724-household eligible population excludes 2,110 complete-key households without an eligible observed barrier response and 8 incomplete-key households. Do not treat those excluded households as barrier-free or assign them one of the three classes.

## Requirements

- Python 3.11 or newer
- Dependencies listed in requirements.txt (pandas, NumPy, and StepMix for Phase 2B LCA)

Install in a virtual environment:

    python -m venv .venv
    .\.venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt

## Run Phase 1

From the project root:

    python -m ml_engine.data_pipeline --config ml_engine/config/phase1.toml

The TOML config uses paths relative to the project root. Change those paths there if the raw CSV folder or output locations change. Keep original archives and extracted inputs under data/raw; the pipeline reads them without modifying them.

## Outputs

- data/processed/phase1/validated_household_master.csv.gz - one row per L1 household row, original L1 columns plus linked summaries and typed context fields.
- data/processed/phase1/household_feature_matrix.csv.gz - household IDs, survey weight, selected socioeconomic context, utilization counts and reported barrier features.
- data/processed/phase1/unresolved/L*_unresolved_records.csv.gz - incomplete-key, unmatched-key, and duplicate-identifier child rows retained with a reason label.
- reports/data_quality_report.csv - row, key, duplicate, numeric, and selected code checks.
- reports/missingness_report.csv - blank counts by source field; blanks are preserved and not interpreted as negative barrier responses.
- reports/household_linkage_report.csv and reports/partial_key_diagnostic.csv - exact-key linkage plus a non-linking diagnostic for the incomplete suno pattern.
- reports/invalid_code_report.csv - observed values outside the checked official code lists.
- reports/feature_dictionary.csv - definitions, sources, denominators, aggregation rules and limitations.
- reports/preprocessing_summary.json, reports/reproducibility_metadata.json, and reports/phase1_pipeline.log.

The official final household weight is derived as mult / 100. Use survey-design-aware methods for population estimates and uncertainty. Event reason shares use only nonblank responses as their denominator; a blank is never converted into “no barrier.” Exact-key unmatched records are preserved separately. The partial-key diagnostic is for investigation only; it never changes identifiers or creates links.

## Run Phase 2

From the project root, after installing requirements:

    python -m ml_engine.clustering.run_experiments --repeats 5 --silhouette-sample 350

This writes a separate rural Maharashtra cohort and feature matrix under `data/processed/phase2`, feature definitions under `research`, reports under `reports/phase2`, and experiment settings plus household assignments (only if a defensible candidate passes the screen) under `artifacts/phase2`. It does not overwrite Phase 1 files or raw data. HDBSCAN is optional and is reported as skipped when the `hdbscan` package is unavailable. The current implementation uses NumPy/pandas for its baseline algorithms and does not depend on scikit-learn.

The current candidate screen requires minimum cluster share >=5%, mean repeated-sample ARI >=0.60, and silhouette >=0.05. These are exploratory internal checks, not external validation. A run can complete successfully and still report no defensible cluster solution.

## Run Phase 2B methodology refinement

    python -m ml_engine.clustering.run_phase2b --repeats 5 --lca-n-init 10

Phase 2B uses barrier-only features for clustering and keeps socioeconomic, utilization and expenditure variables for profiling. It compares proportions with household presence indicators, K-Means, a redundant mixed-feature K-Prototypes sensitivity, Gower CLARA/PAM, average and complete Gower linkage, FAMD/K-Means, and StepMix binary LCA. LCA fits only the 3,724 households with observed eligible barrier answers; the 2,110 without such opportunity and 8 incomplete-key records remain outside the fitted classes and are not treated as barrier-free.

## Tests

Run unit tests from the project root:

    python -m unittest discover -s tests -v

Phase 2 tests cover geography, full-key matching, eligibility and denominators, missing-value handling, mixed-feature preparation, clustering, metrics, and reproducibility.

## Data handling

Do not commit raw microdata to a public repository. Follow the NSO microdata access conditions. Keep generated data in data/processed, not in data/raw. Never claim a reported “facility too far” answer is an objective distance measurement.

## Phase 4 backend

Phase 4 provides a read-only FastAPI service and SQLite schema for aggregate research results using Python's built-in `sqlite3`. The reference three-class LCA remains provisional: internal PSU-held-out validation is promising, external validation is outstanding, and the classes apply only to the eligible observed-response sample. SQLite does not receive raw NSS rows or household identifiers.

See [backend setup](docs/BACKEND_SETUP.md) for local setup, SQL migrations, explicit aggregate database seeding and API startup. No Docker, SQLAlchemy or external database server is required for local development. The frontend contract is [docs/API_CONTRACT.md](docs/API_CONTRACT.md). OpenAPI is served at `/docs` and ReDoc at `/redoc`.

The API lifespan initializes the SQLite schema and applies pending migrations only; it does not seed research data or load the LCA inference artifact. To populate aggregate results, run the explicit seed command from the project root after installing `requirements.txt` and setting a local `.env`:

    .\.venv\Scripts\python.exe -m backend.app.seed

The seed command requires the local approved research artifacts, including the ignored assignment export used by the aggregate seeding path. In a clean checkout without that export and a local SQLite database, API startup can still succeed and `/api/health` can report that the service is running, while aggregate endpoints have empty or unavailable results. Do not create substitute data or regenerate research artifacts as part of frontend setup.

Start the API separately:

    .\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload

## Frontend development / Manus handoff

- The implemented React/TypeScript/Vite application lives under `frontend/`. From that directory, run `pnpm install --frozen-lockfile`, `pnpm dev`, `pnpm typecheck`, or `pnpm build` as needed. Vite serves local development on port `5173`.
- Start the backend locally and inspect both `docs/API_CONTRACT.md` and `http://127.0.0.1:8000/openapi.json` before changing API calls. The frontend defaults to the local API base `http://127.0.0.1:8000/api`; override it with `VITE_API_BASE_URL` when needed.
- The frontend uses real aggregate endpoints for dashboard, dataset, pipeline, experiment, cluster, evaluation, district and intervention views, with loading, empty, unavailable and error states. It must not substitute fabricated values or demo responses when aggregate research data is unavailable.
- There is **no public prediction/inference endpoint** in the current API. The frontend must not present mock classifications or posterior probabilities as model outputs. A prediction workflow needs a separately approved backend endpoint and contract before it can submit inputs or display results.
- The saved LCA only accepts its five documented binary eligible barrier-response features internally. Do not infer from demographics, turn missing responses into zero, classify excluded households, or expose the household key.
- Report endpoints require `X-API-Key`. Keep that key server-side; never embed it in browser JavaScript or a bundled frontend environment variable. A deployed report experience needs a server-side solution.
- Backend CORS allows the configured local React development origins, including `http://localhost:5173` and `http://127.0.0.1:5173`. Do not broaden CORS arbitrarily; add an exact deployed frontend origin only as an intentional deployment configuration change.

The private repository can be connected to Manus through its GitHub connector after the GitHub repository is created. Grant Manus access only to this repository and ask it to work in `frontend/` while respecting the API and research constraints above.
