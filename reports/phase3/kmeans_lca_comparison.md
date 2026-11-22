# K-Means and LCA cross-check

K-Means k=5 on the Phase 2B proportion representation is linked by exact household key. The five-cluster solution is compared against LCA k=3 through assignments, weighted barrier-response profiles and cluster prevalence. The silhouette statistic is not treated as independent validation of LCA.

Adjusted Rand Index (K-Means 5 vs LCA 3): **0.678**.

|kmeans_class|n|prevalence|weighted_prevalence|p_service_unavailability|p_quality_or_doctor_unavailability|p_facility_too_far|p_long_wait|p_financial_constraint|
|---|---|---|---|---|---|---|---|---|
|0|390|0.10472610096670247|0.09888374181517673|1.0|0.041600733535102616|0.008093657881104223|0.024476201465969613|0.0008624819788888116|
|1|1710|0.45918367346938777|0.47785029619540975|0.009187027524791454|0.007958875739628125|0.18601672116663576|0.0056977584819621376|0.00600332919130152|
|2|890|0.23899033297529537|0.2577725188830452|0.0018939059639445006|1.0|0.0005470928457390437|0.0003330151545765641|0.0|
|3|444|0.11922663802363051|0.13285361278417898|0.002846416466019716|0.021664278216911317|0.00155889215440846|1.0|0.000152114703938802|
|4|290|0.07787325456498388|0.03263983032218924|0.39177352303022916|1.0|0.1403333361973989|0.192949448515621|0.003170777092382658|

The cross-tab shows 418/427 long-wait LCA class 1 households in displayed K-Means cluster 4 (source id 3), and 888/1,192 quality-predominant LCA class 3 households in displayed cluster 3 (source id 2). The diffuse LCA class 2 is split mainly across the K-Means service and distance clusters; K-Means also isolates a mixed quality/service cluster. Thus the numerical cross-check recovers the long-wait and quality patterns but partitions the diffuse population differently and at finer granularity. ARI 0.678 indicates partial, not one-to-one, agreement. The cross-tab displays one-based ids; source K-Means assignment ids are zero-based. The silhouette statistic is not treated as independent LCA validation.
