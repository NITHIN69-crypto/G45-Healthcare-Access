"""Memory-conscious mixed-data Gower distances and single-linkage agglomeration."""
from __future__ import annotations
import numpy as np


def gower_to_one(index: int, numeric: np.ndarray, categorical: np.ndarray, ranges: np.ndarray) -> np.ndarray:
    n = len(numeric)
    total = np.zeros(n, dtype=float)
    denom = np.zeros(n, dtype=float)
    if numeric.shape[1]:
        scale = np.where(ranges > 1e-12, ranges, 1.0)
        total += (np.abs(numeric - numeric[index]) / scale).sum(axis=1)
        denom += numeric.shape[1]
    if categorical.shape[1]:
        total += (categorical != categorical[index]).sum(axis=1)
        denom += categorical.shape[1]
    out = np.divide(total, denom, out=np.zeros_like(total), where=denom > 0)
    out[index] = 0.0
    return out


def gower_pairwise(rows: np.ndarray, numeric: np.ndarray, categorical: np.ndarray) -> np.ndarray:
    """Distances from each row index in rows to every row in the shared matrices."""
    ranges = np.ptp(numeric, axis=0) if numeric.shape[1] else np.empty(0)
    result = np.empty((len(rows), len(numeric)), dtype=float)
    for pos, row in enumerate(rows):
        nsum = np.abs(numeric - numeric[row]) / np.where(ranges > 1e-12, ranges, 1.0) if numeric.shape[1] else np.empty((len(numeric), 0))
        csum = (categorical != categorical[row]).astype(float) if categorical.shape[1] else np.empty((len(numeric), 0))
        parts = np.concatenate([nsum, csum], axis=1)
        result[pos] = parts.mean(axis=1) if parts.shape[1] else 0.0
    return result


def minimum_spanning_tree(numeric: np.ndarray, categorical: np.ndarray) -> list[tuple[int, int, float]]:
    """Prim's O(n^2) time/O(n) memory MST; equivalent to a single-linkage hierarchy."""
    n = len(numeric)
    if n < 2:
        raise ValueError("At least two observations are required")
    ranges = np.ptp(numeric, axis=0) if numeric.shape[1] else np.empty(0)
    used = np.zeros(n, dtype=bool)
    best = np.full(n, np.inf)
    parent = np.full(n, -1, dtype=int)
    best[0] = 0.0
    edges = []
    for _ in range(n):
        eligible = np.where(~used, best, np.inf)
        node = int(np.argmin(eligible))
        if not np.isfinite(best[node]):
            raise RuntimeError("Gower graph disconnected")
        used[node] = True
        if parent[node] >= 0:
            edges.append((int(parent[node]), node, float(best[node])))
        distances = gower_to_one(node, numeric, categorical, ranges)
        update = (~used) & (distances < best)
        best[update] = distances[update]
        parent[update] = node
    return edges


def labels_from_mst(n: int, edges: list[tuple[int, int, float]], k: int) -> np.ndarray:
    if not 1 < k < n:
        raise ValueError("k must be between 2 and n-1")
    cut = set(sorted(range(len(edges)), key=lambda i: (-edges[i][2], i))[:k-1])
    parent = list(range(n))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for edge_id, (a, b, _) in enumerate(edges):
        if edge_id in cut:
            continue
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[rb] = ra
    roots = [find(i) for i in range(n)]
    remap = {root: label for label, root in enumerate(sorted(set(roots)))}
    return np.asarray([remap[x] for x in roots], dtype=int)


def fit_gower_agglomerative(numeric: np.ndarray, categorical: np.ndarray, k: int):
    edges = minimum_spanning_tree(numeric, categorical)
    return labels_from_mst(len(numeric), edges, k), edges
