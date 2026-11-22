# Feature analysis

Primary clustering inputs are six eligible-response barrier proportions from L4 b6i8 and L5 b8i13, plus transformed utilization, household size, monthly consumption and per-episode expenditure context, and nominal social-group and household-type categories. Imputation uses training-sample median for numeric variables, then median/IQR robust scaling clipped at ±5; nominal fields remain strings with an explicit not-observed category. IDs, geography, weights, strata, PSU, eligibility counts, and missingness flags are excluded from model inputs.

Features with absolute Spearman correlation >=0.80 are listed in `feature_redundancy.csv`. Charts are saved as `numeric_feature_distributions.svg`, `feature_missingness.svg`, and `eligibility_by_district.svg`.

## Distributions

| feature | type | observed_n | missing_pct | mean | median | mode | sd | min | max |
|---|---|---|---|---|---|---|---|---|---|
| barrier_share_service_unavailability | numeric | 3724 | 0.0 | 0.11271278175816307 | 0.0 |  | 0.29180370552472745 | 0.0 | 1.0 |
| barrier_share_quality_or_doctor_unavailability | numeric | 3724 | 0.0 | 0.2816954743847869 | 0.0 |  | 0.42437182724402467 | 0.0 | 1.0 |
| barrier_share_facility_too_far | numeric | 3724 | 0.0 | 0.06960811409321076 | 0.0 |  | 0.23833745016541608 | 0.0 | 1.0 |
| barrier_share_long_wait | numeric | 3724 | 0.0 | 0.12473935689564046 | 0.0 |  | 0.31344682308884847 | 0.0 | 1.0 |
| barrier_share_financial_constraint | numeric | 3724 | 0.0 | 0.004117436448263515 | 0.0 |  | 0.06044763772078943 | 0.0 | 1.0 |
| barrier_share_trusted_provider_preference | numeric | 3724 | 0.0 | 0.36737805397848367 | 0.0 |  | 0.46235339184099794 | 0.0 | 1.0 |
| barrier_share_other_reason | numeric | 3724 | 0.0 | 0.03974878244145161 | 0.0 |  | 0.1837541281306199 | 0.0 | 1.0 |
| log1p_hospitalisation_episodes | numeric | 3724 | 0.0 | 0.7327336945667209 | 0.6931471805599453 |  | 0.3421769757121178 | 0.0 | 2.5649493574615367 |
| log1p_ailment_spells | numeric | 3724 | 0.0 | 0.5275644813226394 | 0.6931471805599453 |  | 0.4960897873982339 | 0.0 | 2.302585092994046 |
| log1p_household_size | numeric | 3724 | 0.0 | 1.7237042344405749 | 1.791759469228055 |  | 0.39501923063616246 | 0.6931471805599453 | 3.1780538303479458 |
| log1p_monthly_consumption | numeric | 3724 | 0.0 | 9.464536774166545 | 9.489939868234607 |  | 0.5208174151274896 | 6.85751406254539 | 11.569627107839532 |
| log_hospital_total_cost_per_episode | numeric | 3325 | 10.714285714285714 | 10.076027809617681 | 10.19058195234216 |  | 1.3188169198757818 | 0.0 | 14.415994602207002 |
| log_ailment_total_cost_per_spell | numeric | 2185 | 41.3265306122449 | 6.523963357621723 | 6.68586094706836 |  | 1.6726565697189173 | 0.0 | 11.13824656087758 |
| log_hospital_transport_cost_per_episode | numeric | 3325 | 10.714285714285714 | 5.919308464624631 | 6.7464121285733745 |  | 2.584502402598584 | 0.0 | 11.002116507732017 |
| log_ailment_transport_cost_per_spell | numeric | 2185 | 41.3265306122449 | 2.436977887702505 | 0.0 |  | 2.5661717746512758 | 0.0 | 8.699681400989514 |
| social_group_category | nominal | 3724 | 0.0 |  |  | 3 |  |  |  |
| household_type_category | nominal | 3724 | 0.0 |  |  | 1 |  |  |  |

## Barrier prevalence

