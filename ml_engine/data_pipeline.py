"""Phase 1 NSS 80th Round ingestion, validation, linkage and feature pipeline."""
from __future__ import annotations

import argparse
import hashlib
import json
import logging
import platform
import sys
import tomllib
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

import pandas as pd

LOGGER = logging.getLogger("g45.phase1")
HOUSEHOLD_KEY = [
    "rnd", "sch", "fsu", "samp", "sec", "st", "nssreg", "dist", "strm",
    "sstrm", "subrnd", "sro", "suno", "sd", "sss", "hhd",
]
LEVELS = {
    1: {"grain": "household", "ids": []},
    2: {"grain": "person", "ids": ["b3c1"]},
    3: {"grain": "deceased_person", "ids": ["b4c1"]},
    4: {"grain": "hospitalisation_episode", "ids": ["b6i1"]},
    5: {"grain": "ailment_spell", "ids": ["b8i1"]},
    6: {"grain": "vaccination_event", "ids": ["b10i1"]},
    7: {"grain": "pregnancy_event", "ids": ["b11c1", "b11c3"]},
}
STATE_CODES = {f"{n:02d}" for n in list(range(1, 26)) + list(range(27, 38))}
VALID_CODES = {
    1: {"sec": {"1", "2"}, "st": STATE_CODES},
    3: {"b3c17": {f"{n:02d}" for n in [1, 2, 3, 4, 5, 6, 7, 10, 19]}},
    4: {
        "b4c8": {"1", "2", "3", "4", "5", "6", "7", "9"},
        "b6i7": {"1", "2", "3"},
        "b6i8": {"1", "2", "3", "4", "5", "6", "9"},
        "b7i18": {"1", "2", "3", "4", "5"},
    },
    5: {
        "b8i12": {"1", "2", "3", "4", "5"},
        "b8i13": {"1", "2", "3", "4", "5", "6", "9"},
        "b8i14": {"1", "2", "3", "4", "5", "9"},
        "b9i22": {"1", "2", "3", "4", "5"},
    },
}
NUMERIC_FIELDS = {
    1: ["mult", "hhsz", "umce", "b5i6", "b5i7", "b5i8", "b5i9", "b5i10", "b5i11"],
    4: ["b7i13", "b7i15", "b7i16"],
    5: ["b9i17", "b9i19", "b9i20"],
}
REASON_SPECS = {
    "hospital_public_nonuse": (4, "b6i8", {
        "1": "services_unavailable", "2": "quality_or_doctor_unavailable", "3": "facility_too_far",
        "4": "long_wait", "5": "financial_constraint", "6": "trusted_provider_preference", "9": "other",
    }),
    "ailment_public_source_nonuse": (5, "b8i13", {
        "1": "services_unavailable", "2": "quality_unsatisfactory", "3": "facility_too_far",
        "4": "long_wait", "5": "financial_constraint", "6": "trusted_provider_preference", "9": "other",
    }),
    "ailment_no_advice": (5, "b8i14", {
        "1": "no_nearby_facility", "2": "facility_too_expensive", "3": "time_constraint",
        "4": "not_serious_enough", "5": "familial_or_religious_belief", "9": "other",
    }),
    "deceased_no_hospitalisation": (3, "b4c8", {
        "1": "care_unsatisfactory", "2": "doctor_unavailable", "3": "not_serious_enough",
        "4": "financial_constraint", "5": "transportation_problem", "6": "declined_hospitalisation",
        "7": "died_before_transport", "9": "other",
    }),
}

class PipelineError(RuntimeError):
    """Raised for a configuration or source-schema problem that prevents safe processing."""


def household_keys(frame: pd.DataFrame) -> list[tuple[str, ...] | None]:
    """Build official 16-column keys; incomplete identifiers return None, never a partial key."""
    missing = [col for col in HOUSEHOLD_KEY if col not in frame.columns]
    if missing:
        raise PipelineError(f"Household key columns missing: {missing}")
    values = frame[HOUSEHOLD_KEY].astype("string").fillna("")
    return [
        tuple(row) if all(value != "" for value in row) else None
        for row in values.itertuples(index=False, name=None)
    ]


