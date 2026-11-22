# Final methodology recommendation

## Decision gate: A — a defensible, bounded-scope solution is identified

Do not advance directly to Phase 3 or use the household labels as final operational results. The Phase 2B evidence supports a provisional, interpretable typology for the selected analysis population, subject to independent validation. The typology applies only to rural Maharashtra households with complete exact keys and at least one valid eligible L4/L5 public-nonuse reason response (n=3,724). It does not classify the 2,110 complete-key households with no observed eligible response opportunity or the 8 unresolved incomplete-key records. Those households are not treated as barrier-free.

## Main evidence

StepMix binary LCA selected k=3 among converged models with a minimum hard class share >=5%. BIC=13310.96, AIC=13205.17, SABIC=13396.72, relative entropy=0.791; all 3 classes exceed 11% of the sample. k=2 converged but had higher BIC (13354.27); k=4 had a slightly lower AIC (13197.43) but did not converge by 2,500 iterations and had a higher BIC, so it was not retained. The 3-class fit used 10 initializations, converged in 1707 iterations, and its repeated 80% subsample ARI was 0.974 (SD 0.023; 5/5 runs converged). Mean maximum posterior probability across assigned households was 0.906.

Class interpretation is based on conditional probabilities and weighted profiles after fitting:

|lca_class|interpretation_after_profile_review|household_count|unweighted_prevalence_pct|weighted_prevalence_pct|mean_max_posterior|P(service unavailability)|P(quality/doctor unavailability)|P(facility too far)|P(long wait)|P(financial constraint)|
|---|---|---|---|---|---|---|---|---|---|---|
|1|long wait-predominant reported pattern|427|11.466165413533835|13.015199590901101|0.7628786530510318|1e-15|0.07005763253841232|0.023011658582749207|0.9999999997895671|0.00032352173294716185|
|2|diffuse multi-reason reported pattern; no single conditional probability dominates|2105|56.525241675617615|57.501631589052515|0.9917163263539935|0.19203492915636175|0.10022477735426755|0.13092714429382496|0.0673578804432727|0.007877647811637994|
|3|quality/doctor unavailability-predominant reported pattern|1192|32.00859291084855|29.483168820046373|0.8059453809438373|0.09579965229690211|0.9999996605244501|0.009348411049303451|0.0415414405670207|1.0324015356993194e-05|

One of ten approximate pairwise local-independence checks remained significant: service unavailability with facility too far (Pearson X²=13.05, p=0.0003039; unadjusted). This is a relevant residual dependence and requires validation.

A numerical cross-check also supports the pattern structure: 5-class K-Means on the five response proportions had silhouette 0.747, minimum cluster share 7.8%, and mean repeated-sample ARI 0.786 (SD 0.115). Cluster profiles were strongly differentiated on service availability, quality/doctor availability, and long wait. The 5-class profiles are in `kmeans_k5_barrier_profiles.csv`. Gower CLARA/PAM k=3 had silhouette 0.615 but ARI 0.575; average/complete linkage were less stable. K-Prototypes and FAMD had stronger scores in some settings but combine proportion and presence representations of the same responses, so they are sensitivity analyses with potential double-counting and are not the primary evidence.

## K-Means proportion profile check

|cluster_id|household_count|unweighted_prevalence_pct|weighted_prevalence_pct|dominant_barrier_share|dominant_barrier_mean_share|
|---|---|---|---|---|---|
|0|390|10.472610096670246|9.888374181517673|service_unavailability|0.9423435150089361|
|1|1710|45.91836734693877|47.78502961954098|facility_too_far|0.17587404214008767|
|2|890|23.899033297529538|25.777251888304516|quality_or_doctor_unavailability|0.9988547940574948|
|3|444|11.92266380236305|13.285361278417898|long_wait|0.9804355764418662|
|4|290|7.7873254564983885|3.263983032218924|quality_or_doctor_unavailability|0.5057803586720913|

The five-class K-Means solution is a cross-check, not the preferred model-based class assignment. Its smallest cluster is 7.8% unweighted but 3.3% weighted, illustrating why unweighted and survey-weighted prevalence must both be shown. The 3-class LCA weighted shares are in `lca_class_interpretations.csv`; assignments and posterior probabilities are saved separately under `artifacts/phase2b`.

## Selection and limits

Included households had more observed hospitalisation and ailment activity than other rural records; weighted mean household size was 4.55 vs 3.98, monthly consumption Rs. 13,607 vs Rs. 12,438, hospitalisation episodes 0.51 vs 0.05, and ailment spells 1.25 vs 0.18. The analysis is conditioned on care episodes, exact-key completeness, and answerability, so classes do not represent all rural households. The household survey reason codes identify reported non-use reasons, not objective facility access. Direct financial-constraint reports are rare (19 of 3,724; 0.51%); monetary expenditure alone was not treated as affordability hardship. L3 transportation item b4c8 had no valid responses in the rural cohort.

Clustering itself was unweighted. StepMix accepts per-household `sample_weight`; the weighted-fit sensitivity retained similar assignments (ARI=0.966). This is not full complex-survey estimation and does not account for PSU/strata variance. Other algorithms use survey weights only in descriptive profiles.

Before Phase 3, validate the 3-class LCA and 5-class proportion patterns on an independent sample or other survey rounds, examine the service-unavailability/facility-too-far residual dependence, and assess survey-design-aware uncertainty. Additional needed data include explicit unmet need among non-seekers, reason-specific multi-select responses, direct affordability hardship, objective travel time/distance and facility/service availability, and repeated observations.

StepMix method and missing-data reference: [official tutorials](https://stepmix.readthedocs.io/en/latest/tutorials.html), [API](https://stepmix.readthedocs.io/en/latest/api.html), and [Morin et al. (2025), Journal of Statistical Software](https://www.jstatsoft.org/article/view/v113i08). StepMix supports `binary_nan`/`categorical_nan`, but the 2,110 excluded households have structural lack of eligible barrier opportunity; they were not passed as all-missing rows or assigned latent classes.
