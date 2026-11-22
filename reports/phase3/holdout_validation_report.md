# Independent PSU-held-out validation

Five repeated approximately 25% validation splits were formed by holding out whole FSUs and stratifying by round, sample, state, sector, stratum and sub-stratum. Singleton PSU strata were retained in discovery. In each repeat, the three-class StepMix model was fit to discovery rows only; validation classes and certainty were computed with `predict_proba` without fitting on validation rows. Class ids were matched to the Phase 2B reference by the Hungarian maximum-overlap assignment before class-specific comparisons. ARI is permutation invariant.

Mean validation ARI to the Phase 2B full-sample reference: **0.966** (SD 0.024); validation mean max posterior **0.936**.

|repeat|seed|discovery_n|validation_n|discovery_psus|validation_psus|converged|iterations|hit_max_iter|mean_max_posterior_validation|validation_pct_maxpost_ge_0_70|ari_to_reference_validation|
|---|---|---|---|---|---|---|---|---|---|---|---|
|1|34117|2785|939|536|182|True|1612|False|0.9391178341591527|0.9904153354632588|0.9764950710803564|
|2|34118|2805|919|536|182|True|1763|False|0.88540591542267|0.9423286180631121|1.0|
|3|34119|2759|965|536|182|True|2059|False|0.9351731611696521|0.9730569948186528|0.9756651390575279|
|4|34120|2772|952|536|182|True|2500|True|0.9475260269243727|0.9821428571428571|0.9400773128787859|
|5|34121|2770|954|536|182|True|2500|True|0.9718317960884068|0.9716981132075472|0.9355940312125823|

Per-class discovery/validation prevalence, assigned-class posterior, conditional probabilities, and mean absolute profile deviation from the reference are in `holdout_class_validation_summary.csv`.

|class|n_mean|weighted_prevalence_mean|assigned_posterior_mean|profile_mae_mean|p_long_wait|p_quality|p_service|p_distance|
|---|---|---|---|---|---|---|---|---|
|1|108.8|0.12615394944636288|0.7948365795578131|0.01735104727079363|1.0|0.0|0.0010894063713266196|0.007726983081900672|
|2|520.6|0.587816805385919|0.997407148074517|0.046544569907153596|0.006317713460662419|0.0018424673977647896|0.15865262122330778|0.16106821957134818|
|3|316.4|0.2860292451677181|0.8819984450176246|0.01098074975549912|0.025074366587106163|1.0|0.0652074925617008|0.012745530798745543|

Discovery and validation conditional profiles and weighted class shares are in `holdout_class_profiles.csv`; household-level maximum posterior certainty is in `classification_uncertainty.csv`. The reference comparison labels come from the previously fitted full-sample solution, so these ARIs measure recovery relative to that reference, not independent external truth. The train-test separation itself is PSU-level.