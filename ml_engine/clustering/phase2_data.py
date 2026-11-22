"""Phase 2 geography, event-linkage, and survey-eligible barrier analysis."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from .clustering_utils import (
    HOUSEHOLD_KEY, build_geographic_cohort, exact_key_mask, load_event_csv,
    numeric_or_nan, read_phase1, safe_write,
)

BARRIER_CODES = {
    "b6i8": {
        "1": ("service_unavailability", "Required specific services were not available."),
        "2": ("quality_or_doctor_unavailability", "Available public facility had unsatisfactory quality or no doctor."),
        "3": ("facility_too_far", "Public facility was considered too far."),
        "4": ("long_wait", "Public facility involved a long wait."),
        "5": ("financial_constraint", "Financial constraint."),
        "6": ("trusted_provider_preference", "Preference for trusted doctor or hospital."),
        "9": ("other_reason", "Other reason."),
    },
    "b8i13": {
        "1": ("service_unavailability", "Required specific services were not available."),
        "2": ("quality_or_doctor_unavailability", "Available public sources had unsatisfactory quality."),
        "3": ("facility_too_far", "Public facility was considered too far."),
        "4": ("long_wait", "Public facility involved a long wait."),
        "5": ("financial_constraint", "Financial constraint."),
        "6": ("trusted_provider_preference", "Preference for trusted doctor or hospital."),
        "9": ("other_reason", "Other reason."),
    },
    "b8i14": {
        "1": ("no_nearby_facility", "No medical facility was available in the neighbourhood."),
        "2": ("facility_too_expensive", "Facility was too expensive."),
        "3": ("time_constraint", "Could not wait because of domestic or economic engagement."),
        "4": ("not_serious_enough", "Ailment was not considered serious enough."),
        "5": ("belief", "Familial or religious belief."),
        "9": ("other_reason", "Other reason."),
    },
}
QUESTION_SPECS = {
    "hospital_public_nonuse": {
        "level": 4, "response": "b6i8", "eligibility": lambda x: x["b6i7"].isin(["2", "3"]),
        "valid": set(BARRIER_CODES["b6i8"]),
        "eligibility_definition": "Hospitalisation episode with institution type (Block 6 item 7) coded 2 or 3; Schedule item 8 is asked in this branch.",
    },
    "ailment_public_source_nonuse": {
        "level": 5, "response": "b8i13", "eligibility": lambda x: x["b8i12"].isin(["2", "3", "4", "5"]),
        "valid": set(BARRIER_CODES["b8i13"]),
        "eligibility_definition": "Ailment spell with level of care (Block 8 item 12) coded 2-5; Schedule item 13 is asked in this branch.",
    },
    "ailment_no_medical_advice": {
        "level": 5, "response": "b8i14", "eligibility": lambda x: x["b8i11"].eq("2"),
        "valid": set(BARRIER_CODES["b8i14"]),
        "eligibility_definition": "Ailment spell where treatment on medical advice (Block 8 item 11) is coded 2 (no); Schedule item 14 is asked in this branch.",
    },
}
COST_FIELDS = {
    4: {
        "b7i8": "Medicine expenditure (Rs.)",
        "b7i12": "Medical expenditure total (Rs.)",
        "b7i13": "Transport expenditure (Rs.)",
        "b7i15": "Total expenditure (Rs.)",
        "b7i16": "Reimbursement by insurance/employer (Rs.)",
    },
    5: {
        "b9i12": "Medicine expenditure: AYUSH (Rs.)",
        "b9i13": "Medicine expenditure: other than AYUSH (Rs.)",
        "b9i16": "Medical expenditure total (Rs.)",
        "b9i17": "Transport expenditure (Rs.)",
        "b9i19": "Total expenditure (Rs.)",
        "b9i20": "Reimbursement by insurance/employer (Rs.)",
    },
}
DOMAIN_LABELS = {
    "service_unavailability": "services unavailable",
    "quality_or_doctor_unavailability": "quality/doctor unavailable",
    "facility_too_far": "facility too far",
    "long_wait": "long waiting time",
    "financial_constraint": "financial constraint",
    "trusted_provider_preference": "trusted-provider preference",
    "other_reason": "other reason",
}


def subset_events(root: Path, level: int, required: list[str], cohort: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, int]]:
    path = root / "data/raw/extracted/CSV_data_household_social_consumption_heaith_Jan_Dec25" / f"hhscsL{level}.csv"
    events = load_event_csv(path, required)
    complete, exact = exact_key_mask(events, cohort)
    linked = events.loc[complete & exact].copy()
    rural_event = events["st"].astype("string").str.strip().str.replace(r"\.0$", "", regex=True).str.zfill(2).eq("27") & events["sec"].astype("string").str.strip().str.replace(r"\.0$", "", regex=True).eq("1")
    incomplete_cohort = cohort.loc[~cohort["_key_complete"]]
    alt = [c for c in HOUSEHOLD_KEY if c != "suno"]
    alt_parent = set(map(tuple, incomplete_cohort[alt].itertuples(index=False, name=None)))
    candidate_count = 0
    for i, key in zip(events.index[rural_event], events.loc[rural_event, alt].itertuples(index=False, name=None)):
        if key in alt_parent and not bool(complete.loc[i] and exact.loc[i]):
            candidate_count += 1
    rural_unlinked = rural_event & complete & ~exact
    stats = {
        "source_records": len(events),
        "complete_key_records": int(complete.sum()),
        "exact_cohort_linked_records": len(linked),
        "rural_complete_key_records_not_linked_exactly": int(rural_unlinked.sum()),
        "complete_key_records_not_linked_exactly": int(rural_unlinked.sum()),
        "incomplete_key_records": int((~complete).sum()),
        "rural_incomplete_key_records": int((rural_event & ~complete).sum()),
        "partial_candidates_to_incomplete_cohort_records": candidate_count,
    }
    return linked, stats


def household_set(frame: pd.DataFrame) -> set[tuple[str, ...]]:
    return set(map(tuple, frame[HOUSEHOLD_KEY].itertuples(index=False, name=None))) if not frame.empty else set()


def barrier_row(
    feature: str, feature_type: str, level: int, response: str, definition: str,
    eligible: pd.DataFrame, valid_codes: set[str], target_code: str | None,
    eligibility_rule: str, cohort_size: int,
) -> dict[str, Any]:
    valid_mask = eligible[response].isin(valid_codes)
    eligible_hh = household_set(eligible)
    valid_hh = household_set(eligible.loc[valid_mask])
    reported_hh = household_set(eligible.loc[eligible[response].eq(target_code)]) if target_code else set()
    missing_hh = eligible_hh - valid_hh
    invalid_mask = eligible[response].ne("") & ~eligible[response].isin(valid_codes)
    return {
        "feature": feature,
        "feature_type": feature_type,
        "record_level": f"L{level}",
        "source_variable": response,
        "original_variable_definition": definition,
        "eligibility_rule": eligibility_rule,
        "eligible_households": len(eligible_hh),
        "eligible_event_records": len(eligible),
        "households_with_valid_responses": len(valid_hh),
        "valid_response_event_records": int(valid_mask.sum()),
        "households_reporting_barrier": len(reported_hh) if target_code else pd.NA,
        "households_with_valid_answers_not_selecting_this_code": len(valid_hh - reported_hh) if target_code else pd.NA,
        "percentage_among_eligible_respondents": 100 * len(reported_hh) / len(valid_hh) if target_code and valid_hh else pd.NA,
        "household_missingness_percentage": 100 * len(missing_hh) / len(eligible_hh) if eligible_hh else pd.NA,
        "eligible_events_with_blank_response": int(eligible[response].eq("").sum()),
        "eligible_events_with_invalid_code": int(invalid_mask.sum()),
        "households_without_this_question_eligibility": cohort_size - len(eligible_hh),
        "unresolved_observations": 0,
        "interpretation": "No target code among answered eligible events is not proof of no access barrier." if target_code else "Descriptive context; not a barrier prevalence measure.",
    }


def read_definitions(root: Path) -> dict[tuple[str, str], str]:
    path = root / "research/04_VARIABLE_INVENTORY.csv"
    data = pd.read_csv(path, dtype="string", keep_default_na=False)
    return {(str(r.field), str(r.level)): str(r.description) for r in data.itertuples(index=False)}

def prepare_linked_tables(root: Path, cohort: pd.DataFrame) -> tuple[dict[int, pd.DataFrame], dict[int, dict[str, int]]]:
    requirements = {
        2: ["b3c1", "b3c9"],
        3: ["b4c1", "b4c6", "b4c8"],
        4: ["b6i1", "b6i7", "b6i8", "b7i8", "b7i12", "b7i13", "b7i15", "b7i16"],
        5: ["b8i1", "b8i9", "b8i11", "b8i12", "b8i13", "b8i14", "b9i12", "b9i13", "b9i16", "b9i17", "b9i19", "b9i20", "b9i22"],
        6: ["b10i1"],
        7: ["b11c1", "b11c3"],
    }
    linked, stats = {}, {}
    for level, columns in requirements.items():
        linked[level], stats[level] = subset_events(root, level, columns, cohort)
    return linked, stats


def analyze_barriers(root: Path, cohort: pd.DataFrame, linked: dict[int, pd.DataFrame], link_stats: dict[int, dict[str, int]]) -> tuple[pd.DataFrame, dict[str, Any], pd.DataFrame]:
    definitions = read_definitions(root)
    complete_cohort = cohort.loc[cohort["_key_complete"]]
    cohort_size = len(complete_cohort)
    report_rows = []
    question_events = {}
    question_households = {}
    skip_rows = []

    for name, spec in QUESTION_SPECS.items():
        source = linked[spec["level"]]
        eligible = source.loc[spec["eligibility"](source)].copy()
        response = spec["response"]
        valid_codes = spec["valid"]
        valid_mask = eligible[response].isin(valid_codes)
        question_events[name] = eligible
        question_households[name] = {
            "eligible": household_set(eligible),
            "responded": household_set(eligible.loc[valid_mask]),
            "event_records": len(eligible),
            "answered_event_records": int(valid_mask.sum()),
        }
        desc = definitions.get((response, str(spec["level"])), "")
        for code, (label, text) in BARRIER_CODES[response].items():
            report_rows.append(barrier_row(
                f"{name}:{label}", "reported_barrier", spec["level"], response,
                f"{desc}. Response code {code}: {text}", eligible, valid_codes, code,
                spec["eligibility_definition"], cohort_size,
            ))
        outside = source[response].ne("") & ~spec["eligibility"](source)
        skip_rows.append({
            "question": name, "record_level": f"L{spec['level']}", "response_field": response,
            "nonblank_responses_outside_documented_eligibility": int(outside.sum()),
            "outside_eligibility_code_counts": str(source.loc[outside, response].value_counts().to_dict()),
            "interpretation": "Retained and excluded from barrier denominators pending source/skip-pattern review.",
        })

    # L3 reason is narrow and its skip rule is not fully explicit in the supplied layout.
    deceased = linked[3]
    valid_l3 = deceased.b4c8.isin({"1", "2", "3", "4", "5", "6", "7", "9"})
    report_rows.append(barrier_row(
        "deceased_member_transportation_problem", "special_population_reported_reason", 3, "b4c8",
        "Reason for non-hospitalisation just before death; code 5 = due to transportation problem.",
        deceased, {"1", "2", "3", "4", "5", "6", "7", "9"}, "5",
        "Deceased-member L3 records. The available schedule does not fully establish the item-level skip condition; blanks are a record-level missingness rate only.",
        cohort_size,
    ))
    # Mark L3 missingness as record-level and applicability-uncertain.
    report_rows[-1]["eligibility_rule"] += " Do not compare this rate to the L4/L5 skip-aware rates."
    for field, definition in COST_FIELDS[4].items():
        frame = linked[4]
        vals = numeric_or_nan(frame[field])
        eligible_hh = household_set(frame)
        responded_hh = household_set(frame.loc[vals.notna()])
        positive_hh = household_set(frame.loc[vals.gt(0)])
        report_rows.append({
            "feature": f"L4:{field}", "feature_type": "expenditure_context", "record_level": "L4",
            "source_variable": field, "original_variable_definition": f"{definition}; NSS 80 Schedule 25.0 Block 7.",
            "eligibility_rule": "Linked hospitalisation event; blank is retained as unknown or structurally skipped.",
            "eligible_households": len(eligible_hh), "eligible_event_records": len(frame),
            "households_with_valid_responses": len(responded_hh), "valid_response_event_records": int(vals.notna().sum()),
            "households_reporting_barrier": pd.NA, "households_with_valid_answers_not_selecting_this_code": pd.NA,
            "percentage_among_eligible_respondents": pd.NA,
            "household_missingness_percentage": 100*(len(eligible_hh-responded_hh)/len(eligible_hh)) if eligible_hh else pd.NA,
            "eligible_events_with_blank_response": int(frame[field].eq("").sum()),
            "eligible_events_with_invalid_code": int((frame[field].ne("") & vals.isna()).sum()),
            "households_without_this_question_eligibility": cohort_size-len(eligible_hh),
            "unresolved_observations": 0,
            "interpretation": f"{len(positive_hh)} households have a positive amount; amount alone is not proof of unaffordability.",
        })
    for field, definition in COST_FIELDS[5].items():
        frame = linked[5]
        vals = numeric_or_nan(frame[field])
        eligible_hh = household_set(frame)
        responded_hh = household_set(frame.loc[vals.notna()])
        positive_hh = household_set(frame.loc[vals.gt(0)])
        report_rows.append({
            "feature": f"L5:{field}", "feature_type": "expenditure_context", "record_level": "L5",
            "source_variable": field, "original_variable_definition": f"{definition}; NSS 80 Schedule 25.0 Block 9.",
            "eligibility_rule": "Linked ailment-spell event; blank is retained as unknown or structurally skipped.",
            "eligible_households": len(eligible_hh), "eligible_event_records": len(frame),
            "households_with_valid_responses": len(responded_hh), "valid_response_event_records": int(vals.notna().sum()),
            "households_reporting_barrier": pd.NA, "households_with_valid_answers_not_selecting_this_code": pd.NA,
            "percentage_among_eligible_respondents": pd.NA,
            "household_missingness_percentage": 100*(len(eligible_hh-responded_hh)/len(eligible_hh)) if eligible_hh else pd.NA,
            "eligible_events_with_blank_response": int(frame[field].eq("").sum()),
            "eligible_events_with_invalid_code": int((frame[field].ne("") & vals.isna()).sum()),
            "households_without_this_question_eligibility": cohort_size-len(eligible_hh),
            "unresolved_observations": 0,
            "interpretation": f"{len(positive_hh)} households have a positive amount; amount alone is not proof of unaffordability.",
        })

    for level, field, label, definition in [
        (4, "b6i1", "hospitalisation_episodes", "Number of linked hospitalisation episodes."),
        (5, "b8i1", "ailment_spells", "Number of linked ailment spells in the last 15 days."),
    ]:
        records = linked[level]
        households = household_set(records)
        report_rows.append({
            "feature": label, "feature_type": "healthcare_utilisation", "record_level": f"L{level}",
            "source_variable": field, "original_variable_definition": definition,
            "eligibility_rule": "Valid complete household key exact-linked to L1 rural Maharashtra cohort.",
            "eligible_households": cohort_size, "eligible_event_records": len(records),
            "households_with_valid_responses": len(households), "valid_response_event_records": len(records),
            "households_reporting_barrier": pd.NA, "households_with_valid_answers_not_selecting_this_code": pd.NA,
            "percentage_among_eligible_respondents": pd.NA,
            "household_missingness_percentage": 100*(cohort_size-len(households))/cohort_size if cohort_size else pd.NA,
            "eligible_events_with_blank_response": 0, "eligible_events_with_invalid_code": 0,
            "households_without_this_question_eligibility": cohort_size-len(households),
            "unresolved_observations": 0,
            "interpretation": "No linked record is not proof of no healthcare need.",
        })

    direct_eligible = set().union(question_households["hospital_public_nonuse"]["eligible"], question_households["ailment_public_source_nonuse"]["eligible"])
    direct_responded = set().union(question_households["hospital_public_nonuse"]["responded"], question_households["ailment_public_source_nonuse"]["responded"])
    no_opportunity = cohort_size - len(direct_eligible)
    unresolved_total = sum(
        link_stats[level]["complete_key_records_not_linked_exactly"] + link_stats[level]["partial_candidates_to_incomplete_cohort_records"]
        for level in [2, 3, 4, 5, 6, 7]
    )
    report = pd.DataFrame(report_rows)
    report["households_without_any_cohort_barrier_opportunity"] = no_opportunity
    report["unresolved_observations"] = unresolved_total
    skip_report = pd.DataFrame(skip_rows)
    summary = {
        "question_households": question_households,
        "direct_barrier_eligible_households": len(direct_eligible),
        "direct_barrier_respondent_households": len(direct_responded),
        "households_without_any_direct_barrier_opportunity": no_opportunity,
        "question_events": question_events,
        "link_stats": link_stats,
        "linked": linked,
    }
    return report, summary, skip_report


def build_cohort(root: Path) -> tuple[pd.DataFrame, dict[str, int]]:
    master, feature_matrix = read_phase1(
        root / "data/processed/phase1/validated_household_master.csv.gz",
        root / "data/processed/phase1/household_feature_matrix.csv.gz",
    )
    cohort, stats = build_geographic_cohort(master)
    # The feature matrix must align row-for-row, including identifiers in the filtered domain.
    feature_cohort, _ = build_geographic_cohort(feature_matrix)
    if not cohort[HOUSEHOLD_KEY].reset_index(drop=True).equals(feature_cohort[HOUSEHOLD_KEY].reset_index(drop=True)):
        raise ReadinessError("Filtered Phase 1 master and feature matrix do not align")
    return cohort, stats


def run_barrier_readiness(root: Path, cohort: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any], pd.DataFrame]:
    linked, link_stats = prepare_linked_tables(root, cohort)
    report, summary, skip = analyze_barriers(root, cohort, linked, link_stats)
    reports = root / "reports/phase2"
    reports.mkdir(parents=True, exist_ok=True)
    safe_write(report, reports / "barrier_feature_readiness.csv")
    safe_write(skip, reports / "skip_pattern_diagnostics.csv")
    summary["linked"] = linked
    return report, summary, skip
