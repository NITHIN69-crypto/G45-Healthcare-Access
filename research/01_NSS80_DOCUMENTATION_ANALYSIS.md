# 01 — NSS 80th Round documentation analysis

**Survey:** Household Social Consumption: Health, Schedule 25.0, NSS 80th Round (January–December 2025).  
**Sources inspected:** all eight files in `data/documentation/`; PDFs text-extracted, DOCX paragraphs/tables extracted, and both Excel workbooks read sheet-by-sheet. Original documents were not edited.

## What the documents establish

- The data user note describes a survey for morbidity, outpatient and inpatient care use, public/private provider use and expenditures, health financing coverage, and maternal care. It warns that perceived ailments may be over/under-reported or misclassified. Rural/urban status follows domicile, not treatment location. Insurance is a single-response item, so multiple simultaneous schemes are not represented. Auxiliary characteristics should not be used alone to estimate population totals.
- The README and data layout identify seven level-wise unit-record files corresponding to seven levels and eleven schedule blocks. These are record types at different levels of the same survey, not independent samples. The seven files are supplied with multiplier fields; the user note says use `mult / 100` as final weight when all sub-rounds are combined.
- The official data layout defines the common household key fields: `rnd, sch, fsu, samp, sec, st, nssreg, dist, strm, sstrm, subrnd, sro, suno, sd, sss, hhd`. Individual-level rows add a person serial (`b3c1` for current-person level; deceased-person serial `b4c1` starts at 91); event rows carry their own serials and in several cases a member serial. Retain identifiers as strings so leading zeros are preserved.
- The state-code sheet assigns `27` to Maharashtra. Schedule 0.0 and Schedule 25.0 define sector `1` as rural and `2` as urban. The state code is also documented as the first two digits of NSS region in the layout.
- The sample design is multistage and stratified. District is a basic geographic stratum, villages/urban blocks (or sub-units) are FSUs, and sampled households are ultimate-stage units. Eight households were planned per FSU, within second-stage strata. Estimates require the survey weights and survey design; raw row proportions are not automatically population estimates.

## Data-level map

| File/level | Schedule blocks | Record grain | Core linkage |
|---|---|---|---|
| L1 | 1, 2, 5 | Household characteristics | Common household key; one row per key in observed CSV |
| L2 | 3A/3B | Current household member | Household key + `b3c1` person serial |
| L3 | 4 | Deceased former member | Household key + `b4c1` (serials start at 91) |
| L4 | 6, 7 | Hospitalisation episode | Household key + episode serial `b6i1`; member reference `b6i2` |
| L5 | 8, 9 | Ailment spell | Household key + spell serial `b8i1`; member reference `b8i2` |
| L6 | 10 | Vaccination event | Household key + vaccine serial `b10i1`; member reference `b10i2` |
| L7 | 11 | Pregnancy/maternal-care event | Household key + member `b11c1` and pregnancy serial `b11c3` |

## Healthcare access content and codebook

The schedule and code workbook document perceived reasons for not receiving/not using care. Examples include facility too far, transportation problem, service unavailable, unsatisfactory quality or absent doctor, long wait, financial constraints, no neighbourhood facility, and inability to wait due to work/domestic engagement. L4 and L5 also record provider/facility type, where treatment took place, transport expenditure, total expenditure fields and insurance reimbursement. L2 carries insurance-scheme coverage.

These are useful direct indicators of experienced or reported access barriers. They do **not** provide objective household-to-facility distances, travel times, road/transport availability, local facility inventories, facility staffing/capacity, or a direct measure of local service quality. Many questions are conditional on illness or care-seeking/hospitalisation and are not asked of every household. An empty field can therefore mean not applicable/skipped as well as missing; decode using the schedule and skip logic, never blanket-impute blanks as negative answers.

## Usage and methodological cautions

- The source terms specify public-use microdata conditions; follow the downloaded note and portal terms. Do not publish raw microdata or send records externally.
- The survey is cross-sectional and reports perceived/observed use, not causal effects or clinical diagnoses.
- Interpret district estimates with design weights and uncertainty; some district-sector cells may be small.
- Household profiles should aggregate person/event responses with explicit rules and preserve denominators (eligible, asked, answered). Household-level access pattern claims cannot be treated as a direct measure of all households' needs without handling skip patterns and no-care/no-need cases.

## Evidence limitations

The extracted README text includes blank areas where its primary-key illustrations appear to have been embedded as non-text figures. The same household/member linkage fields are, however, explicitly recoverable from the Excel layout. The extracted instructions and schedule/codebook were inspected for survey design, concepts, record identifiers and barrier response codes. The source microdata checks still show orphan keys; see the feasibility report.

