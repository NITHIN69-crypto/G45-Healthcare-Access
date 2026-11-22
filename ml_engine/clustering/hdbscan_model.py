"""Optional HDBSCAN adapter; does not silently substitute another clustering method."""
from __future__ import annotations
import importlib.util
import numpy as np

class HDBSCANUnavailable(RuntimeError):
    pass


def is_available() -> bool:
    return importlib.util.find_spec("hdbscan") is not None


def fit_gower_hdbscan(gower_matrix: np.ndarray, min_cluster_size: int = 30, min_samples: int | None = None):
    if not is_available():
        raise HDBSCANUnavailable("Optional package 'hdbscan' is not installed.")
    import hdbscan
    model = hdbscan.HDBSCAN(
        min_cluster_size=min_cluster_size,
        min_samples=min_samples,
        metric="precomputed",
        core_dist_n_jobs=1,
    )
    labels = model.fit_predict(gower_matrix)
    return model, labels
