PRAGMA foreign_keys = ON;

CREATE TABLE datasets (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    version TEXT NOT NULL,
    survey_name TEXT NOT NULL,
    survey_year TEXT NOT NULL,
    geography TEXT NOT NULL,
    record_count INTEGER NOT NULL CHECK(record_count >= 0),
    eligible_count INTEGER NOT NULL CHECK(eligible_count >= 0),
    status TEXT NOT NULL DEFAULT 'quality_reviewed',
    quality_summary TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    UNIQUE(name, version)
);

CREATE TABLE dataset_sources (
    id INTEGER PRIMARY KEY,
    dataset_id INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    source_key TEXT NOT NULL,
    source_name TEXT NOT NULL,
    survey_period TEXT NOT NULL,
    source_description TEXT NOT NULL,
    source_uri TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    UNIQUE(dataset_id, source_key)
);

CREATE TABLE processing_jobs (
    id INTEGER PRIMARY KEY,
    run_key TEXT NOT NULL UNIQUE,
    dataset_id INTEGER NOT NULL REFERENCES datasets(id) ON DELETE RESTRICT,
    status TEXT NOT NULL,
    input_dataset_version TEXT NOT NULL,
    preprocessing_config TEXT NOT NULL DEFAULT '{}',
    execution_history TEXT NOT NULL DEFAULT '[]',
    output_metadata TEXT NOT NULL DEFAULT '{}',
    started_at TEXT,
    finished_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE experiments (
    id INTEGER PRIMARY KEY,
    experiment_key TEXT NOT NULL UNIQUE,
    name TEXT NOT NULL,
    version TEXT NOT NULL,
    algorithm TEXT NOT NULL,
    dataset_id INTEGER NOT NULL REFERENCES datasets(id) ON DELETE RESTRICT,
    model_version_label TEXT NOT NULL,
    parameters TEXT NOT NULL DEFAULT '{}',
    class_count INTEGER NOT NULL CHECK(class_count > 0),
    status TEXT NOT NULL,
    last_run_at TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    UNIQUE(name, version)
);

CREATE TABLE preprocessing_runs (
    id INTEGER PRIMARY KEY,
    run_key TEXT NOT NULL UNIQUE,
    dataset_id INTEGER NOT NULL REFERENCES datasets(id) ON DELETE RESTRICT,
    experiment_id INTEGER NOT NULL REFERENCES experiments(id) ON DELETE CASCADE,
    config TEXT NOT NULL,
    input_feature_names TEXT NOT NULL,
    missingness_policy TEXT NOT NULL,
    output_metadata TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE model_versions (
    id INTEGER PRIMARY KEY,
    experiment_id INTEGER NOT NULL REFERENCES experiments(id) ON DELETE RESTRICT,
    model_name TEXT NOT NULL,
    version TEXT NOT NULL,
    artifact_path TEXT NOT NULL,
    artifact_sha256 TEXT NOT NULL,
    library_versions TEXT NOT NULL DEFAULT '{}',
    is_reference INTEGER NOT NULL DEFAULT 0 CHECK(is_reference IN (0,1)),
    status TEXT NOT NULL,
    metadata_json TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    UNIQUE(model_name, version)
);

CREATE TABLE cluster_profiles (
    id INTEGER PRIMARY KEY,
    model_version_id INTEGER NOT NULL REFERENCES model_versions(id) ON DELETE CASCADE,
    cluster_code TEXT NOT NULL,
    label TEXT NOT NULL,
    sample_household_count INTEGER NOT NULL CHECK(sample_household_count >= 0),
    sample_prevalence REAL NOT NULL,
    barrier_response_probabilities TEXT NOT NULL,
    feature_summaries TEXT NOT NULL DEFAULT '{}',
    interpretation TEXT NOT NULL,
    limitations TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    UNIQUE(model_version_id, cluster_code)
);

CREATE TABLE cluster_prevalence (
    id INTEGER PRIMARY KEY,
    cluster_profile_id INTEGER NOT NULL REFERENCES cluster_profiles(id) ON DELETE CASCADE,
    dataset_id INTEGER NOT NULL REFERENCES datasets(id) ON DELETE RESTRICT,
    estimate_scope TEXT NOT NULL,
    unweighted_prevalence REAL NOT NULL,
    weighted_prevalence REAL,
    interval_low REAL,
    interval_high REAL,
    uncertainty_note TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    UNIQUE(cluster_profile_id, dataset_id, estimate_scope)
);

CREATE TABLE evaluation_metrics (
    id INTEGER PRIMARY KEY,
    model_version_id INTEGER NOT NULL REFERENCES model_versions(id) ON DELETE CASCADE,
    metric_name TEXT NOT NULL,
    value REAL,
    unit TEXT NOT NULL,
    split_name TEXT NOT NULL,
    interpretation TEXT NOT NULL,
    details TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    UNIQUE(model_version_id, metric_name, split_name)
);

CREATE TABLE validation_runs (
    id INTEGER PRIMARY KEY,
    validation_key TEXT NOT NULL UNIQUE,
    model_version_id INTEGER NOT NULL REFERENCES model_versions(id) ON DELETE CASCADE,
    method TEXT NOT NULL,
    status TEXT NOT NULL,
    repeat_count INTEGER NOT NULL CHECK(repeat_count >= 0),
    ari_mean REAL,
    ari_sd REAL,
    mean_max_posterior REAL,
    external_validation_status TEXT NOT NULL,
    details TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE district_statistics (
    id INTEGER PRIMARY KEY,
    dataset_id INTEGER NOT NULL REFERENCES datasets(id) ON DELETE CASCADE,
    model_version_id INTEGER NOT NULL REFERENCES model_versions(id) ON DELETE CASCADE,
    district_code TEXT NOT NULL,
    sample_household_count INTEGER NOT NULL CHECK(sample_household_count >= 0),
    class_counts TEXT NOT NULL,
    weighted_class_prevalence TEXT NOT NULL,
    available_metrics TEXT NOT NULL DEFAULT '[]',
    unavailable_metrics TEXT NOT NULL DEFAULT '[]',
    limitations TEXT NOT NULL DEFAULT '[]',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    UNIQUE(dataset_id, model_version_id, district_code)
);

CREATE TABLE intervention_profiles (
    id INTEGER PRIMARY KEY,
    cluster_profile_id INTEGER NOT NULL REFERENCES cluster_profiles(id) ON DELETE CASCADE,
    suggestion_key TEXT NOT NULL,
    relevant_barrier_profile TEXT NOT NULL,
    supporting_indicators TEXT NOT NULL,
    suggested_intervention TEXT NOT NULL,
    explanation TEXT NOT NULL,
    limitations TEXT NOT NULL,
    evidence_type TEXT NOT NULL DEFAULT 'descriptive_planning_consideration',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    UNIQUE(cluster_profile_id, suggestion_key)
);

CREATE TABLE reports (
    id INTEGER PRIMARY KEY,
    report_key TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    phase TEXT NOT NULL,
    artifact_relative_path TEXT NOT NULL,
    content_type TEXT NOT NULL DEFAULT 'text/markdown',
    description TEXT NOT NULL,
    access_level TEXT NOT NULL DEFAULT 'api_key',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE TABLE audit_events (
    id INTEGER PRIMARY KEY,
    actor TEXT NOT NULL,
    action TEXT NOT NULL,
    resource_type TEXT NOT NULL,
    resource_id TEXT,
    outcome TEXT NOT NULL,
    details TEXT NOT NULL DEFAULT '{}',
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ','now'))
);

CREATE INDEX ix_dataset_sources_dataset ON dataset_sources(dataset_id);
CREATE INDEX ix_processing_jobs_dataset ON processing_jobs(dataset_id);
CREATE INDEX ix_processing_job_dataset_created ON processing_jobs(dataset_id, created_at);
CREATE INDEX ix_experiments_dataset ON experiments(dataset_id);
CREATE INDEX ix_preprocessing_dataset_experiment ON preprocessing_runs(dataset_id, experiment_id);
CREATE INDEX ix_preprocessing_experiment ON preprocessing_runs(experiment_id);
CREATE INDEX ix_model_versions_experiment ON model_versions(experiment_id);
CREATE INDEX ix_model_versions_reference ON model_versions(is_reference);
CREATE INDEX ix_cluster_profiles_model ON cluster_profiles(model_version_id);
CREATE INDEX ix_cluster_prevalence_profile ON cluster_prevalence(cluster_profile_id);
CREATE INDEX ix_cluster_prevalence_dataset ON cluster_prevalence(dataset_id);
CREATE INDEX ix_evaluation_metrics_model ON evaluation_metrics(model_version_id);
CREATE INDEX ix_validation_runs_model ON validation_runs(model_version_id);
CREATE INDEX ix_district_statistics_dataset ON district_statistics(dataset_id);
CREATE INDEX ix_district_statistics_model ON district_statistics(model_version_id);
CREATE INDEX ix_district_statistics_code ON district_statistics(district_code);
CREATE INDEX ix_intervention_profiles_cluster ON intervention_profiles(cluster_profile_id);
CREATE INDEX ix_audit_events_action ON audit_events(action);
