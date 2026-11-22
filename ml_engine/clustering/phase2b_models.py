"""Barrier-only representations and distance/clustering sensitivity models."""
from __future__ import annotations
import numpy as np
import pandas as pd

from .agglomerative_model import labels_from_mst, minimum_spanning_tree
from .evaluation import evaluation_row
from .kmeans_baseline import fit_kmeans
from .kprototypes_model import fit_kprototypes

CORE_DOMAINS = [
    "service_unavailability", "quality_or_doctor_unavailability",
    "facility_too_far", "long_wait", "financial_constraint",
]


def barrier_matrices(features: pd.DataFrame):
    sample=features.loc[features.eligible_for_barrier_clustering.astype(bool)].copy().reset_index(drop=True)
    proportions=sample[[f"barrier_share_{d}" for d in CORE_DOMAINS]].apply(pd.to_numeric,errors="coerce").to_numpy(float)
    presence=sample[[f"barrier_reported_{d}" for d in CORE_DOMAINS]].apply(pd.to_numeric,errors="coerce").to_numpy(float)
    if not np.isfinite(proportions).all() or not np.isin(presence,[0,1]).all():
        raise ValueError("Core barrier features must be fully observed and binary presence flags must be 0/1")
    return sample, proportions, presence.astype(int), [f"barrier_share_{d}" for d in CORE_DOMAINS], [f"barrier_reported_{d}" for d in CORE_DOMAINS]


def famd_transform(proportions: np.ndarray, binary_categories: np.ndarray):
    """FAMD-style centered standardized quantitative + MCA-scaled indicator block."""
    x=np.asarray(proportions,float); b=np.asarray(binary_categories,int)
    n=len(x)
    xs=x-x.mean(axis=0)
    sd=xs.std(axis=0,ddof=0)
    xs=xs/np.where(sd>1e-12,sd,1.0)
    blocks=[xs]
    for j in range(b.shape[1]):
        p=float(b[:,j].mean())
        if p<1e-12 or p>1-1e-12:
            continue
        # Each binary categorical variable contributes one unit of total inertia.
        onehot=np.column_stack([1-b[:,j],b[:,j]]).astype(float)
        freq=np.array([1-p,p])
        blocks.append((onehot-freq)/np.sqrt(freq))
    matrix=np.column_stack(blocks)
    u,s,vt=np.linalg.svd(matrix,full_matrices=False)
    eigen=s*s
    variance=eigen/eigen.sum() if eigen.sum()>0 else np.zeros_like(eigen)
    scores=u*s
    return scores,variance,vt


def _pairwise_binary(a, b):
    return (a[:,None,:] != b[None,:,:]).mean(axis=2)


def clara_pam(binary: np.ndarray, k: int, seed=2026, repeats=5, sample_size=500, max_iter=30):
    """CLARA-style repeated PAM on binary Gower/Hamming distance, assigned to full data."""
    x=np.asarray(binary,int); n=len(x)
    rng=np.random.default_rng(seed)
    size=min(n,max(sample_size,40*k))
    best=None
    for r in range(repeats):
        indices=np.sort(rng.choice(n,size=size,replace=False))
        local=x[indices]
        d=_pairwise_binary(local,local)
        medoids=[int(rng.integers(size))]
        for _ in range(1,k):
            nearest=d[:,medoids].min(axis=1)
            medoids.append(int(np.argmax(nearest)))
        medoids=np.asarray(medoids,int)
        for _ in range(max_iter):
            labels=d[:,medoids].argmin(axis=1)
            updated=medoids.copy()
            for group in range(k):
                members=np.flatnonzero(labels==group)
                if not len(members):
                    continue
                within=d[np.ix_(members,members)].sum(axis=1)
                updated[group]=members[int(np.argmin(within))]
            if np.array_equal(updated,medoids): break
            medoids=updated
        local_labels=d[:,medoids].argmin(axis=1)
        local_cost=float(d[np.arange(size),medoids[local_labels]].sum())
        full_medoid_rows=x[indices[medoids]]
        full_d=_pairwise_binary(x,full_medoid_rows)
        labels_full=full_d.argmin(axis=1)
        full_cost=float(full_d[np.arange(n),labels_full].sum())
        objective=full_cost
        if best is None or objective<best[0]:
            best=(objective,indices[medoids].copy(),labels_full,local_cost)
    return {"labels":best[2],"medoid_indices":best[1],"objective":best[0],"sample_objective":best[3],"sample_size":size,"restarts":repeats}


