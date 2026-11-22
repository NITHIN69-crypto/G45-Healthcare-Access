"""Weighted cluster prevalence and descriptive household profiles."""
from __future__ import annotations
import numpy as np
import pandas as pd


def weighted_mean(values, weights):
    x = pd.to_numeric(pd.Series(values), errors="coerce").to_numpy(dtype=float)
    w = pd.to_numeric(pd.Series(weights), errors="coerce").to_numpy(dtype=float)
    mask = np.isfinite(x) & np.isfinite(w) & (w > 0)
    return float(np.average(x[mask], weights=w[mask])) if mask.any() else np.nan


def build_cluster_profiles(frame: pd.DataFrame, labels, profile_columns: list[str], categorical_columns: list[str] | None = None) -> pd.DataFrame:
    out = frame.copy()
    out["cluster_id"] = np.asarray(labels, dtype=int)
    weight_col = "survey_weight" if "survey_weight" in out else "mult"
    weights = pd.to_numeric(out[weight_col], errors="coerce")
    if weight_col == "mult":
        weights = weights / 100.0
    out["_analysis_weight"] = weights
    total_weight = out["_analysis_weight"].clip(lower=0).sum()
    rows=[]
    for group, subset in out.groupby("cluster_id", sort=True):
        row = {
            "cluster_id": int(group), "household_count": len(subset),
            "unweighted_prevalence_pct": 100*len(subset)/len(out),
            "weighted_prevalence_pct": 100*subset["_analysis_weight"].clip(lower=0).sum()/total_weight if total_weight else np.nan,
        }
        for col in profile_columns:
            row[f"mean_{col}"] = weighted_mean(subset[col], subset["_analysis_weight"])
        for col in categorical_columns or []:
            values=subset[col].astype("string").fillna("__not_observed__")
            if len(values):
                row[f"dominant_{col}"] = str(values.value_counts().index[0])
        for col in ["dist", "nst", "nstj"]:
            if col in subset:
                top = subset[col].astype("string").value_counts(dropna=False).head(1)
                row[f"dominant_{col}_code"] = str(top.index[0]) if len(top) else ""
        rows.append(row)
    return pd.DataFrame(rows)
