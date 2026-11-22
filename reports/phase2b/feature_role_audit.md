# Feature role audit

## Existing Phase 2 matrix

All 17 existing clustering columns are audited in `feature_audit.csv` with source fields, definition, role, denominator, missingness, distribution, variance and strongest numeric/categorical association. Proportions are computed from valid exact-linked eligible L4 b6i8 and L5 b8i13 responses. The original seven categories comprise five direct access/affordability reasons, code 6 trusted-provider preference and code 9 unspecified other reason. The preference code is a care-seeking choice, not itself proof of an access barrier; code 9 is uninterpretable. They remain in full response summaries but are not core barrier axes.

## Feature roles

**Core barriers:** service unavailability (L4/L5 code 1), quality or doctor unavailable/unsatisfactory quality (code 2), facility too far (code 3), long wait (code 4), and explicit financial constraint (code 5). Affordability is represented only by direct financial constraint responses. Raw medicine, treatment, transport, household consumption, and per-episode expenditures are contextual cost measures, not direct affordability hardship. L5 b8i14 code 2 (‘too expensive’) and code 1 (‘no nearby facility’) are direct reasons in the no-medical-advice skip branch, but only 201 households have those valid observations; they are kept as a separate descriptive branch and excluded from the core models. L3 b4c8 is a narrow deceased-member item and has no valid rural responses.

**Context only:** household size; utilization; monthly consumption; total and transport costs per episode/spell; nominal social group and household type. These were excluded from all primary Phase 2B barrier-only fits and used only for weighted profile comparisons.

**Representations:** event-response shares (continuous 0–1) were compared with five household ever-reported indicators (0/1). A zero indicator is valid non-selection among answered eligible events; missing and structurally ineligible households were not changed to zero. The eligible fit has 3,724 complete households; the 2,110 complete-key households with no eligible response and 8 incomplete-key households are outside the fit. Counts and skip eligibility remain in Phase 2 reports.

## Distribution and redundancy

|feature|representation|observed_n|missing_n|variance|mean|positive_households|positive_pct|
|---|---|---|---|---|---|---|---|
|barrier_share_service_unavailability|household proportion|3724|0|0.085126537519681|0.11271278175816307|553|14.849624060150376|
|barrier_share_quality_or_doctor_unavailability|household proportion|3724|0|0.18004308807858313|0.2816954743847869|1235|33.16326530612245|
|barrier_share_facility_too_far|household proportion|3724|0|0.05678948646173045|0.06960811409321076|331|8.88829215896885|
|barrier_share_long_wait|household proportion|3724|0|0.09822252827535533|0.12473935689564046|560|15.037593984962406|
|barrier_share_financial_constraint|household proportion|3724|0|0.003652935725329384|0.004117436448263515|19|0.5102040816326531|
|barrier_reported_service_unavailability|household presence/absence|3724|0|0.12644510712872406|0.14849624060150377|553|14.849624060150376|
|barrier_reported_quality_or_doctor_unavailability|household presence/absence|3724|0|0.22165243648479796|0.33163265306122447|1235|33.16326530612245|
|barrier_reported_facility_too_far|household presence/absence|3724|0|0.0809827478393698|0.08888292158968851|331|8.88829215896885|
|barrier_reported_long_wait|household presence/absence|3724|0|0.12776301656396633|0.15037593984962405|560|15.037593984962406|
|barrier_reported_financial_constraint|household presence/absence|3724|0|0.00507600999583507|0.00510204081632653|19|0.5102040816326531|

Binary indicators are evaluated as a separate representation. K-Prototypes and FAMD use both the continuous shares and binary indicators only as a sensitivity experiment; those two blocks describe the same underlying answers and may double-count them. No household IDs, weights, strata, PSU or district were model inputs.