def with_key_status(frame: pd.DataFrame) -> pd.DataFrame:
    out = frame.copy()
    # Survey identifiers are digit/code strings; the unit separator cannot occur in them.
    # A scalar joined key uses much less memory than Python tuple objects for 1.2M rows.
    complete = out[HOUSEHOLD_KEY].ne("").all(axis=1)
    tokens = out[HOUSEHOLD_KEY].astype("string").agg("\\x1f".join, axis=1)
    out["_household_key"] = tokens.where(complete, pd.NA)
    out["_key_complete"] = complete
    return out


def load_level(path: Path, level: int) -> pd.DataFrame:
    """Load identifiers as strings and check required fields."""
    try:
        frame = pd.read_csv(path, dtype="string", keep_default_na=False, encoding="utf-8-sig", low_memory=False)
    except Exception as exc:
        raise PipelineError(f"Could not read L{level} CSV at {path}: {exc}") from exc
    frame.columns = [str(c).strip() for c in frame.columns]
    if len(frame.columns) != len(set(frame.columns)):
        raise PipelineError(f"L{level} has duplicate column names")
    required = set(HOUSEHOLD_KEY + LEVELS[level]["ids"])
    missing = sorted(required - set(frame.columns))
    if missing:
        raise PipelineError(f"L{level} required columns missing: {missing}")
    frame = with_key_status(frame)
    grain_key = HOUSEHOLD_KEY + LEVELS[level]["ids"]
    frame["_grain_unique"] = ~frame.loc[:, grain_key].duplicated(keep="first")
    return frame


def missingness_rows(level: int, frame: pd.DataFrame) -> list[dict[str, Any]]:
    """Report blanks without deciding that a skip-pattern blank is a negative response."""
    rows = []
    conditional = {
        "b6i8", "b8i12", "b8i13", "b8i14", "b9i22", "b4c8",
        "b7i13", "b7i15", "b7i16", "b9i17", "b9i19", "b9i20",
    }
    for col in frame.columns:
        if col.startswith("_"):
            continue
        blank = int(frame[col].astype("string").eq("").sum())
        rows.append({
            "level": level,
            "file": f"hhscsL{level}.csv",
            "field": col,
            "row_count": len(frame),
            "blank_count": blank,
            "blank_percent": round(100 * blank / len(frame), 6) if len(frame) else 0.0,
            "interpretation": (
                "conditional_or_skip_pattern_possible; blank is not recoded as no barrier"
                if col in conditional else "blank retained; meaning not inferred"
            ),
        })
    return rows


def _count_series(frame: pd.DataFrame, name: str) -> pd.DataFrame:
    eligible = frame.loc[frame["_key_complete"] & frame["_grain_unique"]]
    return eligible.groupby("_household_key", sort=False).size().rename(name).to_frame()


def _reason_aggregate(frame: pd.DataFrame, prefix: str, reason_col: str, labels: dict[str, str]) -> pd.DataFrame:
    """Count answered reason codes and compute proportions among answered responses only."""
    valid = frame.loc[
        frame["_key_complete"] & frame["_grain_unique"] & frame[reason_col].ne(""),
        ["_household_key", reason_col],
    ].copy()
    if valid.empty:
        return pd.DataFrame(columns=["_household_key"])
    counts = valid.groupby(["_household_key", reason_col], sort=False).size().unstack(fill_value=0)
    counts.columns = [
        f"{prefix}_{labels.get(str(code), 'unmapped_code_' + str(code))}_count"
        for code in counts.columns
    ]
    total = valid.groupby("_household_key", sort=False).size().rename(f"{prefix}_answered_count")
    out = counts.join(total, how="outer")
    for code, label in labels.items():
        col = f"{prefix}_{label}_count"
        if col not in out:
            out[col] = 0
        out[f"{prefix}_{label}_share"] = out[col].div(out[f"{prefix}_answered_count"])
    return out


