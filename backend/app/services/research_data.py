"""Import verified Phase 2B/3 summaries into SQLite; never writes household rows."""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

import numpy as np
import pandas as pd

from backend.app.core.config import PROJECT_ROOT
from backend.app.services.export_reference_model import CLASS_LABELS, export_model

MODEL_KEY = "g45-phase2b-lca-k3-reference-v1"
REPORT_FILES = [
    ("phase3_final", "Phase 3 final research evaluation", "reports/phase3/final_research_evaluation.md", "Decision gate and final research evaluation."),
    ("phase3_holdout", "Phase 3 independent holdout validation", "reports/phase3/holdout_validation_report.md", "Five PSU-held-out validation runs."),
    ("phase3_model_selection", "Phase 3 model selection", "reports/phase3/model_selection_report.md", "One- through five-class LCA comparison and initialization sensitivity."),
    ("phase3_local_independence", "Phase 3 local independence", "reports/phase3/local_independence_report.md", "Bivariate residual diagnostics and indicator sensitivity."),
    ("phase3_kmeans", "Phase 3 K-Means comparison", "reports/phase3/kmeans_lca_comparison.md", "K-Means k=5 versus LCA k=3 cross-check."),
    ("phase3_survey_design", "Phase 3 survey design validation", "reports/phase3/survey_design_validation.md", "NSS sampling design and PSU bootstrap limitations."),
    ("phase3_selection_bias", "Phase 3 selection bias", "reports/phase3/selection_bias_report.md", "Included and excluded cohort comparisons."),
    ("phase3_external_validation", "Phase 3 external validation feasibility", "reports/phase3/external_validation_feasibility.md", "NSS75 comparability and outstanding external validation."),
]


def _json(value) -> str:
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


def _json_rows(path: Path) -> list[dict]:
    frame = pd.read_csv(path)
    output = []
    for record in frame.to_dict(orient="records"):
        clean = {}
        for key, value in record.items():
            if pd.isna(value):
                clean[key] = None
            elif isinstance(value, np.generic):
                clean[key] = value.item()
            else:
                clean[key] = value
        output.append(clean)
    return output


def _upsert(connection: sqlite3.Connection, table: str, values: dict, keys: tuple[str, ...]) -> int:
    """Upsert internal records using placeholders for every value."""
    values = dict(values)
    values.setdefault("updated_at", datetime.now(timezone.utc).isoformat())
    columns = tuple(values)
    placeholders = ",".join("?" for _ in columns)
    conflict = ",".join(keys)
    updates = [column for column in columns if column not in keys]
    update_sql = ",".join(f"{column}=excluded.{column}" for column in updates) or f"{keys[0]}=excluded.{keys[0]}"
    sql = f"INSERT INTO {table} ({','.join(columns)}) VALUES ({placeholders}) ON CONFLICT({conflict}) DO UPDATE SET {update_sql} RETURNING id"
    row = connection.execute(sql, tuple(values[column] for column in columns)).fetchone()
    return int(row[0])


