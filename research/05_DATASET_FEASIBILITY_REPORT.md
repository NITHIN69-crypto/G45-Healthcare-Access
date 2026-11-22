# 05 — Dataset feasibility report

## Finding

**Feasible for an exploratory, survey-aware study of reported healthcare access barriers, with significant scope limits and data-integrity work required before implementation.** The strongest directly observed barrier items are conditional reasons tied to reported illness, non-use of government sources, hospitalisation, and maternal care. This is not a complete measurement of geographic healthcare accessibility for every household.

## Directly available features

- **Location and survey design:** state, district code, rural/urban sector, FSU/strata/sub-round identifiers, household key, sampling multipliers/weight and design metadata.
- **Household context:** household size, social group, household type, usual monthly consumption expenditure and insurance premium; the member file adds age, sex, education, chronic/communicable ailment reports and health-financing scheme coverage.
- **Reported care use and barriers:** hospitalisation, facility/provider type, reasons for not using public facilities (including distance, service/doctor availability, quality, waiting, financial constraint), reasons for not seeking advice (including no nearby facility, expense and time constraint), and for deceased cases a transportation problem as a reason for non-hospitalisation.
- **Financial burden / use:** medical, non-medical and transport expenses, reimbursement, major financing source, service received free/partly free, and treatment location category/state.
- **Maternal services:** source/type of prenatal/postnatal care, delivery setting, attendant and related expenditures.

## Missing for a full access-barrier model

No household coordinates, distance/time-to-facility, route/road condition, transport availability or fare (only recorded transport expenses in selected care episodes), facility inventory/capacity/staffing/hours/drug availability, or independently measured facility quality is present. Facility distance/quality barriers are respondent-reported categories among eligible episodes, not objective measures. There is no direct standard household-level unmet-need measure for households with no reported ailment/use.

## Suitability and constraints

- The 5,842 Maharashtra rural household rows support an initial state-level rural analysis; the observed sample contains 34 distinct Maharashtra district codes. They are survey sample counts, not estimates. District-level clustering/profile estimates need domain-specific effective sample sizes and design-based uncertainty. The project should avoid asserting coverage of all current districts until the official district-code list is mapped and missing district codes explained.
- Household pattern construction requires documented aggregation of member/spell/event records to household level. Because many barrier questions are conditional, preserve exposure/eligibility denominators and distinguish “not asked/not applicable” from “no barrier”.
- Survey weights are multiplier/100 as specified by the data-user README. The sample design document describes stratification and multistage selection; estimates should respect weights and account for strata/FSU clustering. Ordinary row percentages or unweighted prevalence are descriptive of the sample only.
- The study is cross-sectional and self-reported. It supports descriptive grouping and association, not causal conclusions, diagnosis, or prediction.

## Integrity and technical issues

1. Household-key orphans: 857 distinct L2 household keys, 627 L4 keys and 366 L6 keys are absent from L1. This blocks a clean, validated household-level event aggregation. The pattern recurs across these tables; preserve all rows and inspect the corresponding source records/official files before joining.
2. `st == "99"` occurs in a small set of records (16 L1); code 99 is not in the supplied state-code list. Quarantine for review, do not silently map it.
3. The two STATA archives are identical and redundant, as confirmed by identical SHA-256 and member CRC metadata.
4. Blanks include structural skips; missingness must be interpreted against questionnaire routing, response codes and field definitions.
5. The README's key illustrations did not extract as text, but the Excel data layout provides the common key fields.

## Supplementary data likely needed

To model objective spatial access, add authoritative geocoded public-facility data with facility type, operational status, staffing/services and a clear reference date; household or sampled-village/FSU geography at an approved privacy-safe resolution; and road/route/travel-time or transport-network data. Potential sources include Maharashtra NHM/Health Department facility registries, official facility directories/HMIS or government geospatial layers, Census village/location crosswalks, and an appropriate public road network. Availability, licensing, date alignment and geographic joinability must be verified before selecting a source. Supplementation does not replace reported barriers; it enables comparison of perceived and objective access.

## Recommendation

Proceed only after a focused source-data integrity review of orphan household keys and code-99 records. Then define a household feature schema with eligibility denominators and weighted descriptive statistics. Keep the primary analysis framed as **reported healthcare access barrier profiles among households with eligible observed health-care episodes** unless a defensible broader unmet-need measure is constructed.
