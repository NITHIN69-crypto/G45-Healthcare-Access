# Evaluation report

Sample: 3,724 rural Maharashtra households with complete exact key and at least one valid eligible L4/L5 answer. Numeric axes: barrier_share_service_unavailability, barrier_share_quality_or_doctor_unavailability, barrier_share_facility_too_far, barrier_share_long_wait, barrier_share_financial_constraint, barrier_share_trusted_provider_preference, barrier_share_other_reason, log1p_hospitalisation_episodes, log1p_ailment_spells, log1p_household_size, log1p_monthly_consumption, log_hospital_total_cost_per_episode, log_ailment_total_cost_per_spell, log_hospital_transport_cost_per_episode, log_ailment_transport_cost_per_spell. Nominal axes: social_group_category, household_type_category. Seed: 2026. Silhouette uses a deterministic sample of up to 350 rows and the model-compatible metric (Euclidean, K-Prototypes dissimilarity, or Gower). Numeric profile separation is descriptive. Metrics across different distance measures are not directly comparable. ARI is used for repeated-sample stability, not as external validation.

| model | k | status | silhouette | silhouette_distance | cluster_count | min_cluster_size | min_cluster_share | cluster_sizes_json | profile_separation_numeric_between_total | gamma | seed | silhouette_sample_size |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| kmeans | 2 | completed | 0.16267458881384744 | euclidean | 2.0 | 794.0 | 0.21321160042964554 | {'0': 2930, '1': 794} | 0.13866286987443427 |  | 2026.0 | 350.0 |
| kprototypes | 2 | completed | 0.1583413350432358 | kprototypes | 2.0 | 794.0 | 0.21321160042964554 | {'0': 2930, '1': 794} | 0.13866286987443427 | 0.4647325753101575 | 2026.0 | 350.0 |
| kmeans | 3 | completed | 0.17468897749423384 | euclidean | 3.0 | 448.0 | 0.12030075187969924 | {'0': 2549, '1': 727, '2': 448} | 0.2268313216123293 |  | 2026.0 | 350.0 |
| kprototypes | 3 | completed | 0.16954164831510862 | kprototypes | 3.0 | 448.0 | 0.12030075187969924 | {'0': 2549, '1': 727, '2': 448} | 0.2268313216123293 | 0.4647325753101575 | 2026.0 | 350.0 |
| kmeans | 4 | completed | 0.1713795579356492 | euclidean | 4.0 | 149.0 | 0.040010741138560686 | {'0': 613, '1': 700, '2': 149, '3': 2262} | 0.2800915322553476 |  | 2026.0 | 350.0 |
| kprototypes | 4 | completed | 0.16704015965151656 | kprototypes | 4.0 | 396.0 | 0.10633727175080558 | {'0': 2216, '1': 396, '2': 448, '3': 664} | 0.2831948333869782 | 0.4647325753101575 | 2026.0 | 350.0 |
| kmeans | 5 | completed | 0.1694452779209722 | euclidean | 5.0 | 149.0 | 0.040010741138560686 | {'0': 535, '1': 637, '2': 149, '3': 2008, '4': 395} | 0.33466918732897366 |  | 2026.0 | 350.0 |
| kprototypes | 5 | completed | 0.17292004039634598 | kprototypes | 5.0 | 159.0 | 0.04269602577873254 | {'0': 346, '1': 413, '2': 159, '3': 672, '4': 2134} | 0.3047004167714049 | 0.4647325753101575 | 2026.0 | 350.0 |
| kmeans | 6 | completed | 0.19700139473222297 | euclidean | 6.0 | 137.0 | 0.03678839957035446 | {'0': 408, '1': 389, '2': 137, '3': 1829, '4': 376, '5': 585} | 0.4008151420403517 |  | 2026.0 | 350.0 |
| kprototypes | 6 | completed | 0.1909632328783669 | kprototypes | 6.0 | 145.0 | 0.03893662728249194 | {'0': 314, '1': 392, '2': 145, '3': 622, '4': 1843, '5': 408} | 0.37594756297958454 | 0.4647325753101575 | 2026.0 | 350.0 |
| kmeans | 7 | completed | 0.211207286852639 | euclidean | 7.0 | 137.0 | 0.03678839957035446 | {'0': 311, '1': 383, '2': 137, '3': 1589, '4': 371, '5': 536, '6': 397} | 0.4439564033123833 |  | 2026.0 | 350.0 |
| kprototypes | 7 | completed | 0.2027286238339117 | kprototypes | 7.0 | 137.0 | 0.03678839957035446 | {'0': 309, '1': 373, '2': 137, '3': 538, '4': 394, '5': 1590, '6': 383} | 0.4439399046463478 | 0.4647325753101575 | 2026.0 | 350.0 |
| kmeans | 8 | completed | 0.20560932409323918 | euclidean | 8.0 | 136.0 | 0.036519871106337275 | {'0': 290, '1': 362, '2': 136, '3': 1153, '4': 535, '5': 497, '6': 370, '7': 381} | 0.4806492471873981 |  | 2026.0 | 350.0 |
| kprototypes | 8 | completed | 0.1974255731224086 | kprototypes | 8.0 | 136.0 | 0.036519871106337275 | {'0': 285, '1': 363, '2': 136, '3': 498, '4': 369, '5': 1159, '6': 384, '7': 530} | 0.48064295061972034 | 0.4647325753101575 | 2026.0 | 350.0 |
| gower_single_linkage | 2 | completed | 0.12595049256638696 | gower | 2.0 | 1.0 | 0.0002685284640171858 | {'0': 3723, '1': 1} | 0.0002255575160015348 |  | 2026.0 | 350.0 |
| gower_single_linkage | 3 | completed | 0.07583961565515315 | gower | 3.0 | 1.0 | 0.0002685284640171858 | {'0': 3722, '1': 1, '2': 1} | 0.0007015612068685746 |  | 2026.0 | 350.0 |
| gower_single_linkage | 4 | completed | 0.0697943955047451 | gower | 4.0 | 1.0 | 0.0002685284640171858 | {'0': 3721, '1': 1, '2': 1, '3': 1} | 0.00156168809797517 |  | 2026.0 | 350.0 |
| gower_single_linkage | 5 | completed | 0.05150105833709213 | gower | 5.0 | 1.0 | 0.0002685284640171858 | {'0': 3720, '1': 1, '2': 1, '3': 1, '4': 1} | 0.0019248048945412592 |  | 2026.0 | 350.0 |
| gower_single_linkage | 6 | completed | 0.0012612964729080923 | gower | 6.0 | 1.0 | 0.0002685284640171858 | {'0': 3719, '1': 1, '2': 1, '3': 1, '4': 1, '5': 1} | 0.002520262361188803 |  | 2026.0 | 350.0 |
| gower_single_linkage | 7 | completed | -0.023707423954876506 | gower | 7.0 | 1.0 | 0.0002685284640171858 | {'0': 3718, '1': 1, '2': 1, '3': 1, '4': 1, '5': 1, '6': 1} | 0.0029230185654824815 |  | 2026.0 | 350.0 |
| gower_single_linkage | 8 | completed | -0.058653574700499485 | gower | 8.0 | 1.0 | 0.0002685284640171858 | {'0': 3717, '1': 1, '2': 1, '3': 1, '4': 1, '5': 1, '6': 1, '7': 1} | 0.0030349686879110414 |  | 2026.0 | 350.0 |
| hdbscan |  | skipped: optional package 'hdbscan' is not installed |  |  |  |  |  |  |  |  |  |  |

Median imputation was compared with mean imputation at each model's best stability-screened k; ARI and silhouette results are in `imputation_sensitivity.csv`. Feature-level weighted comparisons for the top k=3 K-Means/K-Prototypes candidates are in `exploratory_cluster_profiles.csv`; both are unstable and not valid final typologies. HDBSCAN status is reported in the comparison table.

## Defensible solution

No solution met the prespecified internal screen (minimum cluster share >=5%, mean repeated-sample ARI >=0.60, and silhouette >=0.05). Do not use these exploratory partitions as stable barrier typologies.
