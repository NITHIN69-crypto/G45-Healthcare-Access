"""Shared Phase 2 input validation, cohort construction, and feature preparation."""
from __future__ import annotations

from pathlib import Path
from typing import Sequence

import numpy as np
import pandas as pd

HOUSEHOLD_KEY = [
    "rnd", "sch", "fsu", "samp", "sec", "st", "nssreg", "dist",
    "strm", "sstrm", "subrnd", "sro", "suno", "sd", "sss", "hhd",
]
ID_AND_DESIGN_FIELDS = HOUSEHOLD_KEY + ["mult", "survey_weight", "nst", "nstj", "subdvsn", "caph", "smah"]


class ReadinessError(RuntimeError):
    """Raised when the Phase 1 outputs cannot safely support Phase 2."""


def read_phase1(master_path: Path, feature_path: Path) -> tuple[pd.DataFrame, pd.DataFrame]:
    dtype = {col: "string" for col in HOUSEHOLD_KEY}
    master = pd.read_csv(master_path, dtype=dtype, keep_default_na=False, low_memory=False)
    feature = pd.read_csv(feature_path, dtype=dtype, keep_default_na=False, low_memory=False)
    missing_master = set(HOUSEHOLD_KEY) - set(master.columns)
    missing_feature = set(HOUSEHOLD_KEY) - set(feature.columns)
    if missing_master or missing_feature:
        raise ReadinessError(f"Missing household key fields; master={sorted(missing_master)}, feature={sorted(missing_feature)}")
    if len(master) != len(feature):
        raise ReadinessError(f"Phase 1 outputs differ in row count: master={len(master)}, features={len(feature)}")
    if not master[HOUSEHOLD_KEY].reset_index(drop=True).equals(feature[HOUSEHOLD_KEY].reset_index(drop=True)):
        raise ReadinessError("Phase 1 master and feature matrix household rows are not aligned in the same order")
    complete = master[HOUSEHOLD_KEY].ne("").all(axis=1)
    if master.loc[complete, HOUSEHOLD_KEY].duplicated().any():
        raise ReadinessError("Complete household identifiers are not unique in Phase 1 master")
    return master, feature