def _event_cost_aggregate(frame: pd.DataFrame, level: int, fields: list[str]) -> pd.DataFrame:
    valid = frame.loc[frame["_key_complete"] & frame["_grain_unique"]]
    if valid.empty:
        return pd.DataFrame(columns=["_household_key"])
    out_parts = []
    for col in fields:
        numeric = pd.to_numeric(valid[col].replace("", pd.NA), errors="coerce")
        temp = pd.DataFrame({"_household_key": valid["_household_key"], "value": numeric})
        grouped = temp.groupby("_household_key", sort=False)["value"]
        part = grouped.sum(min_count=1).rename(f"L{level}_{col}_sum").to_frame()
        part[f"L{level}_{col}_observed_count"] = grouped.count()
        out_parts.append(part)
    out = out_parts[0]
    for part in out_parts[1:]:
        out = out.join(part, how="outer")
    return out


def _categorical_aggregate(frame: pd.DataFrame, field: str, prefix: str, allowed: Iterable[str]) -> pd.DataFrame:
    valid = frame.loc[
        frame["_key_complete"] & frame["_grain_unique"] & frame[field].ne(""),
        ["_household_key", field],
    ]
    if valid.empty:
        return pd.DataFrame(columns=["_household_key"])
    ct = valid.groupby(["_household_key", field], sort=False).size().unstack(fill_value=0)
    ct.columns = [f"{prefix}_{str(x)}_count" for x in ct.columns]
    total = valid.groupby("_household_key", sort=False).size().rename(f"{prefix}_answered_count")
    out = ct.join(total)
    for value in allowed:
        col = f"{prefix}_{value}_count"
        if col not in out:
            out[col] = 0
        out[f"{prefix}_{value}_share"] = out[col].div(out[f"{prefix}_answered_count"])
    return out