| feature | record_level | source_variable | eligible_households | households_with_valid_responses | households_reporting_barrier | percentage_among_eligible_respondents | household_missingness_percentage |
|---|---|---|---|---|---|---|---|
| hospital_public_nonuse:service_unavailability | L4 | b6i8 | 3061 | 3061 | 422 | 13.786344331917674 | 0.0 |
| hospital_public_nonuse:quality_or_doctor_unavailability | L4 | b6i8 | 3061 | 3061 | 907 | 29.630839594903627 | 0.0 |
| hospital_public_nonuse:facility_too_far | L4 | b6i8 | 3061 | 3061 | 217 | 7.089186540346292 | 0.0 |
| hospital_public_nonuse:long_wait | L4 | b6i8 | 3061 | 3061 | 380 | 12.414243711205488 | 0.0 |
| hospital_public_nonuse:financial_constraint | L4 | b6i8 | 3061 | 3061 | 17 | 0.5553740607644561 | 0.0 |
| hospital_public_nonuse:trusted_provider_preference | L4 | b6i8 | 3061 | 3061 | 1175 | 38.38614831754329 | 0.0 |
| hospital_public_nonuse:other_reason | L4 | b6i8 | 3061 | 3061 | 127 | 4.148970924534466 | 0.0 |
| ailment_public_source_nonuse:service_unavailability | L5 | b8i13 | 1996 | 1996 | 213 | 10.67134268537074 | 0.0 |
| ailment_public_source_nonuse:quality_or_doctor_unavailability | L5 | b8i13 | 1996 | 1996 | 613 | 30.711422845691384 | 0.0 |
| ailment_public_source_nonuse:facility_too_far | L5 | b8i13 | 1996 | 1996 | 168 | 8.41683366733467 | 0.0 |
| ailment_public_source_nonuse:long_wait | L5 | b8i13 | 1996 | 1996 | 281 | 14.07815631262525 | 0.0 |
| ailment_public_source_nonuse:financial_constraint | L5 | b8i13 | 1996 | 1996 | 3 | 0.15030060120240482 | 0.0 |
| ailment_public_source_nonuse:trusted_provider_preference | L5 | b8i13 | 1996 | 1996 | 756 | 37.875751503006015 | 0.0 |
| ailment_public_source_nonuse:other_reason | L5 | b8i13 | 1996 | 1996 | 83 | 4.158316633266533 | 0.0 |
| ailment_no_medical_advice:no_nearby_facility | L5 | b8i14 | 201 | 201 | 27 | 13.432835820895523 | 0.0 |
| ailment_no_medical_advice:facility_too_expensive | L5 | b8i14 | 201 | 201 | 12 | 5.970149253731344 | 0.0 |
| ailment_no_medical_advice:time_constraint | L5 | b8i14 | 201 | 201 | 3 | 1.492537313432836 | 0.0 |
| ailment_no_medical_advice:not_serious_enough | L5 | b8i14 | 201 | 201 | 114 | 56.71641791044776 | 0.0 |
| ailment_no_medical_advice:belief | L5 | b8i14 | 201 | 201 | 24 | 11.940298507462687 | 0.0 |
| ailment_no_medical_advice:other_reason | L5 | b8i14 | 201 | 201 | 32 | 15.92039800995025 | 0.0 |
| deceased_member_transportation_problem | L3 | b4c8 | 164 | 0 | 0 |  | 100.0 |
| L4:b7i8 | L4 | b7i8 | 4328 | 4328 |  |  | 0.0 |
| L4:b7i12 | L4 | b7i12 | 4328 | 4328 |  |  | 0.0 |
| L4:b7i13 | L4 | b7i13 | 4328 | 4328 |  |  | 0.0 |
| L4:b7i15 | L4 | b7i15 | 4328 | 4328 |  |  | 0.0 |
| L4:b7i16 | L4 | b7i16 | 4328 | 4328 |  |  | 0.0 |
| L5:b9i12 | L5 | b9i12 | 2513 | 2513 |  |  | 0.0 |
| L5:b9i13 | L5 | b9i13 | 2513 | 2513 |  |  | 0.0 |
| L5:b9i16 | L5 | b9i16 | 2513 | 2513 |  |  | 0.0 |
| L5:b9i17 | L5 | b9i17 | 2513 | 2513 |  |  | 0.0 |
| L5:b9i19 | L5 | b9i19 | 2513 | 2513 |  |  | 0.0 |
| L5:b9i20 | L5 | b9i20 | 2513 | 2513 |  |  | 0.0 |
| hospitalisation_episodes | L4 | b6i1 | 5834 | 4328 |  |  | 25.81419266369558 |
| ailment_spells | L5 | b8i1 | 5834 | 2513 |  |  | 56.92492286595817 |

Eligibility and district CSV summaries are in this report directory.
