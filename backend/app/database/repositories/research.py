"""Parameterized read repository for aggregate SQLite research records."""
from __future__ import annotations

import json
import sqlite3
from typing import Any


class Record(dict):
    """Mapping with attribute access to preserve existing route response code."""
    def __getattr__(self, name: str) -> Any:
        try:
            return self[name]
        except KeyError as exc:
            raise AttributeError(name) from exc


JSON_COLUMNS = {
    "quality_summary", "preprocessing_config", "execution_history", "output_metadata", "parameters",
    "config", "input_feature_names", "metadata_json", "library_versions", "barrier_response_probabilities",
    "feature_summaries", "limitations", "details", "class_counts", "weighted_class_prevalence",
    "supporting_indicators", "available_metrics", "unavailable_metrics",
}


def _record(row: sqlite3.Row | None) -> Record | None:
    if row is None:
        return None
    result = Record(dict(row))
    for key in JSON_COLUMNS.intersection(result):
        value = result[key]
        if isinstance(value, str):
            result[key] = json.loads(value)
    if "is_reference" in result:
        result["is_reference"] = bool(result["is_reference"])
    return result


class ResearchRepository:
    def __init__(self, connection: sqlite3.Connection):
        self.connection = connection

    def _all(self, sql: str, parameters: tuple = ()) -> list[Record]:
        return [item for row in self.connection.execute(sql, parameters) if (item := _record(row)) is not None]

    def _one(self, sql: str, parameters: tuple = ()) -> Record | None:
        return _record(self.connection.execute(sql, parameters).fetchone())

    def dataset_list(self):
        return self._all("SELECT * FROM datasets ORDER BY id")

    def dataset(self, dataset_id: int):
        item = self._one("SELECT * FROM datasets WHERE id = ?", (dataset_id,))
        if item is not None:
            item["sources"] = self._all("SELECT * FROM dataset_sources WHERE dataset_id = ? ORDER BY id", (dataset_id,))
        return item

    def pipeline_runs(self):
        return self._all("SELECT * FROM processing_jobs ORDER BY created_at DESC")

    def pipeline_run(self, run_id: int):
        return self._one("SELECT * FROM processing_jobs WHERE id = ?", (run_id,))

    def experiments(self):
        return self._all("SELECT * FROM experiments ORDER BY id")

    def experiment(self, experiment_id: int):
        return self._one("SELECT * FROM experiments WHERE id = ?", (experiment_id,))

    def reference_model(self):
        return self._one("SELECT * FROM model_versions WHERE is_reference = 1 ORDER BY id DESC LIMIT 1")

    def model_by_id(self, model_version_id: int):
        return self._one("SELECT * FROM model_versions WHERE id = ?", (model_version_id,))

    def _prevalence(self, cluster_id: int):
        return self._all("SELECT * FROM cluster_prevalence WHERE cluster_profile_id = ? ORDER BY id", (cluster_id,))

    def cluster_profiles(self, model_version_id: int | None = None):
        if model_version_id is not None:
            rows = self._all("SELECT * FROM cluster_profiles WHERE model_version_id = ? ORDER BY cluster_code", (model_version_id,))
        else:
            rows = self._all("SELECT cp.* FROM cluster_profiles cp JOIN model_versions mv ON mv.id=cp.model_version_id WHERE mv.is_reference=1 ORDER BY cp.cluster_code")
        for row in rows:
            row["prevalence"] = self._prevalence(row.id)
            row["model_version"] = self.model_by_id(row.model_version_id)
        return rows

    def cluster_profile(self, cluster_id: int):
        row = self._one("SELECT * FROM cluster_profiles WHERE id = ?", (cluster_id,))
        if row is not None:
            row["prevalence"] = self._prevalence(row.id)
            row["model_version"] = self.model_by_id(row.model_version_id)
        return row

    def cluster_prevalence(self, profile: Record, dataset_id: int | None = None):
        rows = profile.get("prevalence") or self._prevalence(profile.id)
        if dataset_id is not None:
            rows = [item for item in rows if item.dataset_id == dataset_id]
        return rows[0] if rows else None

    def evaluation_metrics(self, model_version_id: int):
        return self._all("SELECT * FROM evaluation_metrics WHERE model_version_id = ? ORDER BY id", (model_version_id,))

    def validation_run(self, model_version_id: int):
        return self._one("SELECT * FROM validation_runs WHERE model_version_id = ? ORDER BY id DESC LIMIT 1", (model_version_id,))

    def districts(self):
        return self._all("SELECT * FROM district_statistics ORDER BY district_code")

    def district(self, district_code: str):
        return self._one("SELECT * FROM district_statistics WHERE district_code = ? ORDER BY id LIMIT 1", (district_code,))

    def interventions(self, cluster_id: int | None = None):
        if cluster_id is None:
            return self._all("SELECT * FROM intervention_profiles ORDER BY id")
        return self._all("SELECT * FROM intervention_profiles WHERE cluster_profile_id = ? ORDER BY id", (cluster_id,))

    def intervention(self, intervention_id: int):
        return self._one("SELECT * FROM intervention_profiles WHERE id = ?", (intervention_id,))

    def reports(self):
        return self._all("SELECT * FROM reports ORDER BY phase, title")

    def report(self, report_id: int):
        return self._one("SELECT * FROM reports WHERE id = ?", (report_id,))
