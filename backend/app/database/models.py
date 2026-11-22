"""Aggregate-only SQLAlchemy schema. No household-level identifiers are stored."""
from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, CheckConstraint, DateTime, Float, ForeignKey, Index, Integer, JSON, String, Text, UniqueConstraint, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)


class Dataset(Base, TimestampMixin):
    __tablename__ = "datasets"
    __table_args__ = (UniqueConstraint("name", "version", name="uq_dataset_name_version"), CheckConstraint("record_count >= 0", name="ck_dataset_record_count_nonnegative"))
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    version: Mapped[str] = mapped_column(String(80), nullable=False)
    survey_name: Mapped[str] = mapped_column(String(240), nullable=False)
    survey_year: Mapped[str] = mapped_column(String(80), nullable=False)
    geography: Mapped[str] = mapped_column(String(180), nullable=False)
    record_count: Mapped[int] = mapped_column(Integer, nullable=False)
    eligible_count: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False, default="quality_reviewed")
    quality_summary: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    sources: Mapped[list["DatasetSource"]] = relationship(back_populates="dataset", cascade="all, delete-orphan")


class DatasetSource(Base, TimestampMixin):
    __tablename__ = "dataset_sources"
    __table_args__ = (UniqueConstraint("dataset_id", "source_key", name="uq_dataset_source_key"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    dataset_id: Mapped[int] = mapped_column(ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True)
    source_key: Mapped[str] = mapped_column(String(100), nullable=False)
    source_name: Mapped[str] = mapped_column(String(240), nullable=False)
    survey_period: Mapped[str] = mapped_column(String(100), nullable=False)
    source_description: Mapped[str] = mapped_column(Text, nullable=False)
    source_uri: Mapped[str | None] = mapped_column(String(500))
    dataset: Mapped[Dataset] = relationship(back_populates="sources")


class ProcessingJob(Base, TimestampMixin):
    __tablename__ = "processing_jobs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    run_key: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    dataset_id: Mapped[int] = mapped_column(ForeignKey("datasets.id", ondelete="RESTRICT"), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(40), nullable=False)
    input_dataset_version: Mapped[str] = mapped_column(String(80), nullable=False)
    preprocessing_config: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    execution_history: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    output_metadata: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Experiment(Base, TimestampMixin):
    __tablename__ = "experiments"
    __table_args__ = (
        UniqueConstraint("name", "version", name="uq_experiment_name_version"),
        UniqueConstraint("experiment_key", name="uq_experiment_key"),
        CheckConstraint("class_count > 0", name="ck_experiment_class_count_positive"),
    )
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    experiment_key: Mapped[str] = mapped_column(String(120), nullable=False)
    name: Mapped[str] = mapped_column(String(180), nullable=False)
    version: Mapped[str] = mapped_column(String(80), nullable=False)
    algorithm: Mapped[str] = mapped_column(String(100), nullable=False)
    dataset_id: Mapped[int] = mapped_column(ForeignKey("datasets.id", ondelete="RESTRICT"), nullable=False, index=True)
    model_version_label: Mapped[str] = mapped_column(String(120), nullable=False)
    parameters: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    class_count: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(40), nullable=False)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class PreprocessingRun(Base, TimestampMixin):
    __tablename__ = "preprocessing_runs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    run_key: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    dataset_id: Mapped[int] = mapped_column(ForeignKey("datasets.id", ondelete="RESTRICT"), nullable=False, index=True)
    experiment_id: Mapped[int] = mapped_column(ForeignKey("experiments.id", ondelete="CASCADE"), nullable=False, index=True)
    config: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    input_feature_names: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    missingness_policy: Mapped[str] = mapped_column(Text, nullable=False)
    output_metadata: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)


class ModelVersion(Base, TimestampMixin):
    __tablename__ = "model_versions"
    __table_args__ = (UniqueConstraint("model_name", "version", name="uq_model_name_version"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    experiment_id: Mapped[int] = mapped_column(ForeignKey("experiments.id", ondelete="RESTRICT"), nullable=False, index=True)
    model_name: Mapped[str] = mapped_column(String(160), nullable=False)
    version: Mapped[str] = mapped_column(String(100), nullable=False)
    artifact_path: Mapped[str] = mapped_column(String(300), nullable=False)
    artifact_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    library_versions: Mapped[dict[str, str]] = mapped_column(JSON, nullable=False, default=dict)
    is_reference: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False, index=True)
    status: Mapped[str] = mapped_column(String(40), nullable=False)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)


