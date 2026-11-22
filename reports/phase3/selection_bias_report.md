# Selection and analysis-population bias

The cohort contains 5,842 rural Maharashtra households; 5,834 have complete household keys, 8 do not, 3,724 enter the eligible clustering population, and 2,110 complete-key records have no observed eligible response opportunity. Included/excluded comparisons below use variables retained in the Phase 2 feature table. Weighted summaries use the NSS multiplier as descriptive weighting; they are not design-based tests.

|population|variable|n|unweighted_mean|weighted_mean|
|---|---|---|---|---|
|included|household_size_numeric|3724|5.043501611170784|4.5450439736151145|
|included|monthly_household_consumption_numeric|3724|14630.63963480129|13606.66844771628|
|included|hospitalisation_episode_count|3724|1.2081095596133191|0.5110210687029367|
|included|ailment_spell_count|3724|0.9261546723952739|1.2468202687325753|
|included|current_member_count|3724|5.051288936627283|4.556039174143716|
|included|deceased_member_count|3724|0.03678839957035446|0.022064033266706595|
|complete_key_no_eligible_response|household_size_numeric|2110|4.643127962085308|3.986103473987651|
|complete_key_no_eligible_response|monthly_household_consumption_numeric|2110|12585.704739336494|12459.994307097404|
|complete_key_no_eligible_response|hospitalisation_episode_count|2110|0.5255924170616114|0.04996652508789777|
|complete_key_no_eligible_response|ailment_spell_count|2110|0.1962085308056872|0.1803811897811079|
|complete_key_no_eligible_response|current_member_count|2110|4.645023696682465|3.986284529489027|
|complete_key_no_eligible_response|deceased_member_count|2110|0.013744075829383886|0.0037258835672748175|
|incomplete_key|household_size_numeric|8|3.75|2.3914468506600293|
|incomplete_key|monthly_household_consumption_numeric|8|10644.125|8461.679037188549|

Geographic and categorical distributions (district, social group, household type and stratum) are in `selection_bias_categories.csv`. The barrier model is selected conditional on observed eligible hospitalization/outpatient non-use and complete exact keys. Classifying the 2,110 out-of-scope records as barrier-free would be invalid; the 8 incomplete-key rows remain unresolved. Applying this typology outside its analytical population requires new indicators or an explicit missing/eligibility model and a separate validation study.
