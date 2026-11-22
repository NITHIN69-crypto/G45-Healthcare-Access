"""StepMix latent class analysis on observed binary barrier indicators."""
from __future__ import annotations
import warnings
import numpy as np
import pandas as pd

from .evaluation import adjusted_rand_index


def local_independence_diagnostics(model, x, feature_names):
    from scipy.stats import chi2
    probs=model.get_mm_df(x_names=feature_names)
    class_cols=list(probs.columns)
    item_probs=[]
    for name in feature_names:
        item_probs.append(np.asarray(probs.xs(name,level="variable").iloc[0][class_cols],dtype=float))
    item_probs=np.asarray(item_probs)
    priors=np.asarray(model.weights_,float)
    rows=[]
    for a in range(len(feature_names)):
        for b in range(a+1,len(feature_names)):
            p11=float(np.sum(priors*item_probs[a]*item_probs[b]))
            p10=float(np.sum(priors*item_probs[a]*(1-item_probs[b])))
            p01=float(np.sum(priors*(1-item_probs[a])*item_probs[b]))
            p00=float(np.sum(priors*(1-item_probs[a])*(1-item_probs[b])))
            expected=len(x)*np.array([[p00,p01],[p10,p11]])
            observed=np.zeros((2,2),float)
            for i,j in zip(x[:,a].astype(int),x[:,b].astype(int)):
                observed[i,j]+=1
            statistic=float(np.sum((observed-expected)**2/np.maximum(expected,1e-10)))
            rows.append({"indicator_1":feature_names[a],"indicator_2":feature_names[b],"pearson_x2_approx":statistic,"df":1,"p_value_approx":float(chi2.sf(statistic,1)),"observed_n":len(x)})
    return pd.DataFrame(rows)


def fit_lca_grid(x, feature_names, weights=None, max_classes=6, n_init=10, seed=2026, max_iter=2500):
    from stepmix.stepmix import StepMix
    rows=[]; models={}; posteriors={}; parameters={}; local_rows=[]
    x=np.asarray(x,dtype=int)
    if not np.isin(x,[0,1]).all() or not np.isfinite(x).all():
        raise ValueError("StepMix LCA requires observed 0/1 indicators; missing/ineligible values must not be imputed")
    for k in range(1,max_classes+1):
        model=StepMix(n_components=k,measurement="binary",n_init=n_init,random_state=seed+k-1,max_iter=max_iter,progress_bar=0,verbose=0)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always")
            model.fit(x)
        post=model.predict_proba(x)
        labels=post.argmax(axis=1)
        counts=np.bincount(labels,minlength=k)
        item_df=model.get_mm_df(x_names=feature_names).reset_index()
        item_df.insert(0,"n_classes",k)
        parameters[k]=item_df
        local=local_independence_diagnostics(model,x,feature_names)
        local.insert(0,"n_classes",k); local_rows.append(local)
        rows.append({
            "model":"stepmix_lca_binary","n_classes":k,"status":"fit",
            "log_likelihood_per_household":float(model.score(x)),"aic":float(model.aic(x)),"bic":float(model.bic(x)),"sabic":float(model.sabic(x)),
            "relative_entropy":float(model.relative_entropy(x)),"entropy_total":float(model.entropy(x)),
            "converged":bool(model.converged_),"iterations":int(model.n_iter_),"n_init":n_init,
            "min_hard_class_n":int(counts.min()),"min_hard_class_share":float(counts.min()/len(x)),
            "hard_class_sizes":str({str(i):int(v) for i,v in enumerate(counts)}),
            "warnings":" | ".join(str(w.message) for w in caught),
            "max_pairwise_local_independence_x2":float(local.pearson_x2_approx.max()) if len(local) else np.nan,
            "pairs_p_lt_0_05":int((local.p_value_approx<.05).sum()) if len(local) else 0,
        })
        models[k]=model; posteriors[k]=post
    return pd.DataFrame(rows),models,posteriors,parameters,pd.concat(local_rows,ignore_index=True)


def lca_subsample_stability(x,k,seed=2026,repeats=5,fraction=.8,n_init=3,max_iter=2500):
    from stepmix.stepmix import StepMix
    rng=np.random.default_rng(seed); baseline=StepMix(n_components=k,measurement="binary",n_init=10,random_state=seed,max_iter=max_iter,progress_bar=0,verbose=0).fit(x)
    baseline_labels=baseline.predict(x)
    rows=[]; n=len(x); size=int(round(n*fraction))
    for r in range(repeats):
        idx=np.sort(rng.choice(n,size=size,replace=False))
        model=StepMix(n_components=k,measurement="binary",n_init=n_init,random_state=seed+100+r,max_iter=max_iter,progress_bar=0,verbose=0).fit(x[idx])
        common_labels=model.predict(x[idx])
        ari=adjusted_rand_index(baseline_labels[idx],common_labels)
        rows.append({"repeat":r+1,"seed":seed+100+r,"training_n":size,"common_n":size,"ari_vs_full_sample":ari,"converged":bool(model.converged_),"iterations":int(model.n_iter_)})
    return pd.DataFrame(rows)

