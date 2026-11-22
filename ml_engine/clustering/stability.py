"""Repeated-sampling cluster stability and permutation-invariant label alignment."""
from __future__ import annotations
from functools import lru_cache
import numpy as np
from .evaluation import adjusted_rand_index
from .kmeans_baseline import fit_kmeans
from .kprototypes_model import fit_kprototypes


def align_labels(reference, candidate):
    ref = np.asarray(reference)
    cand = np.asarray(candidate)
    ref_values, ref_idx = np.unique(ref, return_inverse=True)
    cand_values, cand_idx = np.unique(cand, return_inverse=True)
    table = np.zeros((len(cand_values), len(ref_values)), dtype=int)
    np.add.at(table, (cand_idx, ref_idx), 1)
    rows, cols = table.shape

    @lru_cache(None)
    def solve(row, mask):
        if row == rows:
            return 0, ()
        best_score, best_path = solve(row+1, mask)
        best_path = (None,) + best_path
        for col in range(cols):
            if not mask & (1 << col):
                score, path = solve(row+1, mask | (1 << col))
                score += int(table[row,col])
                if score > best_score:
                    best_score, best_path = score, (col,) + path
        return best_score, best_path

    _, mapping = solve(0,0)
    aligned = np.empty_like(cand)
    for row, col in enumerate(mapping):
        target = ref_values[col] if col is not None else ref_values[0]
        aligned[cand == cand_values[row]] = target
    return aligned


def repeated_sampling_stability(numeric, categorical, model, k, gamma=1.0, seed=2026, repeats=5, fraction=0.8):
    rng = np.random.default_rng(seed)
    n = len(numeric)
    size = max(k+2, int(round(n*fraction)))
    size = min(size,n-1)
    if model == "kmeans":
        baseline = fit_kmeans(numeric,k,seed=seed)
        baseline_labels = baseline.labels
        predict = lambda m: m.predict(numeric)
    elif model == "kprototypes":
        baseline = fit_kprototypes(numeric,categorical,k,gamma=gamma,seed=seed)
        baseline_labels = baseline.labels
        predict = lambda m: m.predict(numeric,categorical)
    else:
        raise ValueError("Stability is implemented for K-Means and K-Prototypes.")
    rows=[]
    for repeat in range(repeats):
        sample = np.sort(rng.choice(n,size=size,replace=False))
        run_seed = seed + repeat + 1
        if model == "kmeans":
            fitted = fit_kmeans(numeric[sample],k,seed=run_seed)
        else:
            fitted = fit_kprototypes(numeric[sample],categorical[sample],k,gamma=gamma,seed=run_seed)
        labels = predict(fitted)
        aligned = align_labels(baseline_labels, labels)
        rows.append({
            "repeat": repeat+1,
            "seed": run_seed,
            "training_households": size,
            "common_households": n,
            "adjusted_rand_index": adjusted_rand_index(baseline_labels,labels),
            "aligned_assignment_agreement": float(np.mean(baseline_labels==aligned)),
        })
    summary = {
        "model": model, "k": k, "seed": seed, "repeats": repeats,
        "fraction": fraction, "mean_ari": float(np.mean([r["adjusted_rand_index"] for r in rows])),
        "sd_ari": float(np.std([r["adjusted_rand_index"] for r in rows],ddof=0)),
        "mean_aligned_agreement": float(np.mean([r["aligned_assignment_agreement"] for r in rows])),
        "runs": rows,
    }
    return summary
