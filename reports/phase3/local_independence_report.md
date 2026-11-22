# Local independence diagnostics

Posterior-weighted 2×2 expected counts were computed under within-class conditional independence, then compared with observed joint tables using a one-degree-of-freedom Pearson bivariate residual diagnostic. Bonferroni-adjusted values are included. This is a residual diagnostic and not a direct-effect model fit or likelihood-ratio test.

|indicator_1|indicator_2|observed_joint_11|expected_joint_11|bvr_pearson_x2|p_value|p_bonferroni|
|---|---|---|---|---|---|---|
|barrier_reported_service_unavailability|barrier_reported_facility_too_far|37|61.10768330459157|13.045986986247033|0.00030393494625948083|0.003039349462594808|
|barrier_reported_facility_too_far|barrier_reported_financial_constraint|1|2.4738924894922545|1.016819730168621|0.31327456767569417|1.0|
|barrier_reported_service_unavailability|barrier_reported_financial_constraint|2|3.625441194319756|0.9062478254821488|0.3411119450604129|1.0|
|barrier_reported_long_wait|barrier_reported_financial_constraint|1|1.3876613759489347|0.11714780157006484|0.7321487559654523|1.0|
|barrier_reported_facility_too_far|barrier_reported_long_wait|31|29.75181332149962|0.061019674150057504|0.8048915024547008|1.0|
|barrier_reported_quality_or_doctor_unavailability|barrier_reported_financial_constraint|2|1.9097858833283143|0.004747623822465842|0.945066828154093|1.0|
|barrier_reported_quality_or_doctor_unavailability|barrier_reported_long_wait|82|81.56395767280964|0.0029879022912601303|0.9564079765382019|1.0|
|barrier_reported_service_unavailability|barrier_reported_long_wait|35|34.85047397025203|0.0007357163379125267|0.9783607596156194|1.0|
|barrier_reported_quality_or_doctor_unavailability|barrier_reported_facility_too_far|41|41.0828491976481|0.00019962288892998127|0.9887272265071898|1.0|
|barrier_reported_service_unavailability|barrier_reported_quality_or_doctor_unavailability|139|139.01651545923943|3.001262149681295e-06|0.9986177334138886|1.0|

The facility-too-far removal sensitivity converged=False, BIC=11163.44, ARI to reference=0.924. Dropping an indicator changes the measured construct and information-criterion dimension, so it is a diagnostic only. Service unavailability and distance may reflect correlated local facility constraints; this can blur interpretation of the diffuse class and makes strict local independence unresolved. No indicator was silently removed.
