"""Explicit response contracts for the read-only research API."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class HealthResponse(BaseModel):
    status: str
    database_connected: bool
    application_version: str


class DatasetSourceResponse(ORMModel):
    source_name: str
    survey_period: str
    source_description: str
    source_uri: str | None


class DatasetResponse(ORMModel):
    id: int
    name: str
    version: str
    survey_name: str
    survey_year: str
    geography: str
    record_count: int
    eligible_count: int
    status: str


class DatasetDetailResponse(DatasetResponse):
    quality_summary: dict[str, Any]
    sources: list[DatasetSourceResponse]


class QualityResponse(BaseModel):
    dataset_id: int
    status: str
    summary: dict[str, Any]


class PipelineRunResponse(ORMModel):
    id: int
    run_key: str
    status: str
    input_dataset_version: str
    preprocessing_config: dict[str, Any]
    execution_history: list[dict[str, Any]]
    output_metadata: dict[str, Any]
    created_at: datetime
    finished_at: datetime | None


class ExperimentResponse(ORMModel):
    id: int
    experiment_key: str
    name: str
    version: str
    algorithm: str
    model_version_label: str
    dataset_id: int
    dataset_version: str | None = None
    parameters: dict[str, Any]
    class_count: int
    status: str
    last_run_at: datetime | None
    evaluation_information: dict[str, Any] = {}


class ClusterResponse(BaseModel):
    id: int
    cluster_code: str
    label: str
    sample_household_count: int
    sample_prevalence: float
    weighted_prevalence: float | None
    barrier_response_probabilities: dict[str, float]
    interpretation: str
    limitations: list[str]
    model_status: str


class ClusterDetailResponse(ClusterResponse):
    feature_summaries: dict[str, Any]


class EvaluationMetricResponse(ORMModel):
    metric_name: str
    value: float | None
    unit: str
    split_name: str
    interpretation: str
    details: dict[str, Any]


class EvaluationResponse(BaseModel):
    model_version: str | None
    model_status: str
    metrics: list[EvaluationMetricResponse]
    local_dependence: list[dict[str, Any]]
    convergence: dict[str, Any]
    external_validation_status: str


class StabilityResponse(BaseModel):
    model_version: str | None
    method: str
    repeats: int
    ari_mean: float | None
    ari_sd: float | None
    mean_max_posterior: float | None
    split_metrics: list[dict[str, Any]]
    limitations: list[str]


class ModelSelectionResponse(BaseModel):
    selected_reference_classes: int
    criterion_context: str
    candidates: list[dict[str, Any]]
    interpretation: str


class DistrictResponse(BaseModel):
    district_code: str
    sample_household_count: int
    class_counts: dict[str, int]
    weighted_class_prevalence: dict[str, float]
    available_metrics: list[str]
    unavailable_metrics: list[str]
    limitations: list[str]


class InterventionResponse(BaseModel):
    id: int
    cluster_id: int
    relevant_barrier_profile: str
    supporting_indicators: dict[str, Any]
    suggested_intervention: str
    explanation: str
    limitations: list[str]
    evidence_type: str


class ReportResponse(ORMModel):
    id: int
    report_key: str
    title: str
    phase: str
    content_type: str
    description: str


class ReportDetailResponse(ReportResponse):
    content: str


class DashboardResponse(BaseModel):
    survey_name: str
    analytical_cohort_size: int
    eligible_clustering_population: int
    provisional_class_count: int
    unweighted_cluster_counts: dict[str, int]
    weighted_prevalence: dict[str, float]
    model_validation_status: str
    external_validation_status: str
    last_experiment_date: datetime | None
    interpretation_notice: str
