# Stability report

Repeated 80% subsampling compares assignments for the same full analytical sample after fitting on each subsample; labels are aligned by maximum-overlap matching. ARI is label-invariant and agreement is alignment-adjusted. This is internal resampling stability, not external validation.

| model | k | mean_ari | sd_ari | mean_aligned_agreement |
|---|---|---|---|---|
| kmeans | 3 | 0.31149311379832334 | 0.2047312135592705 | 0.7678839957035446 |
| kprototypes | 3 | 0.4122445566601371 | 0.3114317966024831 | 0.7961331901181525 |
