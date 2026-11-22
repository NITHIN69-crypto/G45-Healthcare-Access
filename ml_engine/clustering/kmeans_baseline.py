"""Deterministic NumPy Lloyd K-Means baseline."""
from __future__ import annotations
from dataclasses import dataclass
import numpy as np


@dataclass
class KMeansResult:
    labels: np.ndarray
    centers: np.ndarray
    inertia: float
    iterations: int
    seed: int

    def predict(self, values: np.ndarray) -> np.ndarray:
        return assign(values, self.centers)


def _squared_distances(values: np.ndarray, centers: np.ndarray) -> np.ndarray:
    return np.maximum(
        (values * values).sum(axis=1, keepdims=True)
        + (centers * centers).sum(axis=1)[None, :]
        - 2.0 * values @ centers.T,
        0.0,
    )


def assign(values: np.ndarray, centers: np.ndarray) -> np.ndarray:
    return _squared_distances(values, centers).argmin(axis=1)


def _kmeans_plus_plus(values: np.ndarray, k: int, rng: np.random.Generator) -> np.ndarray:
    n = len(values)
    centers = [values[int(rng.integers(n))]]
    closest = _squared_distances(values, np.asarray(centers)).reshape(-1)
    for _ in range(1, k):
        total = closest.sum()
        if total <= 0:
            candidate = int(rng.integers(n))
        else:
            candidate = int(rng.choice(n, p=closest / total))
        centers.append(values[candidate])
        closest = np.minimum(closest, _squared_distances(values, values[candidate:candidate+1]).reshape(-1))
    return np.asarray(centers, dtype=float)


def fit_kmeans(values: np.ndarray, k: int, seed: int = 2026, max_iter: int = 100, tol: float = 1e-5) -> KMeansResult:
    x = np.asarray(values, dtype=float)
    if x.ndim != 2 or len(x) <= k or k < 2:
        raise ValueError("K-Means requires a 2D matrix with more rows than clusters and k >= 2")
    if not np.isfinite(x).all():
        raise ValueError("K-Means input must be finite after imputation")
    rng = np.random.default_rng(seed)
    centers = _kmeans_plus_plus(x, k, rng)
    labels = np.zeros(len(x), dtype=int)
    for iteration in range(1, max_iter + 1):
        distances = _squared_distances(x, centers)
        new_labels = distances.argmin(axis=1)
        new_centers = centers.copy()
        for group in range(k):
            members = x[new_labels == group]
            if len(members):
                new_centers[group] = members.mean(axis=0)
            else:
                farthest = int(distances.min(axis=1).argmax())
                new_centers[group] = x[farthest]
        shift = np.linalg.norm(new_centers - centers)
        labels, centers = new_labels, new_centers
        if shift <= tol:
            break
    labels = assign(x, centers)
    inertia = float(_squared_distances(x, centers)[np.arange(len(x)), labels].sum())
    return KMeansResult(labels, centers, inertia, iteration, seed)