def aggregate_household_features(tables: dict[int, pd.DataFrame], households: pd.DataFrame) -> pd.DataFrame:
    """Create one row per L1 row; child tables are summarized before exact-key joins."""
    complete_hh = households.loc[households["_key_complete"], "_household_key"]
    if complete_hh.duplicated().any():
        raise PipelineError("Cannot aggregate: L1 contains duplicate complete household keys")
    base = households.drop(columns=["_household_key"]).copy()
    base["survey_weight"] = pd.to_numeric(base["mult"].replace("", pd.NA), errors="coerce") / 100.0
    base["household_size_numeric"] = pd.to_numeric(base["hhsz"].replace("", pd.NA), errors="coerce")
    base["monthly_household_consumption_numeric"] = pd.to_numeric(base["umce"].replace("", pd.NA), errors="coerce")
    # Give incomplete L1 rows unique internal indexes so their blank key cannot match anything.
    base.index = pd.Index([
        key if key is not None else f"__INCOMPLETE_L1_ROW_{i}__"
        for i, key in enumerate(households["_household_key"])
    ], name="_join_key")
    parts: list[pd.DataFrame] = []
    for level, name in [
        (2, "current_member_count"), (3, "deceased_member_count"),
        (4, "hospitalisation_episode_count"), (5, "ailment_spell_count"),
        (6, "vaccination_event_count"), (7, "pregnancy_event_count"),
    ]:
        parts.append(_count_series(tables[level], name))
    for prefix, (level, col, labels) in REASON_SPECS.items():
        parts.append(_reason_aggregate(tables[level], prefix, col, labels))
    parts.append(_categorical_aggregate(tables[4], "b6i7", "hospital_provider_type", ["1", "2", "3"]))
    parts.append(_categorical_aggregate(tables[5], "b8i12", "ailment_care_level", ["1", "2", "3", "4", "5"]))
    parts.append(_categorical_aggregate(tables[5], "b9i22", "ailment_treatment_location", ["1", "2", "3", "4", "5"]))
    parts.append(_categorical_aggregate(tables[4], "b7i18", "hospital_treatment_location", ["1", "2", "3", "4", "5"]))
    parts.append(_event_cost_aggregate(tables[4], 4, ["b7i13", "b7i15", "b7i16"]))
    parts.append(_event_cost_aggregate(tables[5], 5, ["b9i17", "b9i19", "b9i20"]))
    l2 = tables[2].loc[tables[2]["_key_complete"] & tables[2]["_grain_unique"]]
    answered = l2[l2.b3c9.ne("")].groupby("_household_key", sort=False).size().rename("members_hospitalisation_answered_count").to_frame()
    yes = l2[l2.b3c9.eq("1")].groupby("_household_key", sort=False).size().rename("members_reporting_hospitalisation_count").to_frame()
    member_hosp = answered.join(yes, how="outer")
    member_hosp["members_reporting_hospitalisation_share"] = member_hosp["members_reporting_hospitalisation_count"].div(member_hosp["members_hospitalisation_answered_count"])
    parts.append(member_hosp)

    for part in parts:
        if part.empty:
            continue
        if part.index.name == "_household_key":
            part.index.name = "_join_key"
        if part.index.has_duplicates:
            raise PipelineError("Aggregation produced duplicate household summaries")
        base = base.join(part, how="left", rsuffix="_aggregate")

    count_cols = [
        "current_member_count", "deceased_member_count", "hospitalisation_episode_count",
        "ailment_spell_count", "vaccination_event_count", "pregnancy_event_count",
    ]
    complete_mask = households["_key_complete"].to_numpy()
    for col in count_cols:
        base.loc[complete_mask, col] = base.loc[complete_mask, col].fillna(0)
        base.loc[~complete_mask, col] = pd.NA
    base = base.reset_index(drop=True)
    return base


