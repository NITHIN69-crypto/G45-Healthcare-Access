"""Export verifiable inference parameters from Phase 2B saved model outputs.

The original fitted StepMix Python object was not serialized. This exporter
reconstructs its inference parameters from the saved conditional probabilities
and saved posterior responsibilities, then verifies posterior reproduction on
the exact eligible sample. It never calls fit() or writes Phase 2/3 files.
"""
from __future__ import annotations

import hashlib
import json
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path

import numpy as np
import pandas as pd

from backend.app.core.config import PROJECT_ROOT

HOUSEHOLD_KEY=["rnd","sch","fsu","samp","sec","st","nssreg","dist","strm","sstrm","subrnd","sro","suno","sd","sss","hhd"]
FEATURE_DOMAINS=["service_unavailability","quality_or_doctor_unavailability","facility_too_far","long_wait","financial_constraint"]
FEATURES=[f"barrier_reported_{name}" for name in FEATURE_DOMAINS]
CLASS_LABELS=["Long-wait-predominant reported pattern","Diffuse multi-reason reported pattern","Quality/doctor-unavailability-predominant reported pattern"]
CLASS_LIMITATIONS=[
    "Applies only to rural Maharashtra households with complete keys and an observed eligible barrier reason (reference n=3,724).",
    "Research profile, not a validated population category or clinical/operational decision rule.",
    "Not applicable to households without observed eligible barrier responses; missing/ineligible is not barrier absence.",
    "External validation is outstanding; service-unavailability and facility-distance local dependence remains.",
]


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _pkg(name: str) -> str:
    try: return version(name)
    except PackageNotFoundError: return "unavailable"


def export_model(root: Path = PROJECT_ROOT, output: Path | None = None) -> dict:
    root=Path(root); out=output or (root/"artifacts/phase4/reference_lca_k3.json")
    conditional_path=root/"artifacts/phase2b/lca_k3_conditional_probabilities.csv"
    assignments_path=root/"artifacts/phase2b/lca_k3_assignments.csv.gz"
    features_path=root/"data/processed/phase2/clustering_features.csv.gz"
    for path in (conditional_path,assignments_path,features_path):
        if not path.is_file(): raise FileNotFoundError(f"Required approved Phase 2B artifact missing: {path.name}")
    data=pd.read_csv(features_path,low_memory=False)
    selected=data.loc[(data.st.astype(str).str.zfill(2)=="27")&(data.sec.astype(str)=="1")&data.eligible_for_barrier_clustering.astype(bool)].copy()
    if len(selected)!=3724 or selected[FEATURES].isna().any().any() or not np.isin(selected[FEATURES].to_numpy(),[0,1]).all():
        raise ValueError("Reference eligible cohort or observed binary feature matrix is incompatible")
    saved=pd.read_csv(assignments_path,low_memory=False)
    posterior_columns=[f"posterior_class_{i}" for i in range(1,4)]
    joined=selected[HOUSEHOLD_KEY].merge(saved[HOUSEHOLD_KEY+posterior_columns+['lca_class']],on=HOUSEHOLD_KEY,how="left",validate="one_to_one")
    if joined[posterior_columns].isna().any().any() or joined.lca_class.isna().any():
        raise ValueError("Saved reference posterior assignments do not cover the eligible sample")
    # At the converged unweighted ML solution, the M-step mixture prior is the
    # mean posterior responsibility. The original StepMix object/weights_ are
    # not stored; recover and verify them using saved per-household posteriors.
    priors=joined[posterior_columns].to_numpy(float).mean(axis=0)
    priors=priors/priors.sum()
    parameter_frame=pd.read_csv(conditional_path).loc[lambda f:f.param.eq("pis")]
    matrix=np.array([[float(parameter_frame.set_index("variable").loc[feature,str(k)]) for feature in FEATURES] for k in range(3)],dtype=float)
    x=selected[FEATURES].to_numpy(dtype=int)
    clipped=np.clip(matrix,1e-15,1-1e-15)
    log_joint=np.log(priors)[None,:]+(x[:,None,:]*np.log(clipped)[None,:,:]+(1-x[:,None,:])*np.log1p(-clipped)[None,:,:]).sum(axis=2)
    log_joint-=log_joint.max(axis=1,keepdims=True); reproduced=np.exp(log_joint); reproduced/=reproduced.sum(axis=1,keepdims=True)
    saved_p=joined[posterior_columns].to_numpy(float)
    max_error=float(np.max(np.abs(reproduced-saved_p))); mean_error=float(np.mean(np.abs(reproduced-saved_p)))
    if max_error>5e-6 or not np.array_equal(reproduced.argmax(1)+1,joined.lca_class.to_numpy(int)):
        raise ValueError(f"Saved reference posterior reproduction failed (max absolute error={max_error:.3g})")
    artifact={
        "artifact_schema_version":"1.0","model_name":"StepMix binary latent class analysis","model_version":"g45-phase2b-lca-k3-reference-v1",
        "status":"provisional_research_reference","class_count":3,"training_cohort_n":3724,
        "features":FEATURES,"feature_representation":"observed eligible household presence flags from L4 b6i8 and L5 b8i13 reason codes",
        "preprocessing":{"type":"binary indicator ordering only","imputation":"none; incomplete/ineligible rows are outside scope","scaling":"none","missing_response":"reject; never treated as zero"},
        "class_priors":priors.tolist(),"class_prior_recovery":"mean of saved StepMix posterior responsibilities because model weights_ was not serialized",
        "conditional_response_probabilities":matrix.tolist(),
        "classes":[{"code":str(i+1),"label":CLASS_LABELS[i]} for i in range(3)],"limitations":CLASS_LIMITATIONS,
        "validation":{"holdout_ari_mean":0.9655663108458505,"holdout_ari_sd":0.024,"mean_validation_max_posterior":0.936,"external_validation":"not performed","local_dependence":"service unavailability / facility too far remains significant"},
        "reconstruction_check":{"method":"Bernoulli mixture posterior reconstructed and compared row-wise with saved posterior assignments","n":len(x),"max_absolute_posterior_error":max_error,"mean_absolute_posterior_error":mean_error,"hard_class_labels_match":True},
        "source_sha256":{"conditional_probabilities":_sha(conditional_path),"posterior_assignments":_sha(assignments_path)},
        "library_versions":{"python":"3.12","stepmix":_pkg("stepmix"),"numpy":_pkg("numpy"),"pandas":_pkg("pandas"),"scikit_learn":_pkg("scikit-learn")},
        "privacy":"Aggregate inference parameters only; no household keys, rows, or original survey data are embedded.",
    }
    out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps(artifact,indent=2),encoding="utf-8")
    return artifact


if __name__=="__main__":
    result=export_model(); print(json.dumps(result["reconstruction_check"],indent=2))
