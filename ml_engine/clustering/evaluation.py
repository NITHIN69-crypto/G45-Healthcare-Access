"""Metrics that retain the distance appropriate to each fitted method."""
from __future__ import annotations
from math import comb
import numpy as np


def adjusted_rand_index(left, right) -> float:
    a, b = np.asarray(left), np.asarray(right)
    if len(a) != len(b) or not len(a):
        raise ValueError("ARI requires aligned non-empty assignment vectors")
    _, ai = np.unique(a, return_inverse=True)
    _, bi = np.unique(b, return_inverse=True)
    table = np.zeros((ai.max()+1, bi.max()+1), dtype=np.int64)
    np.add.at(table, (ai, bi), 1)
    choose2 = lambda x: x*(x-1)/2
    sum_cells = float(np.sum(choose2(table)))
    sum_rows = float(np.sum(choose2(table.sum(axis=1))))
    sum_cols = float(np.sum(choose2(table.sum(axis=0))))
    total = choose2(len(a))
    if total == 0:
        return 1.0
    expected = sum_rows*sum_cols/total
    maximum = 0.5*(sum_rows+sum_cols)
    return float((sum_cells-expected)/(maximum-expected)) if maximum != expected else 1.0


def _distance_row(index, numeric, categorical, metric, gamma):
    if metric == "euclidean":
        return np.sqrt(((numeric-numeric[index])**2).sum(axis=1))
    if metric == "kprototypes":
        num = ((numeric-numeric[index])**2).sum(axis=1)
        cat = (categorical != categorical[index]).sum(axis=1) if categorical.shape[1] else 0
        return np.sqrt(num + gamma*cat)
    if metric == "gower":
        total = np.zeros(len(numeric), dtype=float)
        dims = 0
        if numeric.shape[1]:
            span = np.ptp(numeric, axis=0)
            total += (np.abs(numeric-numeric[index])/np.where(span>1e-12,span,1.0)).sum(axis=1)
            dims += numeric.shape[1]
        if categorical.shape[1]:
            total += (categorical != categorical[index]).sum(axis=1)
            dims += categorical.shape[1]
        return total/max(dims,1)
    raise ValueError(f"Unknown distance metric: {metric}")


def silhouette_score_sample(numeric, categorical, labels, metric, gamma=1.0, sample_size=400, seed=2026) -> float:
    labels = np.asarray(labels)
    groups = np.unique(labels)
    if len(groups) < 2 or len(groups) >= len(labels):
        return float("nan")
    rng = np.random.default_rng(seed)
    sample_count = min(sample_size, len(labels))
    selected = np.sort(rng.choice(len(labels), size=sample_count, replace=False))
    scores = []
    for i in selected:
        own = labels == labels[i]
        own_count = int(own.sum())
        if own_count <= 1:
            scores.append(0.0)
            continue
        d = _distance_row(int(i), numeric, categorical, metric, gamma)
        a = d[own].sum() / (own_count - 1)  # self-distance is zero
        b = min(float(d[labels == other].mean()) for other in groups if other != labels[i])
        scores.append((b-a)/max(a,b) if max(a,b)>0 else 0.0)
    return float(np.mean(scores))


def cluster_size_stats(labels):
    values, counts = np.unique(labels, return_counts=True)
    total = len(labels)
    return {
        "cluster_count": int(len(values)),
        "min_cluster_size": int(counts.min()),
        "min_cluster_share": float(counts.min()/total),
        "cluster_sizes": {str(int(k)): int(v) for k,v in zip(values,counts)},
    }


def profile_separation(numeric, labels) -> float:
    x = np.asarray(numeric, dtype=float)
    labels = np.asarray(labels)
    grand = x.mean(axis=0)
    total_ss = float(((x-grand)**2).sum())
    between = 0.0
    for group in np.unique(labels):
        members = x[labels == group]
        between += len(members)*float(((members.mean(axis=0)-grand)**2).sum())
    return between/total_ss if total_ss > 0 else 0.0


def evaluation_row(model, k, labels, numeric, categorical, metric, gamma=1.0, seed=2026, sample_size=400, status="completed"):
    stats = cluster_size_stats(labels)
    silhouette = silhouette_score_sample(numeric,categorical,labels,metric,gamma,sample_size,seed)
    return {
        "model": model, "k": k, "status": status,
        "silhouette": silhouette,
        "silhouette_distance": metric,
        "cluster_count": stats["cluster_count"],
        "min_cluster_size": stats["min_cluster_size"],
        "min_cluster_share": stats["min_cluster_share"],
        "cluster_sizes_json": str(stats["cluster_sizes"]),
        "profile_separation_numeric_between_total": profile_separation(numeric,labels),
        "gamma": gamma if model == "kprototypes" else np.nan,
        "seed": seed,
        "silhouette_sample_size": min(sample_size,len(labels)),
    }
