# Phase 3 final research evaluation

## Decision gate: B — promising model requiring additional validation or refinement

The completed experiments provide genuine PSU-held-out internal validation over 5 repeats and an explicit local-dependence diagnostic. Mean holdout ARI to the Phase 2B reference is 0.966; mean validation maximum posterior is 0.936. The five-class K-Means cross-check has ARI 0.678 against LCA k=3 and is only a different-method profile check.

The Phase 2B names remain provisional, not operational: class 1 can be described as long-wait predominant; class 3 as quality/doctor-unavailability predominant; class 2 as a diffuse profile with no dominant item. `final_class_statistics.csv` separates fitted LCA item-response probabilities from weighted observed response rates among hard-assigned households and includes reference posterior certainty. Weighted prevalence intervals are in `class_prevalence_with_psu_bootstrap.csv`.

|class|indicator|n|weighted_prevalence|reference_mean_max_posterior|model_conditional_response_probability|observed_conditional_response_probability|
|---|---|---|---|---|---|---|
|1|service_unavailability|427|0.13015199590901103|0.7628786530510318|1e-15|0.0|
|1|quality_or_doctor_unavailability|427|0.13015199590901103|0.7628786530510318|0.07005763253841232|0.0|
|1|facility_too_far|427|0.13015199590901103|0.7628786530510318|0.023011658582749207|0.0|
|1|long_wait|427|0.13015199590901103|0.7628786530510318|0.9999999997895671|1.0|
|1|financial_constraint|427|0.13015199590901103|0.7628786530510318|0.00032352173294716185|0.0|
|2|service_unavailability|2105|0.5750163158905252|0.9917163263539935|0.19203492915636175|0.17367130101981812|
|2|quality_or_doctor_unavailability|2105|0.5750163158905252|0.9917163263539935|0.10022477735426755|0.011087730524908452|
|2|facility_too_far|2105|0.5750163158905252|0.9917163263539935|0.13092714429382496|0.16454674433731722|
|2|long_wait|2105|0.5750163158905252|0.9917163263539935|0.0673578804432727|0.00917521784783355|
|2|financial_constraint|2105|0.5750163158905252|0.9917163263539935|0.007877647811637994|0.005352336284644366|
|3|service_unavailability|1192|0.29483168820046374|0.8059453809438372|0.09579965229690211|0.05787610210136947|
|3|quality_or_doctor_unavailability|1192|0.29483168820046374|0.8059453809438372|0.9999996605244501|1.0|
|3|facility_too_far|1192|0.29483168820046374|0.8059453809438372|0.009348411049303451|0.0|
|3|long_wait|1192|0.29483168820046374|0.8059453809438372|0.0415414405670207|0.030364342264630632|
|3|financial_constraint|1192|0.29483168820046374|0.8059453809438372|1.0324015356993194e-05|0.0|

|class|weighted_prevalence_mean|assigned_posterior_mean|profile_mae_mean|p_long_wait|p_quality|
|---|---|---|---|---|---|
|1|0.12615394944636288|0.7948365795578131|0.01735104727079363|1.0|0.0|
|2|0.587816805385919|0.997407148074517|0.046544569907153596|0.006317713460662419|0.0018424673977647896|
|3|0.2860292451677181|0.8819984450176246|0.01098074975549912|0.025074366587106163|1.0|

Critical outstanding items: residual service-unavailability/distance dependence; discovery-only class count comparison and no independent ground truth; full design-based uncertainty of model parameters/classes is not available from StepMix; external NSS75 microdata validation was not run. Therefore gate A is premature. Gate C is not supported because the PSU-held-out experiments can recover the provisional patterns, subject to detailed CSV review.

Phase 3 did not develop a production classifier or assign labels to the 2,110 households without eligible observed responses. Preserve Phase 1 and Phase 2B artifacts. Review the holdout, model-selection and local-dependence tables before any production-model phase.