def _safe_write_csv(frame: pd.DataFrame, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    tmp = destination.with_name(destination.name + ".tmp")
    try:
        compression = {"method": "gzip", "mtime": 0} if str(destination).endswith(".gz") else None
        frame.to_csv(tmp, index=False, encoding="utf-8", compression=compression)
        tmp.replace(destination)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _config_path(value: str, root: Path) -> Path:
    candidate = Path(value)
    return candidate if candidate.is_absolute() else (root / candidate).resolve()


def run_pipeline(config_path: Path) -> dict[str, Any]:
    config_path = config_path.resolve()
    if not config_path.is_file():
        raise PipelineError(f"Configuration file not found: {config_path}")
    config = tomllib.loads(config_path.read_text(encoding="utf-8"))
    root = config_path.parent.parent.parent
    raw_dir = _config_path(config["paths"]["raw_csv_dir"], root)
    output_dir = _config_path(config["paths"]["output_dir"], root)
    reports_dir = _config_path(config["paths"]["reports_dir"], root)
    schema_path = _config_path(config["paths"].get("schema_csv", "research/04_VARIABLE_INVENTORY.csv"), root)
    log_path = reports_dir / "phase1_pipeline.log"
    reports_dir.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(message)s",
        handlers=[logging.FileHandler(log_path, encoding="utf-8"), logging.StreamHandler(sys.stdout)],
        force=True,
    )
    LOGGER.info("Starting Phase 1 pipeline from config %s", config_path)
    frames: dict[int, pd.DataFrame] = {}
    file_paths: dict[int, Path] = {}
    all_missing: list[dict[str, Any]] = []
    for level in LEVELS:
        path = raw_dir / f"hhscsL{level}.csv"
        if not path.is_file():
            raise PipelineError(f"Required L{level} CSV does not exist: {path}")
        frame = load_level(path, level)
        if schema_path.is_file():
            schema = pd.read_csv(schema_path, dtype="string", keep_default_na=False, encoding="utf-8-sig")
            expected = set(schema.loc[schema.level.eq(str(level)), "field"].tolist())
            actual = set(frame.columns) - {"_household_key", "_key_complete", "_grain_unique"}
            if expected and actual != expected:
                raise PipelineError(f"L{level} column mismatch; missing={sorted(expected-actual)}, unexpected={sorted(actual-expected)}")
        frames[level] = frame
        file_paths[level] = path
        all_missing.extend(missingness_rows(level, frame))
        LOGGER.info("Loaded L%d: %s rows x %s source columns", level, len(frame), len(frame.columns) - 3)

    h1 = frames[1]
    complete_h1 = h1.loc[h1["_key_complete"], "_household_key"]
    if complete_h1.duplicated().any():
        raise PipelineError(f"L1 has {int(complete_h1.duplicated(keep=False).sum())} rows with duplicate complete household keys")
    parent_keys = set(complete_h1)
    quality_rows: list[dict[str, Any]] = []
    link_rows: list[dict[str, Any]] = []
    invalid_rows: list[dict[str, Any]] = []

    for level, frame in frames.items():
        duplicate_count = int((~frame["_grain_unique"]).sum())
        invalid_key_rows = int((~frame["_key_complete"]).sum())
        quality_rows.extend([
            {"level": level, "file": f"hhscsL{level}.csv", "check": "rows", "issue": "record_count", "count": len(frame), "status": "info"},
            {"level": level, "file": f"hhscsL{level}.csv", "check": "identifiers", "issue": "incomplete_household_key_rows", "count": invalid_key_rows, "status": "review" if invalid_key_rows else "pass"},
            {"level": level, "file": f"hhscsL{level}.csv", "check": "identifiers", "issue": "duplicate_grain_key_rows_after_first", "count": duplicate_count, "status": "review" if duplicate_count else "pass"},
        ])
        if level == 1:
            unmatched_keys = set()
            matched_keys = parent_keys
        else:
            child_keys = set(frame.loc[frame["_key_complete"], "_household_key"])
            unmatched_keys = child_keys - parent_keys
            matched_keys = child_keys & parent_keys
            duplicate_rows = ~frame["_grain_unique"]
            unresolved_mask = (~frame["_key_complete"]) | frame["_household_key"].isin(unmatched_keys) | duplicate_rows
            unresolved = frame.loc[unresolved_mask].copy()
            unresolved["_link_status"] = "incomplete_household_key"
            unresolved.loc[unresolved["_key_complete"] & unresolved["_household_key"].isin(unmatched_keys), "_link_status"] = "no_exact_L1_household_key"
            unresolved.loc[duplicate_rows, "_link_status"] = "duplicate_record_identifier"
            _safe_write_csv(
                unresolved.drop(columns=["_household_key", "_key_complete", "_grain_unique"], errors="ignore"),
                output_dir / "unresolved" / f"L{level}_unresolved_records.csv.gz",
            )
        complete_frame = frame.loc[frame["_key_complete"]]
        orphan_record_count = 0 if level == 1 else int((~complete_frame["_household_key"].isin(parent_keys)).sum())
        link_rows.append({
            "level": level,
            "grain": LEVELS[level]["grain"],
            "records": len(frame),
            "distinct_complete_household_keys": len(set(complete_frame["_household_key"])),
            "incomplete_key_records": invalid_key_rows,
            "matched_household_keys": len(matched_keys),
            "unmatched_complete_household_keys": len(unmatched_keys),
            "unmatched_complete_key_records": orphan_record_count,
            "canonical_link_rule": "all 16 key fields must be nonblank and exactly equal to L1",
            "status": "review" if invalid_key_rows or unmatched_keys or duplicate_count else "pass",
        })
        for col, allowed in VALID_CODES.get(level, {}).items():
            if col not in frame:
                continue
            observed = frame.loc[frame[col].ne(""), col]
            bad = observed[~observed.isin(allowed)]
            if len(bad):
                for value, count in bad.value_counts().to_dict().items():
                    invalid_rows.append({"level": level, "field": col, "invalid_value": value, "count": int(count), "valid_values": "|".join(sorted(allowed))})
                quality_rows.append({"level": level, "file": f"hhscsL{level}.csv", "check": "codes", "issue": f"invalid_code_{col}", "count": len(bad), "status": "review"})
        for col in NUMERIC_FIELDS.get(level, []):
            if col not in frame:
                continue
            values = frame[col]
            invalid = values.ne("") & pd.to_numeric(values, errors="coerce").isna()
            if invalid.any():
                quality_rows.append({"level": level, "file": f"hhscsL{level}.csv", "check": "numeric", "issue": f"nonnumeric_{col}", "count": int(invalid.sum()), "status": "review"})

    # Retain only source fields needed for household features after validation,
    # missingness, linkage diagnostics, and unresolved-record exports are complete.
    aggregate_columns = {
        2: HOUSEHOLD_KEY + ["b3c1", "b3c9", "_household_key", "_key_complete", "_grain_unique"],
        3: HOUSEHOLD_KEY + ["b4c1", "b4c8", "_household_key", "_key_complete", "_grain_unique"],
        4: HOUSEHOLD_KEY + ["b6i1", "b6i7", "b6i8", "b7i13", "b7i15", "b7i16", "b7i18", "_household_key", "_key_complete", "_grain_unique"],
        5: HOUSEHOLD_KEY + ["b8i1", "b8i12", "b8i13", "b8i14", "b9i17", "b9i19", "b9i20", "b9i22", "_household_key", "_key_complete", "_grain_unique"],
        6: HOUSEHOLD_KEY + ["b10i1", "_household_key", "_key_complete", "_grain_unique"],
        7: HOUSEHOLD_KEY + ["b11c1", "b11c3", "_household_key", "_key_complete", "_grain_unique"],
    }
    for level, keep in aggregate_columns.items():
        frames[level] = frames[level].loc[:, keep]
    h1 = frames[1]
    master = aggregate_household_features(frames, h1)
    master.drop(columns=["_household_key", "_key_complete", "_grain_unique"], errors="ignore", inplace=True)
    master["social_group"] = master["b5i3"]
    master["household_type"] = master["b5i4"]
    output_dir.mkdir(parents=True, exist_ok=True)
    _safe_write_csv(master, output_dir / "validated_household_master.csv.gz")
    feature_cols = HOUSEHOLD_KEY + [
        "sec", "st", "dist", "survey_weight", "household_size_numeric", "social_group",
        "household_type", "monthly_household_consumption_numeric", "current_member_count",
        "deceased_member_count", "hospitalisation_episode_count", "ailment_spell_count",
        "vaccination_event_count", "pregnancy_event_count", "members_hospitalisation_answered_count",
        "members_reporting_hospitalisation_count", "members_reporting_hospitalisation_share",
    ]
    feature_cols = list(dict.fromkeys(c for c in feature_cols if c in master.columns))
    prefixes = (
        "hospital_public_nonuse_", "ailment_public_source_nonuse_", "ailment_no_advice_",
        "deceased_no_hospitalisation_", "hospital_provider_type_", "ailment_care_level_",
        "ailment_treatment_location_", "hospital_treatment_location_", "L4_", "L5_",
    )
    feature_cols += [c for c in master.columns if c.startswith(prefixes) and c not in feature_cols]
    _safe_write_csv(master[feature_cols], output_dir / "household_feature_matrix.csv.gz")

    _safe_write_csv(pd.DataFrame(all_missing), reports_dir / "missingness_report.csv")
    _safe_write_csv(pd.DataFrame(link_rows), reports_dir / "household_linkage_report.csv")
    _safe_write_csv(pd.DataFrame(quality_rows), reports_dir / "data_quality_report.csv")
    _safe_write_csv(pd.DataFrame(invalid_rows, columns=["level", "field", "invalid_value", "count", "valid_values"]), reports_dir / "invalid_code_report.csv")

    alt_key = [c for c in HOUSEHOLD_KEY if c != "suno"]
    incomplete_parent = h1.loc[~h1["_key_complete"]]
    parent_alt = incomplete_parent[alt_key].drop_duplicates()
    partial_rows = []
    for level in range(2, 8):
        child = frames[level]
        complete_child = child.loc[child["_key_complete"]]
        child_keys = set(complete_child["_household_key"])
        unmatched_keys = child_keys - parent_keys
        unmatched_child = complete_child.loc[complete_child["_household_key"].isin(unmatched_keys)]
        candidate_keys = unmatched_child[alt_key].drop_duplicates().merge(parent_alt, on=alt_key, how="inner")
        incomplete_child = child.loc[~child["_key_complete"]]
        incomplete_candidate = incomplete_child[alt_key].drop_duplicates().merge(parent_alt, on=alt_key, how="inner")
        partial_rows.append({
            "level": level,
            "incomplete_L1_keys": len(incomplete_parent),
            "unmatched_complete_child_keys": len(unmatched_keys),
            "unmatched_complete_keys_sharing_other_15_fields_with_incomplete_L1": len(candidate_keys),
            "unmatched_complete_keys_without_partial_candidate": len(unmatched_keys) - len(candidate_keys),
            "incomplete_child_keys_sharing_other_15_fields_with_incomplete_L1": len(incomplete_candidate),
            "status": "diagnostic_only_no_partial_key_links_created",
        })
    _safe_write_csv(pd.DataFrame(partial_rows), reports_dir / "partial_key_diagnostic.csv")

    dictionary = [
        {"feature": "survey_weight", "definition": "Documented household multiplier divided by 100", "source": "L1.mult", "denominator": "household sample record", "aggregation": "numeric conversion only", "limitations": "Use with survey design; not a standalone design-based variance estimator"},
        {"feature": "household_size_numeric", "definition": "Reported household size", "source": "L1.hhsz", "denominator": "L1 household", "aggregation": "numeric conversion only", "limitations": "Original value retained in master"},
        {"feature": "monthly_household_consumption_numeric", "definition": "Usual household consumer expenditure per month (Rs.)", "source": "L1.umce", "denominator": "L1 household", "aggregation": "numeric conversion only", "limitations": "Socioeconomic context, not a direct access barrier"},
        {"feature": "hospitalisation_episode_count", "definition": "Number of L4 hospitalisation records linked by complete exact household key", "source": "L4 rows", "denominator": "linked complete-key households", "aggregation": "count episodes", "limitations": "Unresolved or incomplete keys remain missing in this aggregate; their records are retained separately"},
        {"feature": "ailment_spell_count", "definition": "Number of L5 ailment spell records linked by complete exact household key", "source": "L5 rows", "denominator": "linked complete-key households", "aggregation": "count spells", "limitations": "Does not mean an unreported household had no illness"},
        {"feature": "*_answered_count", "definition": "Number of nonblank responses for a conditional reason question", "source": "L4.b6i8; L5.b8i13/b8i14; L3.b4c8", "denominator": "observed nonblank responses only", "aggregation": "count by household", "limitations": "Not a population eligibility count; skip-pattern eligibility is not fully inferable from CSV alone"},
        {"feature": "*_reason_*_share", "definition": "Share of answered reason records coded to the named reason", "source": "L4.b6i8; L5.b8i13/b8i14; L3.b4c8", "denominator": "corresponding answered_count", "aggregation": "category count / nonblank answer count", "limitations": "Missing when no nonblank response; never treated as no barrier"},
        {"feature": "transport expenditure sums", "definition": "Sum of recorded transport expense among linked records with numeric values", "source": "L4.b7i13; L5.b9i17", "denominator": "numeric event records in *_observed_count", "aggregation": "sum, min_count=1", "limitations": "Cost is not equivalent to a transportation barrier"},
        {"feature": "objective_distance_to_facility", "definition": "Not created: survey contains reported distance-related reasons, not coordinates or measured distance", "source": "external facility/geography data required", "denominator": "not available", "aggregation": "not applicable", "limitations": "Do not describe reported barriers as objective geographic accessibility"},
        {"feature": "transport_availability / travel_time / facility_capacity", "definition": "Not created: these measures are absent from NSS CSVs", "source": "external facility, route and transport data required", "denominator": "not available", "aggregation": "not applicable", "limitations": "External sources require date/license/joinability review"},
    ]
    _safe_write_csv(pd.DataFrame(dictionary), reports_dir / "feature_dictionary.csv")

    preprocessing = {
        "pipeline_version": "1.0.0",
        "run_utc": datetime.now(timezone.utc).isoformat(),
        "records_by_level": {f"L{k}": len(v) for k, v in frames.items()},
        "household_master_rows": len(master),
        "feature_matrix_rows": len(master),
        "source_missing_policy": "CSV blank strings retained; blank conditional barrier answers are not recoded as no; aggregates use observed nonblank answer denominators",
        "linkage_policy": "complete 16-field key exact match only; incomplete, unmatched, and duplicate-identifier child records written to unresolved/; no partial-key imputation",
        "duplicate_policy": "first grain-identifier row is used for feature aggregation; later repeated identifiers are reported and preserved in unresolved output",
        "weights": "survey_weight = L1.mult / 100 per official data user README; original mult retained",
        "created_outputs": [
            "data/processed/phase1/validated_household_master.csv.gz",
            "data/processed/phase1/household_feature_matrix.csv.gz",
            "data/processed/phase1/unresolved/L*_unresolved_records.csv.gz",
            "reports/data_quality_report.csv", "reports/missingness_report.csv",
            "reports/household_linkage_report.csv", "reports/partial_key_diagnostic.csv",
            "reports/invalid_code_report.csv", "reports/feature_dictionary.csv",
        ],
        "no_clustering_or_model_training": True,
    }
    (reports_dir / "preprocessing_summary.json").write_text(json.dumps(preprocessing, indent=2), encoding="utf-8")

    metadata = {
        "pipeline_version": "1.0.0",
        "run_utc": datetime.now(timezone.utc).isoformat(),
        "python": platform.python_version(),
        "pandas": pd.__version__,
        "platform": platform.platform(),
        "config_path": str(config_path),
        "input_files": {
            f"L{k}": {"path": str(p.relative_to(root)), "sha256": _sha256(p)}
            for k, p in file_paths.items()
        },
        "run_seed": config.get("reproducibility", {}).get("seed", 2026),
        "deterministic": True,
    }
    (reports_dir / "reproducibility_metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    LOGGER.info("Completed Phase 1: %d household rows; reports at %s", len(master), reports_dir)
    return {
        "households": len(master),
        "output_dir": str(output_dir),
        "reports_dir": str(reports_dir),
        "links": link_rows,
        "invalid_code_value_kinds": len(invalid_rows),
        "invalid_code_records": sum(row["count"] for row in invalid_rows),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the G45 Phase 1 data engineering pipeline")
    parser.add_argument("--config", default="ml_engine/config/phase1.toml", help="TOML config path (default: ml_engine/config/phase1.toml)")
    args = parser.parse_args(argv)
    try:
        result = run_pipeline(Path(args.config))
    except (PipelineError, OSError, ValueError, KeyError, tomllib.TOMLDecodeError) as exc:
        LOGGER.exception("Phase 1 pipeline failed: %s", exc)
        print(f"Pipeline failed: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())





