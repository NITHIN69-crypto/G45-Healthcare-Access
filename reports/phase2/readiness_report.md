# Phase 2 readiness report

## Geography and keys

- india households: 139,732
- maharashtra households: 11,151
- maharashtra rural households: 5,842
- complete key households: 5,834
- incomplete key households: 8
- duplicate complete keys: 0
- Cohort incomplete-key records preserved: 8
- Exact-linked L4/L5 direct-barrier eligible households: 3,724
- Eligible households with valid answers: 3,724
- Households without an observed direct-barrier opportunity: 2,110

## Phase 1 unresolved-item review

Phase 1 preserved 854 incomplete L1 household keys. Exact complete-key matching left 857 L2, 627 L4, and 366 L6 child records unmatched. Of these, 854 L2, all 627 L4, and all 366 L6 share the other 15 key fields with incomplete L1 rows; three additional L2 keys have no partial-key candidate. No partial-key matching was applied. Other incomplete event keys remain preserved (L3 20, L5 520, L7 238). The 16 L1 records with state code 99 were retained outside Maharashtra. Complete household grain keys were unique. Phase 2 rural-only unmatched and incomplete child counts are in `rural_exact_linkage_diagnostics.csv`.

## Linkage and scope

Only exact complete household keys were linked. Rural-specific unmatched complete child keys and incomplete child keys remain unresolved; no partial-key joins were attempted. Phase 1 outputs and raw records were preserved. The primary clustering population is the complete-key rural Maharashtra households with at least one valid eligible L4/L5 public non-use response. This conditions on observed utilization and answerability and is not representative of all rural households. Non-eligible households are retained in the cohort for contextual coverage analysis.

## Weights and design

Survey weight, stratum, and PSU fields were retained. Weights are used only for descriptive prevalence/profile summaries, never as model inputs. K-Means, K-Prototypes, and single linkage do not fit NSS complex-sample design weights; weighted cluster prevalence is descriptive, not a design-based estimate with variance.
