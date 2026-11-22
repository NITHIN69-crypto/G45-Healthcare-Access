# G45 Backend API Contract (Phase 4)

Base URL: `http://localhost:8000/api`. OpenAPI: `/docs`; ReDoc: `/redoc`. The API is read-only for analytics; all responses are aggregate and exclude the 16-field household key. Report routes require `X-API-Key`.

## Research status and example responses

All cluster labels are provisional research descriptions for the 3,724 rural Maharashtra households with complete keys and an observed eligible reason response. They are not universal population categories and do not apply to the 2,110 complete-key households without an eligible observed response or the 8 incomplete-key households. External validation has not been performed.

### Health

`GET /api/health` — no parameters.

```json
{"status":"ok","database_connected":true,"application_version":"0.1.0"}
```

`200` returns `degraded` and `database_connected:false` when the local SQLite database cannot be opened; it still confirms the API process is running.

### Dashboard summary

`GET /api/dashboard/summary` — no parameters.

```json
{
  "survey_name":"Household Social Consumption: Health (NSS 80th Round)",
  "analytical_cohort_size":5842,
  "eligible_clustering_population":3724,
  "provisional_class_count":3,
  "unweighted_cluster_counts":{"1":427,"2":2105,"3":1192},
  "weighted_prevalence":{"1":0.130152,"2":0.575016,"3":0.294832},
  "model_validation_status":"provisional_research_reference",
  "external_validation_status":"outstanding_not_performed",
  "last_experiment_date":"2026-11-22T14:31:11.983384+00:00",
  "interpretation_notice":"Provisional research patterns for the eligible observed-response sample only; not universally validated categories and not applicable to excluded households."
}
```

### Datasets

- `GET /api/datasets`
- `GET /api/datasets/{dataset_id}`
- `GET /api/datasets/{dataset_id}/quality`

Dataset detail returns source name, NSS survey period and source link, source record count, eligible analysis count, and aggregate quality metadata. It does not return local file paths or data rows. Example quality response:

```json
{"dataset_id":1,"status":"quality_reviewed","summary":{"cohort_n":5842,"complete_keys":5834,"incomplete_keys":8,"eligible_clustering_population":3724,"complete_key_without_eligible_barrier_response":2110}}
```

### Pipeline and experiments

- `GET /api/pipeline/runs`
- `GET /api/pipeline/runs/{run_id}`
- `GET /api/experiments`
- `GET /api/experiments/{experiment_id}`

Responses include dataset/model version, algorithm, parameters, status, execution history, and aggregate evaluation metadata. No endpoint starts training or modifies research artifacts.

### Clusters

- `GET /api/clusters`
- `GET /api/clusters/{cluster_id}`
- `GET /api/clusters/{cluster_id}/profile`

`cluster_id` is the database profile record ID; `cluster_code` is the stable model class code `1`, `2`, or `3`. Probabilities are fitted LCA item-response probabilities; `feature_summaries` separately describes empirical rates for assigned households.

```json
{
  "id":1,"cluster_code":"1","label":"Long-wait-predominant reported pattern",
  "sample_household_count":427,"sample_prevalence":0.114662,"weighted_prevalence":0.130152,
  "barrier_response_probabilities":{"service_unavailability":0.000000000000001,"quality_or_doctor_unavailability":0.070058,"facility_too_far":0.023012,"long_wait":0.999999999790,"financial_constraint":0.000324},
  "interpretation":"Long-wait-predominant reported pattern.","limitations":["External validation outstanding."],"model_status":"provisional_research_reference"
}
```

### Evaluation

- `GET /api/evaluation`
- `GET /api/evaluation/stability`
- `GET /api/evaluation/model-selection`
- `GET /api/evaluation/validation`

The reference results report holdout ARI mean `0.965566`, SD `0.024`, mean validation maximum posterior `0.936`, BIC/AIC/relative entropy, local dependence and convergence. ARI is recovery relative to the saved full-sample reference; maximum posterior is certainty, not accuracy. The service-unavailability/facility-too-far residual remains significant. External validation is explicitly `outstanding_not_performed`.

### Districts

- `GET /api/districts`
- `GET /api/districts/{district_id}`
- `GET /api/districts/{district_id}/summary`

`district_id` is the NSS source district code, not a geocoded facility region. Results are descriptive sample counts and weighted class shares. Household-to-facility distance, travel time, facility capacity and supply are unavailable and reported as such.

### Interventions

- `GET /api/interventions`
- `GET /api/interventions/{intervention_id}`

Each response provides a class profile, observed indicators, programme-planning consideration, explanation, and limitation. Suggestions are not proven causal interventions.

### Reports

- `GET /api/reports`
- `GET /api/reports/{report_id}`

Both require header `X-API-Key: <G45_API_KEY>`. Report IDs resolve only to seeded Markdown files under `reports/phase3`; absolute paths, traversal, raw survey files, and arbitrary server paths are rejected. Successful report reads create an audit event.

## Errors

- `401`: report API key missing or invalid.
- `403`: seeded report path is outside the allowlist.
- `404`: dataset, model result, cluster, district or report does not exist.
- `503`: database is not configured or unavailable.
- `422`: invalid path/query value or request schema.

No upload or record-level prediction route exists in Phase 4. If one is added later, it must reject missing/ineligible features and require a new privacy and authorization review.
