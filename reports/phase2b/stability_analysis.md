# Stability analysis

The comparison pre-specified a minimum cluster share of 5%; repeated 80% subsamples must achieve mean ARI >=0.70 for a stable partition. LCA additionally requires converged EM, >=5% smallest class, relative entropy >=0.60, no more than two approximate pairwise local-dependence tests at p<0.05, interpretable conditional probabilities, and repeated-sample ARI >=0.70. Silhouette is sampled at up to 350 observations using each method's own distance; it is not compared across unlike representations as a single ranking.

|model|k|silhouette|min_cluster_share|cluster_sizes_json|mean_stability_ari|sd_stability_ari|bic|aic|relative_entropy|converged|local_independence_pairs_p_lt_0_05|
|---|---|---|---|---|---|---|---|---|---|---|---|
|kmeans_proportions|2|0.40172401983641326|0.12459720730397422|{'0': 464, '1': 3260}|0.12219597598502399|0.39832897323468336||||||
|kmeans_proportions|3|0.6309306358598694|0.12164339419978518|{'0': 453, '1': 2252, '2': 1019}|0.4677632177634248|0.12167145500940584||||||
|kmeans_proportions|4|0.752401078272985|0.12432867883995703|{'0': 463, '1': 1759, '2': 1019, '3': 483}|0.6599797310561074|0.17866235343601106||||||
|kmeans_proportions|5|0.7470311168123531|0.07787325456498388|{'0': 390, '1': 1710, '2': 890, '3': 444, '4': 290}|0.7857960920630556|0.11501996805368236||||||
|kprototypes_redundant_mixed_sensitivity|2|0.3985342438326296|0.12808807733619765|{'0': 477, '1': 3247}|0.14462839429568566|0.42798627540130585||||||
|kprototypes_redundant_mixed_sensitivity|3|0.6260007684335313|0.12943071965628355|{'0': 482, '1': 2163, '2': 1079}|0.6737753201391625|0.41414514828063864||||||
|kprototypes_redundant_mixed_sensitivity|4|0.6922999489699793|0.0719656283566058|{'0': 483, '1': 1912, '2': 1061, '3': 268}|0.6205293968822965|0.03763565693592042||||||
|kprototypes_redundant_mixed_sensitivity|5|0.8182113421060058|0.07223415682062298|{'0': 475, '1': 1472, '2': 1061, '3': 269, '4': 447}|0.9115918465873232|0.08180674931865563||||||
|gower_average_linkage|2|0.5176718597744475|0.14849624060150377|{'0': 3171, '1': 553}|0.16830466499567046|0.392271004971892||||||
|gower_complete_linkage|2|0.3930399411806532|0.4806659505907626|{'0': 1934, '1': 1790}|0.5011518581336503|0.4230450797698331||||||
|gower_complete_linkage|3|0.5646663252511082|0.14312567132116005|{'0': 1934, '1': 533, '2': 1257}|0.480465083069533|0.3750304593253067||||||
|gower_clara_pam|2|0.5349375134347241|0.14849624060150377|{'0': 3171, '1': 553}|0.31455600728349836|0.3738898737321937||||||
|gower_clara_pam|3|0.6150873261440453|0.14097744360902256|{'0': 2646, '1': 553, '2': 525}|0.5752090527780755|0.3573729146663362||||||
|famd_kmeans_exploratory|2|0.4624837429171813|0.14312567132116005|{'0': 533, '1': 3191}|0.5802065316700752|0.5095869630576371||||||
|famd_kmeans_exploratory|3|0.5513404153715019|0.08512352309344791|{'0': 510, '1': 2897, '2': 317}|0.6457539398913882|0.2527634068925203||||||
|stepmix_lca_binary|3||0.11466165413533834|{'0': 427, '1': 2105, '2': 1192}|0.9737164750030693|0.023064778769733563|13310.956750773874|13205.173338921126|0.7910755536410149|True|1.0|

LCA local independence diagnostics are approximate pairwise Pearson tests. These flag residual dependence; they do not replace a formal goodness-of-fit assessment. Repeated subsampling is a stability check, not external validation. Survey-weighted descriptive prevalence and profiles do not provide design-based uncertainty.

## Final evidence summary

LCA k=3 stability: mean ARI 0.974 (SD 0.023, 5 repeated 80% samples). Overall mean max posterior: 0.906. Weighted StepMix assignment sensitivity: ARI 0.966. The k=3 class-specific conditional probabilities and weighted shares are in `lca_class_interpretations.csv`. The significant residual pair is service unavailability / facility too far (p=0.0003039, unadjusted).

## Final evidence summary

LCA k=3 stability: mean ARI 0.974 (SD 0.023, 5 repeated 80% samples). Overall mean max posterior: 0.906. Weighted StepMix assignment sensitivity: ARI 0.966. The k=3 class-specific conditional probabilities and weighted shares are in `lca_class_interpretations.csv`. The significant residual pair is service unavailability / facility too far (p=0.0003039, unadjusted).
