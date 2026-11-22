"""Household-level feature construction for Phase 2."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .clustering_utils import HOUSEHOLD_KEY

DOMAIN_LABELS = {
    "service_unavailability": "services unavailable",
    "quality_or_doctor_unavailability": "quality/doctor unavailable",
    "facility_too_far": "facility too far",
    "long_wait": "long waiting time",
    "financial_constraint": "financial constraint",
    "trusted_provider_preference": "trusted-provider preference",
    "other_reason": "other reason",
}
DOMAIN_MAP = {
    "b6i8": {"1":"service_unavailability","2":"quality_or_doctor_unavailability","3":"facility_too_far","4":"long_wait","5":"financial_constraint","6":"trusted_provider_preference","9":"other_reason"},
    "b8i13": {"1":"service_unavailability","2":"quality_or_doctor_unavailability","3":"facility_too_far","4":"long_wait","5":"financial_constraint","6":"trusted_provider_preference","9":"other_reason"},
}


def build_features(cohort: pd.DataFrame, linked: dict[int, pd.DataFrame]) -> tuple[pd.DataFrame, list[str], list[str], pd.DataFrame]:
    per_question = []
    answer_parts = []
    for field, frame in [
        ("b6i8", linked[4].loc[linked[4].b6i7.isin(["2","3"])]),
        ("b8i13", linked[5].loc[linked[5].b8i12.isin(["2","3","4","5"])]),
    ]:
        valid = frame.loc[frame[field].isin(DOMAIN_MAP[field])].copy()
        if valid.empty:
            continue
        answer_parts.append(valid.groupby(HOUSEHOLD_KEY, dropna=False).size().rename(f"{field}_answered_events").reset_index())
        for code, domain in DOMAIN_MAP[field].items():
            selected = valid.loc[valid[field].eq(code), HOUSEHOLD_KEY].copy()
            if not selected.empty:
                selected["_domain"] = domain
                per_question.append(selected)
    if answer_parts:
        answers = answer_parts[0]
        for other in answer_parts[1:]:
            answers = answers.merge(other, on=HOUSEHOLD_KEY, how="outer", validate="one_to_one")
        answer_columns = [c for c in answers.columns if c not in HOUSEHOLD_KEY]
        answers[answer_columns] = answers[answer_columns].fillna(0)
        answers["barrier_response_count"] = answers[answer_columns].sum(axis=1)
    else:
        answers = pd.DataFrame(columns=HOUSEHOLD_KEY+["barrier_response_count"])
    if per_question:
        coded = pd.concat(per_question, ignore_index=True)
        counts = coded.groupby(HOUSEHOLD_KEY+["_domain"], dropna=False).size().rename("count").reset_index()
        wide = counts.pivot_table(index=HOUSEHOLD_KEY, columns="_domain", values="count", aggfunc="sum", fill_value=0).reset_index()
    else:
        wide = pd.DataFrame(columns=HOUSEHOLD_KEY)
    features = cohort.merge(answers, on=HOUSEHOLD_KEY, how="left", validate="one_to_one")
    features = features.merge(wide, on=HOUSEHOLD_KEY, how="left", validate="one_to_one")
    if "barrier_response_count" not in features:
        features["barrier_response_count"] = 0
    features["barrier_response_count"] = pd.to_numeric(features["barrier_response_count"], errors="coerce").fillna(0)
    answer_cols = [c for c in features.columns if c in {"b6i8_answered_events","b8i13_answered_events"}]
    for col in answer_cols:
        features[col] = pd.to_numeric(features[col], errors="coerce").fillna(0)
    domain_features = []
    binary_profile_features = []
    for domain in DOMAIN_LABELS:
        if domain not in features:
            features[domain] = 0
        count = pd.to_numeric(features[domain], errors="coerce").fillna(0)
        share_name = f"barrier_share_{domain}"
        flag_name = f"barrier_reported_{domain}"
        features[share_name] = np.where(features["barrier_response_count"] > 0, count / features["barrier_response_count"], np.nan)
        features[flag_name] = np.where(features["barrier_response_count"] > 0, count.gt(0).astype(float), np.nan)
        domain_features.append(share_name)
        binary_profile_features.append(flag_name)

    # Keep low-coverage no-advice barriers for reporting; do not make them primary clustering axes.
    no_advice = linked[5].loc[linked[5].b8i11.eq("2")]
    no_advice = no_advice.loc[no_advice.b8i14.isin(["1","2","3","4","5","9"])]
    if not no_advice.empty:
        denom = no_advice.groupby(HOUSEHOLD_KEY, dropna=False).size().rename("b8i14_answered_events").reset_index()
        features = features.merge(denom, on=HOUSEHOLD_KEY, how="left", validate="one_to_one")
        for code, (name, _) in {
            "1": ("no_nearby_facility", ""), "2": ("facility_too_expensive", ""),
            "3": ("time_constraint", ""), "4": ("not_serious_enough", ""),
            "5": ("belief", ""), "9": ("other_reason", ""),
        }.items():
            households = no_advice.loc[no_advice.b8i14.eq(code), HOUSEHOLD_KEY].drop_duplicates().copy()
            households[f"no_advice_{name}"] = 1.0
            features = features.merge(households, on=HOUSEHOLD_KEY, how="left", validate="one_to_one")
            features[f"no_advice_{name}"] = np.where(
                pd.to_numeric(features["b8i14_answered_events"], errors="coerce").fillna(0).gt(0),
                pd.to_numeric(features[f"no_advice_{name}"], errors="coerce").fillna(0), np.nan,
            )
            binary_profile_features.append(f"no_advice_{name}")
    else:
        features["b8i14_answered_events"] = 0

    features["valid_complete_household_key"] = features[HOUSEHOLD_KEY].ne("").all(axis=1)
    features["eligible_for_barrier_clustering"] = features["valid_complete_household_key"] & features["barrier_response_count"].gt(0)

    # Numeric context inputs are transformed, but original source values remain in the cohort/master.
    numeric_features = domain_features + [
        "log1p_hospitalisation_episodes", "log1p_ailment_spells",
        "log1p_household_size", "log1p_monthly_consumption",
        "log_hospital_total_cost_per_episode", "log_ailment_total_cost_per_spell",
        "log_hospital_transport_cost_per_episode", "log_ailment_transport_cost_per_spell",
    ]
    transform_specs = [
        ("hospitalisation_episode_count", "log1p_hospitalisation_episodes"),
        ("ailment_spell_count", "log1p_ailment_spells"),
        ("household_size_numeric", "log1p_household_size"),
        ("monthly_household_consumption_numeric", "log1p_monthly_consumption"),
    ]
    for source, target in transform_specs:
        values = pd.to_numeric(features.get(source, pd.Series(np.nan, index=features.index)), errors="coerce")
        features[target] = np.log1p(values.clip(lower=0))
    for source, denominator, target in [
        ("L4_b7i15_sum","hospitalisation_episode_count","log_hospital_total_cost_per_episode"),
        ("L5_b9i19_sum","ailment_spell_count","log_ailment_total_cost_per_spell"),
        ("L4_b7i13_sum","hospitalisation_episode_count","log_hospital_transport_cost_per_episode"),
        ("L5_b9i17_sum","ailment_spell_count","log_ailment_transport_cost_per_spell"),
    ]:
        amount = pd.to_numeric(features.get(source, pd.Series(np.nan,index=features.index)), errors="coerce")
        count = pd.to_numeric(features.get(denominator, pd.Series(np.nan,index=features.index)), errors="coerce").replace(0,np.nan)
        features[target] = np.log1p((amount/count).clip(lower=0))

    # Categorical attributes stay nominal string labels for K-Prototypes and Gower.
    features["social_group_category"] = features["b5i3"].astype("string").replace("", pd.NA)
    features["household_type_category"] = features["b5i4"].astype("string").replace("", pd.NA)
    categorical_features = ["social_group_category", "household_type_category"]
    return features, numeric_features, categorical_features, pd.DataFrame([
        {"feature": col, "feature_type": "numeric", "source": "L4.b6i8 and L5.b8i13 reason codes" if col.startswith("barrier_share_") else col,
         "definition": DOMAIN_LABELS.get(col.removeprefix("barrier_share_"), col.replace("_"," ")),
         "eligibility_denominator": "Household with >=1 eligible L4/L5 response; proportion of valid event responses.",
         "used_for_clustering": True, "limitations": "Reported barrier reasons; not objective facility access."}
        for col in numeric_features
    ] + [
        {"feature": col, "feature_type": "nominal categorical", "source": "L1.b5i3" if col=="social_group_category" else "L1.b5i4",
         "definition": "Household social group" if col=="social_group_category" else "Household type",
         "eligibility_denominator": "Household record.", "used_for_clustering": True,
         "limitations": "Codes remain nominal categories."} for col in categorical_features
    ] + [
        {"feature": col, "feature_type": "binary profile indicator", "source": "L4.b6i8/L5.b8i13 or L5.b8i14",
         "definition": col.replace("_"," "), "eligibility_denominator": "Observed valid responses to its applicable survey question.",
         "used_for_clustering": False, "limitations": "Unanswered means not observed/applicable, never an absence."}
        for col in binary_profile_features
    ])