def build_geographic_cohort(master: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    """Normalize documented codes and select Maharashtra rural records."""
    out = master.copy()
    state = out["st"].astype("string").str.strip()
    sector = out["sec"].astype("string").str.strip()
    # Handle numeric inference by a future/alternate writer without changing stored source codes.
    state = state.str.replace(r"\.0$", "", regex=True).str.zfill(2)
    sector = sector.str.replace(r"\.0$", "", regex=True)
    maharashtra = state.eq("27")
    rural = sector.eq("1")
    cohort = out.loc[maharashtra & rural].copy()
    cohort["st"] = state.loc[cohort.index]
    cohort["sec"] = sector.loc[cohort.index]
    cohort["_key_complete"] = cohort[HOUSEHOLD_KEY].ne("").all(axis=1)
    complete = cohort.loc[cohort["_key_complete"]]
    stats = {
        "india_households": len(out),
        "maharashtra_households": int(maharashtra.sum()),
        "maharashtra_rural_households": len(cohort),
        "complete_key_households": len(complete),
        "incomplete_key_households": int((~cohort["_key_complete"]).sum()),
        "duplicate_complete_keys": int(complete.duplicated(HOUSEHOLD_KEY).sum()),
    }
    if stats["duplicate_complete_keys"]:
        raise ReadinessError("Duplicate complete household keys found in the Maharashtra rural cohort")
    return cohort, stats


def exact_key_mask(events: pd.DataFrame, cohort: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    """Return complete-key and exact-cohort-match masks without partial-key matching."""
    event_complete = events[HOUSEHOLD_KEY].ne("").all(axis=1)
    cohort_complete = cohort["_key_complete"] if "_key_complete" in cohort else cohort[HOUSEHOLD_KEY].ne("").all(axis=1)
    cohort_index = pd.MultiIndex.from_frame(cohort.loc[cohort_complete, HOUSEHOLD_KEY])
    event_index = pd.MultiIndex.from_frame(events.loc[event_complete, HOUSEHOLD_KEY])
    matches = pd.Series(False, index=events.index)
    matches.loc[event_complete] = event_index.isin(cohort_index)
    return event_complete, matches


def load_event_csv(path: Path, columns: Sequence[str] | None = None) -> pd.DataFrame:
    # Survey codes are identifiers/categories even when they look numeric. Keeping every
    # field as text preserves leading zeros and makes skip-code comparisons type-stable;
    # numeric expenditure fields are converted explicitly at their point of use.
    dtype = "string"
    frame = pd.read_csv(path, dtype=dtype, keep_default_na=False, low_memory=False)
    required = set(HOUSEHOLD_KEY)
    if columns:
        required.update(columns)
    missing = required - set(frame.columns)
    if missing:
        raise ReadinessError(f"{path.name} is missing required fields: {sorted(missing)}")
    return frame


def prepare_numeric(
    frame: pd.DataFrame,
    columns: Sequence[str],
    imputation: str = "median",
    include_missing_indicators: bool = False,
) -> tuple[np.ndarray, list[str], dict[str, float]]:
    """Numeric conversion, median/mean imputation, and robust scaling; no categorical integer codes."""
    if imputation not in {"median", "mean"}:
        raise ValueError("imputation must be 'median' or 'mean'")
    if not columns:
        return np.empty((len(frame), 0), dtype=float), [], {}
    values = frame.loc[:, columns].apply(pd.to_numeric, errors="coerce")
    names = list(columns)
    missing_masks = values.isna()
    fills: dict[str, float] = {}
    arrays = []
    output_names = []
    for col in columns:
        series = values[col]
        fill = float(series.median()) if imputation == "median" else float(series.mean())
        if not np.isfinite(fill):
            fill = 0.0
        fills[col] = fill
        raw = series.fillna(fill).to_numpy(dtype=float)
        median = float(np.median(raw))
        q25, q75 = np.quantile(raw, [0.25, 0.75])
        scale = float(q75 - q25)
        if scale <= 1e-12:
            scale = float(np.std(raw))
        if scale <= 1e-12:
            scale = 1.0
        arrays.append(np.clip((raw - median) / scale, -5.0, 5.0))
        output_names.append(col)
    matrix = np.column_stack(arrays) if arrays else np.empty((len(frame), 0), dtype=float)
    if include_missing_indicators:
        flags = missing_masks.to_numpy(dtype=float)
        matrix = np.column_stack([matrix, flags])
        output_names.extend([f"{col}__missing" for col in columns])
    return matrix, output_names, fills


def prepare_categories(
    frame: pd.DataFrame,
    columns: Sequence[str],
    missing_label: str = "__not_observed__",
) -> tuple[np.ndarray, list[str], dict[str, str]]:
    values = frame.loc[:, columns].copy().astype("string").fillna("")
    fills: dict[str, str] = {}
    for col in columns:
        nonblank = values.loc[values[col].ne(""), col]
        mode = str(nonblank.mode().iloc[0]) if len(nonblank) else missing_label
        fills[col] = mode
        values[col] = values[col].replace("", missing_label)
    return values.to_numpy(dtype=object), list(columns), fills


def safe_write(frame: pd.DataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    compression = {"method": "gzip", "mtime": 0} if str(path).endswith(".gz") else None
    try:
        frame.to_csv(tmp, index=False, compression=compression, encoding="utf-8")
        tmp.replace(path)
    except Exception:
        tmp.unlink(missing_ok=True)
        raise


def numeric_or_nan(series: pd.Series) -> pd.Series:
    return pd.to_numeric(series.replace("", pd.NA), errors="coerce")
