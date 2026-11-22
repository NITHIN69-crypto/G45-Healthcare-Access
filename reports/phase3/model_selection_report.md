# LCA model selection

Models with 1–5 classes were fit in the first PSU-held-out discovery sample, with 10 initializations and identical five binary response indicators. Information criteria are unweighted likelihood criteria. Multiple starts are within each StepMix fit; repeated holdout k=3 runs provide split-sample variability. Class count is not chosen by BIC alone.

|k|discovery_n|log_likelihood|aic|bic|relative_entropy|mean_max_posterior_discovery|min_class_share|class_sizes|converged|iterations|n_init|
|---|---|---|---|---|---|---|---|---|---|---|---|
|1|2785|-5026.277782967127|10062.555565934254|10092.21558169606||1.0|1.0|[2785]|True|2|10|
|2|2785|-4951.219584865084|9924.439169730167|9989.691204406143|0.9548191757179643|0.9933292854794242|0.3181328545780969|[1899, 886]|True|956|10|
|3|2785|-4910.690251533579|9855.380503067157|9956.2245566573|0.8388243099196591|0.9358645836187528|0.12351885098743268|[882, 344, 1559]|True|1676|10|
|4|2785|-4904.709965913635|9855.41993182727|9991.856004331581|0.864939535224203|0.9158737847420546|0.12351885098743268|[352, 344, 795, 1294]|False|2500|10|
|5|2785|-4902.932811432511|9863.865622865022|10035.893714283502|0.7391060330696901|0.8676062528563961|0.01400359066427289|[795, 39, 370, 1236, 345]|False|2500|10|

Separate single-start k=3 fits across five random seeds on the same discovery sample:

|start|seed|log_likelihood|aic|bic|relative_entropy|mean_max_posterior|class_sizes_aligned_to_reference|converged|iterations|hit_max_iter|ari_to_first_start|
|---|---|---|---|---|---|---|---|---|---|---|---|
|1|34417|-4910.690251651739|9855.380503303479|9956.224556893621|0.8388242281849434|0.9358645778896635|[344, 1559, 882]|True|1794|False|1.0|
|2|34418|-4910.690251765611|9855.380503531222|9956.224557121364|0.8388241524615742|0.9358645732414277|[344, 1559, 882]|True|1831|False|1.0|
|3|34419|-4910.690251727352|9855.380503454704|9956.224557044847|0.8388241890659525|0.935864577831761|[344, 1559, 882]|True|1625|False|1.0|
|4|34420|-4910.690251757487|9855.380503514974|9956.224557105117|0.8388241579010792|0.9358645735948162|[344, 1559, 882]|True|1797|False|1.0|
|5|34421|-4910.690251776298|9855.380503552597|9956.22455714274|0.8388241457832452|0.9358645729395433|[344, 1559, 882]|True|1758|False|1.0|

For k=3 the discovery BIC is lowest; AIC is effectively tied between k=3 and k=4 (difference <0.1), while k=4 and k=5 did not converge by 2,500 iterations in the grid. k=5 also contains a very small class. In repeated validation fits, splits that reach the iteration ceiling are flagged even if StepMix marks the final state converged. These results favor k=3 provisionally but do not settle class count by BIC alone. The five repeated validation splits froze k=3; they test its recovery rather than re-selecting k independently in every split. Candidate parameter estimates: `model_selection_conditional_probabilities.csv`.
