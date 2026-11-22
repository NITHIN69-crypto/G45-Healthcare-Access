"""Mixed numerical/nominal K-Prototypes implemented with NumPy."""
from __future__ import annotations
from dataclasses import dataclass
from collections import Counter
import numpy as np


@dataclass
class KPrototypesResult:
    labels: np.ndarray
    numeric_centers: np.ndarray
    categorical_modes: np.ndarray
    gamma: float
    cost: float
    iterations: int
    seed: int

    def predict(self, numeric: np.ndarray, categorical: np.ndarray) -> np.ndarray:
        return assign_mixed(numeric, categorical, self.numeric_centers, self.categorical_modes, self.gamma)


def mixed_costs(numeric, categorical, numeric_centers, categorical_modes, gamma):
    n = len(numeric)
    costs = np.zeros((n, len(numeric_centers)), dtype=float)
    if numeric.shape[1]:
        costs += ((numeric[:, None, :] - numeric_centers[None, :, :]) ** 2).sum(axis=2)
    if categorical.shape[1]:
        costs += gamma * (categorical[:, None, :] != categorical_modes[None, :, :]).sum(axis=2)
    return costs


def assign_mixed(numeric, categorical, numeric_centers, categorical_modes, gamma):
    return mixed_costs(numeric, categorical, numeric_centers, categorical_modes, gamma).argmin(axis=1)


def _mode(values):
    counts = Counter(values.tolist())
    return sorted(counts, key=lambda value: (-counts[value], str(value)))[0]


def _initialize(numeric, categorical, k, rng, gamma):
    n = len(numeric)
    first = int(rng.integers(n))
    chosen = [first]
    nearest = np.full(n, np.inf)
    for _ in range(1, k):
        costs = np.zeros(n)
        if numeric.shape[1]:
            costs += ((numeric - numeric[chosen[-1]]) ** 2).sum(axis=1)
        if categorical.shape[1]:
            costs += gamma * (categorical != categorical[chosen[-1]]).sum(axis=1)
        nearest = np.minimum(nearest, costs)
        total = nearest.sum()
        if total <= 0:
            candidate = int(rng.integers(n))
        else:
            candidate = int(rng.choice(n, p=nearest / total))
        chosen.append(candidate)
    return numeric[chosen].copy(), categorical[chosen].copy()


def fit_kprototypes(numeric, categorical, k, gamma=None, seed=2026, max_iter=100):
    num = np.asarray(numeric, dtype=float)
    cat = np.asarray(categorical, dtype=object)
    if num.ndim != 2 or cat.ndim != 2 or len(num) != len(cat) or len(num) <= k or k < 2:
        raise ValueError("K-Prototypes requires aligned 2D numeric/categorical arrays and n > k >= 2")
    if not np.isfinite(num).all():
        raise ValueError("K-Prototypes numeric input must be finite after imputation")
    if gamma is None:
        gamma = max(0.5 * float(np.mean(np.std(num, axis=0))) if num.shape[1] else 1.0, 0.1)
    gamma = float(gamma)
    rng = np.random.default_rng(seed)
    num_centers, cat_modes = _initialize(num, cat, k, rng, gamma)
    labels = np.zeros(len(num), dtype=int)
    for iteration in range(1, max_iter + 1):
        costs = mixed_costs(num, cat, num_centers, cat_modes, gamma)
        new_labels = costs.argmin(axis=1)
        new_num = num_centers.copy()
        new_cat = cat_modes.copy()
        for group in range(k):
            mask = new_labels == group
            if not mask.any():
                farthest = int(costs.min(axis=1).argmax())
                new_num[group] = num[farthest]
                new_cat[group] = cat[farthest]
                continue
            if num.shape[1]:
                new_num[group] = num[mask].mean(axis=0)
            if cat.shape[1]:
                new_cat[group] = np.asarray([_mode(cat[mask, col]) for col in range(cat.shape[1])], dtype=object)
        if np.array_equal(new_labels, labels) and np.allclose(new_num, num_centers):
            labels = new_labels
            num_centers, cat_modes = new_num, new_cat
            break
        labels = new_labels
        num_centers, cat_modes = new_num, new_cat
    costs = mixed_costs(num, cat, num_centers, cat_modes, gamma)
    labels = costs.argmin(axis=1)
    total = float(costs[np.arange(len(num)), labels].sum())
    return KPrototypesResult(labels, num_centers, cat_modes, gamma, total, iteration, seed)