class ClusterProfile(Base, TimestampMixin):
    __tablename__ = "cluster_profiles"
    __table_args__ = (UniqueConstraint("model_version_id", "cluster_code", name="uq_model_cluster_code"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    model_version_id: Mapped[int] = mapped_column(ForeignKey("model_versions.id", ondelete="CASCADE"), nullable=False, index=True)
    cluster_code: Mapped[str] = mapped_column(String(40), nullable=False)
    label: Mapped[str] = mapped_column(String(180), nullable=False)
    sample_household_count: Mapped[int] = mapped_column(Integer, nullable=False)
    sample_prevalence: Mapped[float] = mapped_column(Float, nullable=False)
    barrier_response_probabilities: Mapped[dict[str, float]] = mapped_column(JSON, nullable=False)
    feature_summaries: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    interpretation: Mapped[str] = mapped_column(Text, nullable=False)
    limitations: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    model_version: Mapped[ModelVersion] = relationship()
    prevalence: Mapped[list["ClusterPrevalence"]] = relationship(back_populates="cluster_profile", cascade="all, delete-orphan")


class ClusterPrevalence(Base, TimestampMixin):
    __tablename__ = "cluster_prevalence"
    __table_args__ = (UniqueConstraint("cluster_profile_id", "dataset_id", "estimate_scope", name="uq_cluster_prevalence_scope"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cluster_profile_id: Mapped[int] = mapped_column(ForeignKey("cluster_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    dataset_id: Mapped[int] = mapped_column(ForeignKey("datasets.id", ondelete="RESTRICT"), nullable=False, index=True)
    estimate_scope: Mapped[str] = mapped_column(String(120), nullable=False)
    unweighted_prevalence: Mapped[float] = mapped_column(Float, nullable=False)
    weighted_prevalence: Mapped[float | None] = mapped_column(Float)
    interval_low: Mapped[float | None] = mapped_column(Float)
    interval_high: Mapped[float | None] = mapped_column(Float)
    uncertainty_note: Mapped[str] = mapped_column(Text, nullable=False)
    cluster_profile: Mapped[ClusterProfile] = relationship(back_populates="prevalence")


class EvaluationMetric(Base, TimestampMixin):
    __tablename__ = "evaluation_metrics"
    __table_args__ = (UniqueConstraint("model_version_id", "metric_name", "split_name", name="uq_model_metric_split"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    model_version_id: Mapped[int] = mapped_column(ForeignKey("model_versions.id", ondelete="CASCADE"), nullable=False, index=True)
    metric_name: Mapped[str] = mapped_column(String(120), nullable=False)
    value: Mapped[float | None] = mapped_column(Float)
    unit: Mapped[str] = mapped_column(String(60), nullable=False)
    split_name: Mapped[str] = mapped_column(String(120), nullable=False)
    interpretation: Mapped[str] = mapped_column(Text, nullable=False)
    details: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)


class ValidationRun(Base, TimestampMixin):
    __tablename__ = "validation_runs"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    validation_key: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    model_version_id: Mapped[int] = mapped_column(ForeignKey("model_versions.id", ondelete="CASCADE"), nullable=False, index=True)
    method: Mapped[str] = mapped_column(String(160), nullable=False)
    status: Mapped[str] = mapped_column(String(60), nullable=False)
    repeat_count: Mapped[int] = mapped_column(Integer, nullable=False)
    ari_mean: Mapped[float | None] = mapped_column(Float)
    ari_sd: Mapped[float | None] = mapped_column(Float)
    mean_max_posterior: Mapped[float | None] = mapped_column(Float)
    external_validation_status: Mapped[str] = mapped_column(String(100), nullable=False)
    details: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)


class DistrictStatistic(Base, TimestampMixin):
    __tablename__ = "district_statistics"
    __table_args__ = (UniqueConstraint("dataset_id", "model_version_id", "district_code", name="uq_district_dataset_model"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    dataset_id: Mapped[int] = mapped_column(ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False, index=True)
    model_version_id: Mapped[int] = mapped_column(ForeignKey("model_versions.id", ondelete="CASCADE"), nullable=False, index=True)
    district_code: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    sample_household_count: Mapped[int] = mapped_column(Integer, nullable=False)
    class_counts: Mapped[dict[str, int]] = mapped_column(JSON, nullable=False)
    weighted_class_prevalence: Mapped[dict[str, float]] = mapped_column(JSON, nullable=False)
    available_metrics: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    unavailable_metrics: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    limitations: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)


class InterventionProfile(Base, TimestampMixin):
    __tablename__ = "intervention_profiles"
    __table_args__ = (UniqueConstraint("cluster_profile_id", "suggestion_key", name="uq_cluster_suggestion"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    cluster_profile_id: Mapped[int] = mapped_column(ForeignKey("cluster_profiles.id", ondelete="CASCADE"), nullable=False, index=True)
    suggestion_key: Mapped[str] = mapped_column(String(100), nullable=False)
    relevant_barrier_profile: Mapped[str] = mapped_column(String(180), nullable=False)
    supporting_indicators: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    suggested_intervention: Mapped[str] = mapped_column(Text, nullable=False)
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    limitations: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    evidence_type: Mapped[str] = mapped_column(String(80), nullable=False, default="descriptive_planning_consideration")


class Report(Base, TimestampMixin):
    __tablename__ = "reports"
    __table_args__ = (UniqueConstraint("report_key", name="uq_report_key"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    report_key: Mapped[str] = mapped_column(String(120), nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    phase: Mapped[str] = mapped_column(String(40), nullable=False)
    artifact_relative_path: Mapped[str] = mapped_column(String(300), nullable=False)
    content_type: Mapped[str] = mapped_column(String(80), nullable=False, default="text/markdown")
    description: Mapped[str] = mapped_column(Text, nullable=False)
    access_level: Mapped[str] = mapped_column(String(40), nullable=False, default="api_key")


class AuditEvent(Base, TimestampMixin):
    __tablename__ = "audit_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    actor: Mapped[str] = mapped_column(String(120), nullable=False)
    action: Mapped[str] = mapped_column(String(120), nullable=False, index=True)
    resource_type: Mapped[str] = mapped_column(String(120), nullable=False)
    resource_id: Mapped[str | None] = mapped_column(String(120))
    outcome: Mapped[str] = mapped_column(String(40), nullable=False)
    details: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)


Index("ix_processing_job_dataset_created", ProcessingJob.dataset_id, ProcessingJob.created_at)
Index("ix_preprocessing_dataset_experiment", PreprocessingRun.dataset_id, PreprocessingRun.experiment_id)