def fit_barrier_experiments(proportions,binary,seed=2026,silhouette_sample=350):
    """Fit representation-aware baselines, Gower medoids, and alternative linkages."""
    from scipy.cluster.hierarchy import linkage, cut_tree
    from scipy.spatial.distance import pdist

    rows=[]; assignments={}; labels_by_method={}
    n=len(proportions)
    # Proportions are already on a common 0..1 scale; no imputation is required in the eligible sample.
    for k in range(2,7):
        km=fit_kmeans(proportions,k,seed)
        rows.append(evaluation_row("kmeans_proportions",k,km.labels,proportions,np.empty((n,0),object),"euclidean",seed=seed,sample_size=silhouette_sample))
        assignments[("kmeans_proportions",k)]=km.labels; labels_by_method[("kmeans_proportions",k)]=km.labels
        # Sensitivity only: continuous shares and binary flags duplicate related information.
        kp=fit_kprototypes(proportions,binary.astype(object),k,gamma=max(.05,.5*float(np.mean(np.std(proportions,axis=0)))),seed=seed)
        rows.append(evaluation_row("kprototypes_redundant_mixed_sensitivity",k,kp.labels,proportions,binary.astype(object),"kprototypes",kp.gamma,seed,silhouette_sample))
        assignments[("kprototypes_redundant_mixed_sensitivity",k)]=kp.labels; labels_by_method[("kprototypes_redundant_mixed_sensitivity",k)]=kp.labels
    condensed=pdist(binary.astype(float),metric="hamming")
    # Average and complete linkage are valid for a precomputed dissimilarity matrix; Ward is avoided.
    links={m:linkage(condensed,method=m) for m in ["average","complete"]}
    for method,z in links.items():
        for k in range(2,7):
            labels=cut_tree(z,n_clusters=[k]).reshape(-1).astype(int)
            rows.append(evaluation_row(f"gower_{method}_linkage",k,labels,np.empty((n,0)),binary.astype(object),"gower",seed=seed,sample_size=silhouette_sample))
            assignments[(f"gower_{method}_linkage",k)]=labels; labels_by_method[(f"gower_{method}_linkage",k)]=labels
    # CLARA is a scalable PAM approximation: PAM is optimized on repeated 500-row samples,
    # then all households are assigned to the selected medoids.
    for k in range(2,7):
        result=clara_pam(binary,k,seed=seed+k,repeats=5,sample_size=500)
        rows.append(evaluation_row("gower_clara_pam",k,result["labels"],np.empty((n,0)),binary.astype(object),"gower",seed=seed,sample_size=silhouette_sample))
        rows[-1]["medoid_sample_size"]=result["sample_size"]
        rows[-1]["pam_restarts"]=result["restarts"]
        assignments[("gower_clara_pam",k)]=result["labels"]; labels_by_method[("gower_clara_pam",k)]=result["labels"]
    scores,variance,loadings=famd_transform(proportions,binary)
    cum=np.cumsum(variance)
    dims=max(2,min(len(variance),int(np.searchsorted(cum,.80)+1)))
    fscores=scores[:,:dims]
    for k in range(2,7):
        km=fit_kmeans(fscores,k,seed)
        rows.append(evaluation_row("famd_kmeans_exploratory",k,km.labels,fscores,np.empty((n,0),object),"euclidean",seed=seed,sample_size=silhouette_sample))
        assignments[("famd_kmeans_exploratory",k)]=km.labels; labels_by_method[("famd_kmeans_exploratory",k)]=km.labels
    results=pd.DataFrame(rows)
    return results,assignments,labels_by_method,fscores,variance,dims,links,condensed