def seed_aggregate_research(connection: sqlite3.Connection, root: Path = PROJECT_ROOT) -> dict[str, int]:
    """Upsert aggregate outputs only; source microdata stays in local research files."""
    root = Path(root)
    artifact = export_model(root)
    dataset_id = _upsert(connection, "datasets", {
        "name": "NSS80 Health rural Maharashtra", "version": "2025.1",
        "survey_name": "Household Social Consumption: Health (NSS 80th Round)",
        "survey_year": "Jan-Dec 2025", "geography": "Rural Maharashtra",
        "record_count": 5842, "eligible_count": 3724, "status": "quality_reviewed",
        "quality_summary": _json({"cohort_n": 5842, "complete_keys": 5834, "incomplete_keys": 8,
            "eligible_clustering_population": 3724, "complete_key_without_eligible_barrier_response": 2110,
            "note": "Household identifiers and microdata are not stored in SQLite."})
    }, ("name", "version"))
    _upsert(connection, "dataset_sources", {
        "dataset_id": dataset_id, "source_key": "mospi_nss80_health",
        "source_name": "MoSPI NSS 80th Round Schedule 25.0: Health", "survey_period": "January-December 2025",
        "source_description": "Government household health survey; source microdata remain in the controlled local research workspace and are not copied to SQLite.",
        "source_uri": "https://microdata.gov.in/NADA/index.php/catalog/290"
    }, ("dataset_id", "source_key"))
    experiment_id = _upsert(connection, "experiments", {
        "experiment_key": "phase2b-stepmix-binary-lca-k3", "name": "Provisional binary LCA reference", "version": "phase2b.1",
        "algorithm": "StepMix binary latent class analysis", "dataset_id": dataset_id,
        "model_version_label": MODEL_KEY, "parameters": _json({"n_classes": 3, "n_init": 10, "max_iter": 2500, "fit": "unweighted"}),
        "class_count": 3, "status": "provisional_internally_validated",
        "last_run_at": datetime.fromtimestamp((root / "reports/phase3/model_selection_results.csv").stat().st_mtime, timezone.utc).isoformat()
    }, ("experiment_key",))
    _upsert(connection, "preprocessing_runs", {
        "run_key": "phase2b-binary-presence-v1", "dataset_id": dataset_id, "experiment_id": experiment_id,
        "config": _json(artifact["preprocessing"]), "input_feature_names": _json(artifact["features"]),
        "missingness_policy": "Only households with one or more observed eligible reason responses are included; missing/ineligible is never zero.",
        "output_metadata": _json({"n": 3724, "feature_count": 5, "no_imputation": True})
    }, ("run_key",))
    artifact_path = root / "artifacts/phase4/reference_lca_k3.json"
    model_id = _upsert(connection, "model_versions", {
        "experiment_id": experiment_id, "model_name": "StepMix NSS80 binary LCA k=3", "version": MODEL_KEY,
        "artifact_path": "artifacts/phase4/reference_lca_k3.json", "artifact_sha256": hashlib.sha256(artifact_path.read_bytes()).hexdigest(),
        "library_versions": _json(artifact["library_versions"]), "is_reference": 1, "status": "provisional_research_reference",
        "metadata_json": _json({"training_n": 3724, "validation_status": "promising_internal_validation_external_validation_outstanding", "reconstruction_check": artifact["reconstruction_check"]})
    }, ("model_name", "version"))

    stats = pd.read_csv(root / "reports/phase3/final_class_statistics.csv")
    prevalence = pd.read_csv(root / "reports/phase3/class_prevalence_with_psu_bootstrap.csv")
    meanings = {1: "Long-wait-predominant reported pattern.", 2: "Diffuse reported multi-reason profile; no single item dominates.", 3: "Quality/doctor-unavailability-predominant reported pattern."}
    profile_ids = {}
    for class_code in range(1, 4):
        subset = stats.loc[(stats["class"] == class_code) & stats.indicator.notna()]
        first = subset.iloc[0]
        probabilities = {str(row.indicator): float(row.model_conditional_response_probability) for row in subset.itertuples()}
        summaries = {"reference_mean_max_posterior": float(first.reference_mean_max_posterior),
                     "observed_assigned_class_response_rates": {str(row.indicator): float(row.observed_conditional_response_probability) for row in subset.itertuples()}}
        profile_id = _upsert(connection, "cluster_profiles", {
            "model_version_id": model_id, "cluster_code": str(class_code), "label": CLASS_LABELS[class_code - 1],
            "sample_household_count": int(first.n), "sample_prevalence": float(first.prevalence),
            "barrier_response_probabilities": _json(probabilities), "feature_summaries": _json(summaries),
            "interpretation": meanings[class_code], "limitations": _json(artifact["limitations"])
        }, ("model_version_id", "cluster_code"))
        profile_ids[class_code] = profile_id
        pr = prevalence.loc[prevalence["class"] == class_code].iloc[0]
        _upsert(connection, "cluster_prevalence", {
            "cluster_profile_id": profile_id, "dataset_id": dataset_id,
            "estimate_scope": "eligible_rural_maharashtra_sample", "unweighted_prevalence": float(pr.prevalence),
            "weighted_prevalence": float(pr.weighted_prevalence), "interval_low": float(pr.ci_2_5),
            "interval_high": float(pr.ci_97_5),
            "uncertainty_note": "Fixed-label stratified PSU bootstrap; class model and assignment uncertainty are not included."
        }, ("cluster_profile_id", "dataset_id", "estimate_scope"))

    grid = pd.read_csv(root / "reports/phase2b/lca_experiment_results.csv")
    grid_row = grid.loc[grid.n_classes.eq(3)].iloc[0]
    hold = pd.read_csv(root / "reports/phase3/holdout_validation_results.csv")
    local = pd.read_csv(root / "reports/phase3/local_independence_bivariate_residuals.csv")
    sig = local.sort_values("p_value").iloc[0]
    metric_rows = [
        ("bic", float(grid_row.bic), "value", "Full 3,724 household Phase 2B reference fit; unweighted likelihood criterion."),
        ("aic", float(grid_row.aic), "value", "Full 3,724 household Phase 2B reference fit; unweighted likelihood criterion."),
        ("relative_entropy", float(grid_row.relative_entropy), "0-1", "Classification separation summary, not external validity."),
        ("holdout_ari_mean", float(hold.ari_to_reference_validation.mean()), "ARI", "Mean across five PSU-held-out validation splits versus the Phase 2B full-sample reference."),
        ("holdout_ari_sd", float(hold.ari_to_reference_validation.std(ddof=0)), "ARI SD", "Population standard deviation across the five validation splits."),
        ("mean_validation_max_posterior", float(hold.mean_max_posterior_validation.mean()), "probability", "Average validation maximum posterior; not a correctness rate."),
        ("local_dependence_bvr_x2", float(sig.bvr_pearson_x2), "chi-square", "Service unavailability and facility too far posterior-weighted residual diagnostic."),
        ("local_dependence_p_value", float(sig.p_value), "p-value", "Unadjusted pairwise diagnostic; see Bonferroni result in local-independence report.")
    ]
    for metric_name, value, unit, interpretation in metric_rows:
        _upsert(connection, "evaluation_metrics", {"model_version_id": model_id, "metric_name": metric_name, "value": value,
            "unit": unit, "split_name": "reference_or_phase3", "interpretation": interpretation,
            "details": _json({"source": "Phase2B/Phase3 saved CSV artifacts"})}, ("model_version_id", "metric_name", "split_name"))
    validation_details = {"split_metrics": _json_rows(root / "reports/phase3/holdout_validation_results.csv"),
        "validation_scope": "internal household sample; repeated stratified PSU holdouts",
        "model_selection_candidates": _json_rows(root / "reports/phase3/model_selection_results.csv"),
        "local_dependence": {"indicator_1": str(sig.indicator_1), "indicator_2": str(sig.indicator_2), "x2": float(sig.bvr_pearson_x2),
            "p_value": float(sig.p_value), "bonferroni_p": float(sig.p_bonferroni)}, "iteration_ceiling_splits": int(hold.hit_max_iter.sum())}
    _upsert(connection, "validation_runs", {"validation_key": "phase3-psu-holdout-k3", "model_version_id": model_id,
        "method": "Repeated approximately 25% PSU-held-out k=3 StepMix validation", "status": "promising_internal_validation",
        "repeat_count": len(hold), "ari_mean": float(hold.ari_to_reference_validation.mean()),
        "ari_sd": float(hold.ari_to_reference_validation.std(ddof=0)),
        "mean_max_posterior": float(hold.mean_max_posterior_validation.mean()),
        "external_validation_status": "outstanding_not_performed", "details": _json(validation_details)}, ("validation_key",))

    household_key = ["rnd", "sch", "fsu", "samp", "sec", "st", "nssreg", "dist", "strm", "sstrm", "subrnd", "sro", "suno", "sd", "sss", "hhd"]
    features = pd.read_csv(root / "data/processed/phase2/clustering_features.csv.gz", low_memory=False)
    assignments = pd.read_csv(root / "artifacts/phase2b/lca_k3_assignments.csv.gz", low_memory=False)
    linked = features[household_key + ["survey_weight"]].merge(assignments[household_key + ["lca_class"]], on=household_key, how="inner", validate="one_to_one")
    linked = linked.loc[linked.st.astype(str).str.zfill(2).eq("27") & linked.sec.astype(str).eq("1")]
    for district_code, group in linked.groupby("dist", dropna=False):
        counts = group.lca_class.value_counts().to_dict()
        weights = pd.to_numeric(group.survey_weight, errors="coerce").fillna(0)
        denominator = weights.sum()
        weighted = {str(code): float(weights[group.lca_class.eq(code)].sum() / denominator) if denominator else 0.0 for code in range(1, 4)}
        _upsert(connection, "district_statistics", {"dataset_id": dataset_id, "model_version_id": model_id, "district_code": str(district_code),
            "sample_household_count": len(group), "class_counts": _json({str(code): int(counts.get(code, 0)) for code in range(1, 4)}),
            "weighted_class_prevalence": _json(weighted), "available_metrics": _json(["sample_household_count", "sample_class_counts", "sample_weighted_class_prevalence"]),
            "unavailable_metrics": _json(["household_to_facility_distance", "travel_time", "facility_capacity", "facility_supply"]),
            "limitations": _json(["Sample is selected on observed eligible care/non-use reason; district values are descriptive only.", "District labels are source codes; names/geocoded access measures were not available."])},
            ("dataset_id", "model_version_id", "district_code"))

    suggestions = [
        (1, "queue_flow_review", "Class 1: long-wait-predominant", {"model_conditional_long_wait_probability": float(stats.loc[(stats["class"] == 1) & stats.indicator.eq("long_wait"), "model_conditional_response_probability"].iloc[0])}, "Review appointment, queue-flow and peak-time scheduling options with local providers.", "The class is characterized by reported long waiting in qualifying non-use episodes; operational design should be co-developed and monitored.", "This is a descriptive planning consideration, not a causal effect estimate."),
        (2, "local_barrier_assessment", "Class 2: diffuse multi-reason profile", {"model_conditional_service_unavailability_probability": float(stats.loc[(stats["class"] == 2) & stats.indicator.eq("service_unavailability"), "model_conditional_response_probability"].iloc[0]), "model_conditional_distance_probability": float(stats.loc[(stats["class"] == 2) & stats.indicator.eq("facility_too_far"), "model_conditional_response_probability"].iloc[0])}, "Use local qualitative assessment and service mapping to identify which access constraints are actionable before selecting a programme response.", "No single reason dominates the diffuse profile; available indicators point to several reported constraints.", "Do not assume all households in this class share one cause or need. No causal intervention evaluation is available."),
        (3, "provider_quality_review", "Class 3: quality/doctor-unavailability-predominant", {"model_conditional_quality_doctor_probability": float(stats.loc[(stats["class"] == 3) & stats.indicator.eq("quality_or_doctor_unavailability"), "model_conditional_response_probability"].iloc[0])}, "Consider a locally governed review of provider availability, clinical coverage and patient-reported experience.", "The reference class is characterized by the reported quality/doctor-unavailability reason.", "This is not evidence that a particular staffing or quality intervention will improve outcomes; the survey did not evaluate causal impact.")
    ]
    for class_code, key, relevant, indicators, suggestion, explanation, limitation in suggestions:
        _upsert(connection, "intervention_profiles", {"cluster_profile_id": profile_ids[class_code], "suggestion_key": key,
            "relevant_barrier_profile": relevant, "supporting_indicators": _json(indicators), "suggested_intervention": suggestion,
            "explanation": explanation, "limitations": _json([limitation]), "evidence_type": "descriptive_planning_consideration"},
            ("cluster_profile_id", "suggestion_key"))
    for key, title, relative_path, description in REPORT_FILES:
        _upsert(connection, "reports", {"report_key": key, "title": title, "phase": "phase3", "artifact_relative_path": relative_path,
            "content_type": "text/markdown", "description": description, "access_level": "api_key"}, ("report_key",))
    _upsert(connection, "processing_jobs", {"run_key": "phase4-aggregate-research-import", "dataset_id": dataset_id,
        "status": "completed", "input_dataset_version": "2025.1", "preprocessing_config": _json({"source": "preserved aggregate Phase 2B/3 artifacts", "record_level_data_copied": False}),
        "execution_history": _json([{"phase": "phase2b", "status": "completed", "result": "provisional three-class StepMix LCA"},
            {"phase": "phase3", "status": "completed", "result": "five PSU-held-out internal validation runs; external validation outstanding"},
            {"phase": "phase4", "status": "completed", "result": "aggregate reference-model export and database seed"}]),
        "output_metadata": _json({"model_version": MODEL_KEY, "eligible_n": 3724, "aggregate_only": True})}, ("run_key",))
    connection.execute("INSERT INTO audit_events(actor,action,resource_type,resource_id,outcome,details) VALUES(?,?,?,?,?,?)",
        ("phase4-seed", "seed_aggregate_research", "research_dataset", "nss80-health-maharashtra-2025-v1", "success", _json({"record_level_rows_written": 0, "model_version": MODEL_KEY})))
    return {"datasets": 1, "experiments": 1, "model_versions": 1, "cluster_profiles": 3, "reports": len(REPORT_FILES), "household_rows_written": 0}
