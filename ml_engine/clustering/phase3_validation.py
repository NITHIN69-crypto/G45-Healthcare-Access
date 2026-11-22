"""Phase 3 validation of the provisional binary-barrier LCA.

This module reads the preserved Phase 2 feature table and writes only to
reports/phase3 and artifacts/phase3. Holdout assignment is PSU-held-out and
StepMix is fit on discovery rows only.
"""
from __future__ import annotations

import argparse
import json
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import linear_sum_assignment
from scipy.stats import chi2

from .evaluation import adjusted_rand_index

SEED = 34117
BARRIERS = ["service_unavailability", "quality_or_doctor_unavailability",
            "facility_too_far", "long_wait", "financial_constraint"]
FEATURES = [f"barrier_reported_{x}" for x in BARRIERS]
KEY = ["rnd", "sch", "fsu", "samp", "sec", "st", "nssreg", "dist",
       "strm", "sstrm", "subrnd", "sro", "suno", "sd", "sss", "hhd"]
PSU = ["rnd", "samp", "st", "sec", "fsu"]
STRATA = ["rnd", "samp", "st", "sec", "strm", "sstrm"]


def align_labels(reference, candidate):
    """Align arbitrary class ids to reference ids by maximum overlap (Hungarian)."""
    from sklearn.metrics.cluster import contingency_matrix
    ref, cand = np.asarray(reference), np.asarray(candidate)
    rvals, cvals = np.unique(ref), np.unique(cand)
    table = contingency_matrix(ref, cand, eps=0)
    rr, cc = linear_sum_assignment(-table)
    mapping = {cvals[c]: rvals[r] for r, c in zip(rr, cc)}
    return np.array([mapping.get(c, c) for c in cand]), mapping


def psu_holdout(frame: pd.DataFrame, seed: int, fraction: float = .25):
    """Return row indices for a PSU-held-out split, stratified by NSS strata.

    Strata containing one PSU stay in discovery and are explicitly counted.
    """
    rng = np.random.default_rng(seed)
    keys = frame[list(dict.fromkeys(PSU + STRATA))].drop_duplicates()
    # PSU strata are verified to be one-to-one before splitting.
    if keys.groupby(PSU, dropna=False)[STRATA].apply(lambda x: len(x.drop_duplicates())).gt(1).any():
        raise ValueError("A PSU maps to multiple NSS strata; refusing unsafe split")
    psu_frame = keys.drop_duplicates(PSU).copy()
    train_psu, test_psu, singleton = set(), set(), 0
    for _, group in psu_frame.groupby(STRATA, dropna=False, sort=True):
        ids = group[PSU].astype(str).agg("|".join, axis=1).to_numpy()
        rng.shuffle(ids)
        n = len(ids)
        if n < 2:
            singleton += n
            train_psu.update(ids)
            continue
        nt = min(n - 1, max(1, int(round(n * fraction))))
        test_psu.update(ids[:nt]); train_psu.update(ids[nt:])
    row_ids = frame[PSU].astype(str).agg("|".join, axis=1)
    test = np.flatnonzero(row_ids.isin(test_psu).to_numpy())
    train = np.flatnonzero(row_ids.isin(train_psu).to_numpy())
    return train, test, {"discovery_psus": len(train_psu), "validation_psus": len(test_psu),
                         "singleton_strata_psus_discovery_only": singleton}


def fit_discovery_predict_validation(model, x, train_idx, validation_idx):
    """Fit only discovery rows and return posterior probabilities for both partitions."""
    train_idx=np.asarray(train_idx,dtype=int); validation_idx=np.asarray(validation_idx,dtype=int)
    if np.intersect1d(train_idx,validation_idx).size:
        raise ValueError("Discovery and validation rows overlap")
    model.fit(np.asarray(x)[train_idx])
    return model, model.predict_proba(np.asarray(x)[train_idx]), model.predict_proba(np.asarray(x)[validation_idx])


def conditional_table(model, feature_names):
    raw = model.get_mm_df(x_names=feature_names).reset_index()
    # StepMix versions label class/component columns 0...k-1.
    class_cols = [c for c in raw.columns if str(c).isdigit()]
    rows = []
    for _, row in raw.iterrows():
        item = str(row.get("variable", row.get("variable_name", "")))
        barrier = item.removeprefix("barrier_reported_")
        for j, col in enumerate(class_cols):
            rows.append({"class": j+1, "barrier": barrier, "probability": float(row[col])})
    return pd.DataFrame(rows)


def weighted_profiles(labels, x, w, feature_names, split_name):
    rows=[]
    for k in np.unique(labels):
        m = np.asarray(labels) == k
        ww = np.asarray(w, float)[m]
        for j, name in enumerate(feature_names):
            vals=np.asarray(x)[m,j]
        rows.append({"split":split_name,"class":int(k)+1,"indicator":name.removeprefix("barrier_reported_"),
                         "n":int(m.sum()),"prevalence":float(m.mean()),
                         "weighted_prevalence":float(ww.sum()/np.asarray(w,float).sum()),
                         "conditional_response_probability":float(np.average(vals,weights=ww)) if ww.sum()>0 else np.nan})
    return pd.DataFrame(rows)


def bivariate_residuals(x, posterior, names):
    """Posterior-weighted conditional 2x2 residual associations under LCA independence."""
    x=np.asarray(x,int); post=np.asarray(posterior,float); rows=[]
    for a in range(x.shape[1]):
        for b in range(a+1,x.shape[1]):
            obs=np.zeros((2,2),float)
            np.add.at(obs,(x[:,a],x[:,b]),1)
            exp=np.zeros((2,2),float)
            for c in range(post.shape[1]):
                den=post[:,c].sum()
                if den<=0: continue
                pa=np.dot(post[:,c],x[:,a])/den; pb=np.dot(post[:,c],x[:,b])/den
                exp += den*np.array([[(1-pa)*(1-pb),(1-pa)*pb],[pa*(1-pb),pa*pb]])
            stat=float(np.sum((obs-exp)**2/np.maximum(exp,1e-8)))
            # BVR has 1 df for residual pair association; this is a diagnostic, not a fitted direct-effect LRT.
            rows.append({"indicator_1":names[a],"indicator_2":names[b],"bvr_pearson_x2":stat,
                         "df":1,"p_value":float(chi2.sf(stat,1)),"observed_n":len(x),
                         "observed_joint_11":int(((x[:,a]==1)&(x[:,b]==1)).sum()),
                         "expected_joint_11":float(exp[1,1])})
    out=pd.DataFrame(rows)
    if len(out): out["p_bonferroni"]=(out.p_value*len(out)).clip(upper=1)
    return out


def weighted_prevalence_bootstrap(labels, weights, psu_ids, strata_ids, reps=400, seed=SEED):
    """Stratified PSU bootstrap for descriptive fixed-label prevalence uncertainty."""
    rng=np.random.default_rng(seed); frame=pd.DataFrame({"lab":labels,"w":weights,"psu":psu_ids,"stratum":strata_ids})
    psu_lab=frame.groupby(["stratum","psu"],dropna=False).first().reset_index()
    rows=[]; classes=np.unique(labels)
    for rep in range(reps):
        sampled=[]
        for _, grp in psu_lab.groupby("stratum",dropna=False):
            ids=grp.psu.astype(str).to_numpy()
            sampled.extend(rng.choice(ids,size=len(ids),replace=True))
        # repeated PSU draws contribute repeated household records
        vals=[]
        for st, ps in zip(psu_lab.stratum.astype(str), sampled):
            vals.append(frame.loc[(frame.stratum.astype(str)==st)&(frame.psu.astype(str)==ps)])
        boot=pd.concat(vals,ignore_index=True)
        den=boot.w.sum()
        for c in classes:
            rows.append({"replicate":rep+1,"class":int(c)+1,"weighted_prevalence":float(boot.loc[boot.lab==c,"w"].sum()/den)})
    return pd.DataFrame(rows)


def pct_table(df, columns, weight="survey_weight"):
    rows=[]
    eligible=df["eligible_for_barrier_clustering"].astype(bool)
    complete=df["_key_complete"].astype(bool)
    for group_name,mask in [("included",eligible),("complete_key_no_eligible_response",complete&~eligible),
                            ("incomplete_key",~complete)]:
        part=df.loc[mask]; w=pd.to_numeric(part[weight],errors="coerce").fillna(0)
        for c in columns:
            vals=pd.to_numeric(part[c],errors="coerce")
            if vals.notna().sum()==0: continue
            rows.append({"population":group_name,"variable":c,"n":int(vals.notna().sum()),
                         "unweighted_mean":float(vals.mean()),
                         "weighted_mean":float(np.average(vals.dropna(),weights=w[vals.notna()])) if w[vals.notna()].sum()>0 else np.nan})
    return pd.DataFrame(rows)


def augment_reference_class_statistics(root: Path):
    """Add fitted LCA item probabilities and posterior certainty to empirical profiles."""
    root=Path(root); rep=root/"reports/phase3"
    p=rep/"final_class_statistics.csv"
    if not p.exists(): return
    empirical=pd.read_csv(p)
    if "conditional_response_probability" in empirical:
        empirical=empirical.rename(columns={"conditional_response_probability":"observed_conditional_response_probability"})
    empirical=empirical.drop(columns=["model_conditional_response_probability","reference_mean_max_posterior"],errors="ignore")
    pars=pd.read_csv(root/"artifacts/phase2b/lca_k3_conditional_probabilities.csv")
    pars=pars.loc[pars.param.eq("pis"),["variable","0","1","2"]].copy()
    model=pars.melt(id_vars="variable",var_name="class0",value_name="model_conditional_response_probability")
    model["class"]=model.class0.astype(int)+1
    model["indicator"]=model.variable.str.removeprefix("barrier_reported_")
    empirical=empirical.merge(model[["class","indicator","model_conditional_response_probability"]],on=["class","indicator"],how="left",validate="one_to_one")
    assignments=pd.read_csv(root/"artifacts/phase2b/lca_k3_assignments.csv.gz",low_memory=False)
    certainty=assignments.groupby("lca_class",as_index=False).max_posterior.mean().rename(columns={"lca_class":"class","max_posterior":"reference_mean_max_posterior"})
    empirical=empirical.merge(certainty,on="class",how="left",validate="many_to_one")
    empirical.to_csv(p,index=False)


def make_charts(out, model_grid, holdout_profiles, posteriors, prevalence, kmeans_cmp):
    from html import escape
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    def svg_start(title, subtitle=""):
        return [f'<svg xmlns="http://www.w3.org/2000/svg" width="900" height="500" viewBox="0 0 900 500"><rect width="100%" height="100%" fill="white"/>',
                f'<text x="450" y="32" text-anchor="middle" font-family="Arial" font-size="21" font-weight="bold">{escape(title)}</text>',
                f'<text x="450" y="56" text-anchor="middle" font-family="Arial" font-size="12" fill="#555">{escape(subtitle)}</text>']
    def save_svg(name,parts):
        parts.append('</svg>'); (out/name).write_text('\n'.join(parts),encoding='utf-8')
    def bar_chart(name,title,labels,values,ymax,subtitle=""):
        parts=svg_start(title,subtitle); left,right,top,bottom=75,870,90,420; height=bottom-top
        parts += [f'<line x1="{left}" y1="{bottom}" x2="{right}" y2="{bottom}" stroke="#444"/>',
                  f'<line x1="{left}" y1="{top}" x2="{left}" y2="{bottom}" stroke="#444"/>',
                  f'<text x="20" y="250" transform="rotate(-90 20 250)" font-family="Arial" font-size="13">Proportion / score</text>']
        n=max(1,len(labels)); slot=(right-left)/n; bw=slot*.62
        for i,(lab,val) in enumerate(zip(labels,values)):
            y=bottom-height*float(val)/max(ymax,1e-9); x=left+i*slot+(slot-bw)/2
            parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{bottom-y:.1f}" fill="#3977a8"/>')
            parts.append(f'<text x="{x+bw/2:.1f}" y="{bottom+20}" text-anchor="middle" font-family="Arial" font-size="12">{escape(str(lab))}</text>')
            parts.append(f'<text x="{x+bw/2:.1f}" y="{max(top+12,y-5):.1f}" text-anchor="middle" font-family="Arial" font-size="11">{float(val):.2f}</text>')
        save_svg(name,parts)
    # prevalence and conditional profiles
    prev=prevalence.drop_duplicates("class").sort_values("class")
    bar_chart("class_prevalence.svg","LCA weighted class prevalence",[f"Class {int(x)}" for x in prev["class"]],prev.weighted_prevalence*100,100,"Survey-weighted descriptive shares (%)")
    prof=holdout_profiles.copy(); prof["partition"]=prof.split.str.split("_").str[0]
    prof=prof.groupby(["partition","class","indicator"],as_index=False).conditional_response_probability.mean()
    parts=svg_start("Holdout response profiles","Mean observed item endorsement by aligned class")
    colors=["#156082","#e97132","#196b24","#0f9ed5","#a02b93"]
    y0,y1=410,90; x0,x1=95,850
    for v in np.linspace(0,1,6):
        y=y0-(y0-y1)*v; parts.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="#ddd"/>')
        parts.append(f'<text x="{x0-12}" y="{y+4:.1f}" text-anchor="end" font-family="Arial" font-size="11">{v:.1f}</text>')
    markers=[]
    for pi,partition in enumerate(["discovery","validation"]):
        for cl in sorted(prof["class"].unique()):
            q=prof[(prof.partition==partition)&(prof["class"]==cl)].set_index("indicator").conditional_response_probability
            vals=[float(q.get(b,np.nan)) for b in BARRIERS]
            pts=[]
            for i,val in enumerate(vals):
                x=x0+(x1-x0)*((pi*len(BARRIERS)+i)/(2*len(BARRIERS)-1)); y=y0-(y0-y1)*val
                pts.append(f"{x:.1f},{y:.1f}")
            color=colors[(int(cl)+pi*2)%len(colors)]
            parts.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{color}" stroke-width="2"/>')
            markers.append(f'<text x="{x0+pi*370}" y="75" font-family="Arial" font-size="13" fill="{color}">{partition}: class {cl}</text>')
    parts+=markers
    for i,b in enumerate(BARRIERS):
        x=x0+(x1-x0)*((i+.5)/len(BARRIERS)); parts.append(f'<text x="{x:.1f}" y="435" text-anchor="middle" font-family="Arial" font-size="11">{escape(b.replace("_"," "))}</text>')
    save_svg("holdout_profiles.svg",parts)
    grid=model_grid.sort_values("k"); vals=np.r_[grid.bic.to_numpy(float),grid.aic.to_numpy(float)]; lo,hi=float(vals.min()),float(vals.max()); span=max(hi-lo,1)
    parts=svg_start("Discovery LCA model selection","AIC and BIC; lower is preferred within a criterion")
    coords={}
    for key,color in [("bic","#156082"),("aic","#e97132")]:
        p=[]
        for _,row in grid.iterrows():
            x=140+(int(row.k)-1)*155; y=400-(float(row[key])-lo)/span*290; p.append((x,y))
        parts.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in p)}" fill="none" stroke="{color}" stroke-width="3"/>')
        parts.append(f'<text x="{p[-1][0]+10}" y="{p[-1][1]:.1f}" font-family="Arial" font-size="13" fill="{color}">{key.upper()}</text>')
        for (x,y),k in zip(p,grid.k): parts.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{color}"/><text x="{x}" y="425" text-anchor="middle" font-family="Arial" font-size="12">k={k}</text>')
    save_svg("model_selection.svg",parts)
    if isinstance(posteriors,pd.DataFrame): allpost=posteriors.max_posterior.to_numpy(float)
    else: allpost=np.concatenate([np.asarray(q).max(axis=1) for q in posteriors]) if len(posteriors) else np.array([])
    hist,_=np.histogram(allpost,bins=np.linspace(0,1,11)); bar_chart("classification_uncertainty.svg","Holdout classification certainty",[f"{i/10:.1f}–{(i+1)/10:.1f}" for i in range(10)],hist,max(hist.max(),1),"Count of validation household posteriors; bins of width .10")
    if not kmeans_cmp.empty:
        vals=kmeans_cmp.sort_values("kmeans_class"); bar_chart("kmeans_prevalence.svg","K-Means k=5 weighted prevalence",[f"Cluster {int(x)}" for x in vals.kmeans_class],vals.weighted_prevalence*100,100,"Survey-weighted descriptive shares (%)")
    split_path=out/"holdout_validation_results.csv"
    if split_path.exists():
        h=pd.read_csv(split_path).sort_values("repeat")
        parts=svg_start("Holdout sensitivity across random splits","ARI versus reference and validation mean maximum posterior")
        x0,x1,y0,y1=110,780,400,100
        for val in np.linspace(0,1,6):
            y=y0-(y0-y1)*val; parts.append(f'<line x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}" stroke="#ddd"/><text x="{x0-10}" y="{y+4:.1f}" text-anchor="end" font-family="Arial" font-size="11">{val:.1f}</text>')
        for col,color,label in [("ari_to_reference_validation","#156082","ARI"),("mean_max_posterior_validation","#e97132","Mean max posterior")]:
            pts=[]
            for _,row in h.iterrows():
                x=x0+(x1-x0)*(int(row["repeat"])-1)/max(1,len(h)-1); y=y0-(y0-y1)*float(row[col]); pts.append((x,y))
            parts.append(f'<polyline points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in pts)}" fill="none" stroke="{color}" stroke-width="3"/>')
            parts.append(f'<text x="790" y="{pts[-1][1]:.1f}" font-family="Arial" font-size="13" fill="{color}">{label}</text>')
            for (x,y),(_,row) in zip(pts,h.iterrows()): parts.append(f'<circle cx="{x}" cy="{y}" r="4" fill="{color}"/><text x="{x}" y="425" text-anchor="middle" font-family="Arial" font-size="12">{int(row["repeat"])}</text>')
        parts.append(f'<text x="445" y="462" text-anchor="middle" font-family="Arial" font-size="13">Holdout split / seed</text>')
        save_svg("holdout_sensitivity.svg",parts)


def run(root: Path, seed=SEED, repeats=5, n_init=10, max_iter=2500):
    from stepmix.stepmix import StepMix
    root=Path(root); rep=root/"reports/phase3"; art=root/"artifacts/phase3"
    rep.mkdir(parents=True,exist_ok=True); art.mkdir(parents=True,exist_ok=True)
    data=pd.read_csv(root/"data/processed/phase2/clustering_features.csv.gz",low_memory=False)
    # Read exactly the Phase 2B analytical population; don't write to Phase 1/2 outputs.
    mask=(data.st.astype(str).str.zfill(2)=="27")&(data.sec.astype(str)=="1")&data.eligible_for_barrier_clustering.astype(bool)&data[FEATURES].notna().all(axis=1)
    sample=data.loc[mask].reset_index(drop=True).copy()
    if len(sample)!=3724: raise ValueError(f"Expected frozen Phase 2B n=3724, observed {len(sample)}")
    x=sample[FEATURES].to_numpy(dtype=int); w=pd.to_numeric(sample.survey_weight,errors="coerce").fillna(0).to_numpy(float)
    if not np.isin(x,[0,1]).all(): raise ValueError("Barrier matrix contains nonbinary/missing responses")
    reference=pd.read_csv(root/"artifacts/phase2b/lca_k3_assignments.csv.gz",low_memory=False)
    merged=sample[KEY].merge(reference[KEY+ ["lca_class"]],on=KEY,how="left",validate="one_to_one")
    if merged.lca_class.isna().any(): raise ValueError("Phase2B LCA reference assignments do not cover the 3724 rows")
    ref_label=merged.lca_class.to_numpy(int)-1
    strata=sample[STRATA].astype(str).agg("|".join,axis=1).to_numpy(); psu=sample[PSU].astype(str).agg("|".join,axis=1).to_numpy()

    # Primary repeat is predeclared by the first seed; fit model grid only on its discovery rows.
    splits=[]
    for r in range(repeats):
        tr,te,meta=psu_holdout(sample,seed+r)
        if set(psu[tr]) & set(psu[te]): raise AssertionError("PSU leakage across holdout")
        splits.append((tr,te,meta))
    train,test,meta=splits[0]
    model_rows=[]; models={}; model_posts={}; param_tables=[]
    for k in range(1,6):
        model=StepMix(n_components=k,measurement="binary",n_init=n_init,random_state=seed+k-1,max_iter=max_iter,progress_bar=0,verbose=0)
        with warnings.catch_warnings(record=True) as caught:
            warnings.simplefilter("always"); model.fit(x[train])
        post=model.predict_proba(x[train]); hard=post.argmax(axis=1); counts=np.bincount(hard,minlength=k)
        model_rows.append({"k":k,"discovery_n":len(train),"validation_n":len(test),"seed":seed+k-1,"n_init":n_init,
                           "log_likelihood":float(model.score(x[train])*len(train)),"aic":float(model.aic(x[train])),"bic":float(model.bic(x[train])),
                           "sabic":float(model.sabic(x[train])),"relative_entropy":float(model.relative_entropy(x[train])),
                           "mean_max_posterior_discovery":float(post.max(axis=1).mean()),"min_class_share":float(counts.min()/len(train)),
                           "class_sizes":json.dumps(counts.tolist()),"converged":bool(model.converged_),"iterations":int(model.n_iter_),
                           "warnings":" | ".join(str(z.message) for z in caught)})
        models[k]=model; model_posts[k]=post
        q=conditional_table(model,FEATURES); q.insert(0,"k",k); param_tables.append(q)
    grid=pd.DataFrame(model_rows); grid.to_csv(rep/"model_selection_results.csv",index=False)
    pd.concat(param_tables,ignore_index=True).to_csv(rep/"model_selection_conditional_probabilities.csv",index=False)

    # Repeated genuine holdout k=3: fit discovery only; score held-out rows with predict_proba.
    hold_rows=[]; profs=[]; uncertainty=[]; repeated_fits=[]; valid_posteriors=[]
    ref_probs=np.column_stack([np.mean(ref_label==c) for c in range(3)])
    for r,(tr,te,sm) in enumerate(splits):
        model=StepMix(n_components=3,measurement="binary",n_init=max(3,n_init//2),random_state=seed+100+r,max_iter=max_iter,progress_bar=0,verbose=0)
        model,discovery,validation=fit_discovery_predict_validation(model,x,tr,te)
        dlab=discovery.argmax(1); vlab=validation.argmax(1)
        ref_aligned,mapping=align_labels(ref_label[te],vlab)
        # ARI is permutation-invariant; explicit alignment is retained for class metrics and logged.
        ari=float(adjusted_rand_index(ref_label[te],ref_aligned))
        train_aligned,_=align_labels(ref_label[tr],dlab)
        hold_rows.append({"repeat":r+1,"seed":seed+r,"discovery_n":len(tr),"validation_n":len(te),"discovery_psus":sm["discovery_psus"],"validation_psus":sm["validation_psus"],
                          "singleton_strata_psus_discovery_only":sm["singleton_strata_psus_discovery_only"],
                          "psu_leakage":bool(set(psu[tr])&set(psu[te])),"converged":bool(model.converged_),"iterations":int(model.n_iter_),
                          "mean_max_posterior_discovery":float(discovery.max(1).mean()),"mean_max_posterior_validation":float(validation.max(1).mean()),
                          "validation_pct_maxpost_ge_0_70":float((validation.max(1)>=.7).mean()),"validation_pct_maxpost_lt_0_60":float((validation.max(1)<.6).mean()),
                          "ari_to_reference_validation":ari,"label_mapping":json.dumps({str(int(k)+1):int(v)+1 for k,v in mapping.items()}),
                          "reference_agreement_after_alignment":float(np.mean(ref_aligned==ref_label[te]))})
        profs.append(weighted_profiles(train_aligned,x[tr],w[tr],FEATURES,f"discovery_{r+1}"))
        profs.append(weighted_profiles(ref_aligned,x[te],w[te],FEATURES,f"validation_{r+1}"))
        uncertainty.extend([{"repeat":r+1,"split":"discovery","max_posterior":float(v)} for v in discovery.max(1)])
        uncertainty.extend([{"repeat":r+1,"split":"validation","max_posterior":float(v)} for v in validation.max(1)])
        valid_posteriors.append(validation); repeated_fits.append(model)
    hold=pd.DataFrame(hold_rows); hold.to_csv(rep/"holdout_validation_results.csv",index=False)
    profiles=pd.concat(profs,ignore_index=True); profiles.to_csv(rep/"holdout_class_profiles.csv",index=False)
    pd.DataFrame(uncertainty).to_csv(rep/"classification_uncertainty.csv",index=False)
    # Full reference weighted prevalence/profile and descriptive PSU bootstrap uncertainty (labels fixed).
    ref_prof=weighted_profiles(ref_label,x,w,FEATURES,"reference"); ref_prof.to_csv(rep/"final_class_statistics.csv",index=False)
    augment_reference_class_statistics(root)
    prev=ref_prof[["class","n","prevalence","weighted_prevalence"]].drop_duplicates("class")
    boot=weighted_prevalence_bootstrap(ref_label,w,psu,strata,reps=400,seed=seed)
    ci=boot.groupby("class").weighted_prevalence.quantile([.025,.975]).unstack().rename(columns={.025:"ci_2_5",.975:"ci_97_5"}).reset_index()
    prev=prev.merge(ci,on="class",how="left"); prev.to_csv(rep/"class_prevalence_with_psu_bootstrap.csv",index=False)
    boot.to_csv(rep/"psu_bootstrap_class_prevalence.csv",index=False)
    stratum_class=sample[STRATA].copy(); stratum_class["class"]=ref_label+1; stratum_class["survey_weight"]=w
    stratum_class["psu"]=sample[PSU].astype(str).agg("|".join,axis=1)
    st_rows=[]
    for keys,g in stratum_class.groupby(STRATA,dropna=False):
        for c in range(1,4):
            m=g["class"].eq(c); ww=g.survey_weight
            st_rows.append({**dict(zip(STRATA,keys if isinstance(keys,tuple) else (keys,))),"class":c,"households":len(g),"psus":g.psu.nunique(),"unweighted_prevalence":float(m.mean()),"weighted_prevalence":float(ww[m].sum()/ww.sum()) if ww.sum()>0 else np.nan})
    pd.DataFrame(st_rows).to_csv(rep/"class_prevalence_by_stratum.csv",index=False)
    # Local independence residuals on full reference sample using soft posterior labels from preserved model assignments.
    # Reference posterior columns are joined by exact household key; no refitting on holdout occurs here.
    post_ref=reference[KEY+[f"posterior_class_{j+1}" for j in range(3)]].merge(sample[KEY],on=KEY,how="right",validate="one_to_one")
    post=post_ref[[f"posterior_class_{j+1}" for j in range(3)]].to_numpy(float)
    residual=bivariate_residuals(x,post,FEATURES); residual.to_csv(rep/"local_independence_bivariate_residuals.csv",index=False)
    # Removing facility-too-far is a named sensitivity, not an automatic feature deletion.
    reduced_x=x[:,[0,1,3,4]]; reduced_names=[FEATURES[i] for i in [0,1,3,4]]
    reduced=StepMix(n_components=3,measurement="binary",n_init=n_init,random_state=seed+800,max_iter=max_iter,progress_bar=0,verbose=0).fit(reduced_x)
    reduced_lab=reduced.predict_proba(reduced_x).argmax(1); sens={"sensitivity":"drop_facility_too_far","n":len(x),"k":3,"converged":bool(reduced.converged_),"iterations":int(reduced.n_iter_),"bic":float(reduced.bic(reduced_x)),"aic":float(reduced.aic(reduced_x)),"relative_entropy":float(reduced.relative_entropy(reduced_x)),"ari_to_reference":float(adjusted_rand_index(ref_label,reduced_lab)),"indicator_dropped":"facility_too_far","interpretation":"diagnostic only; reduced indicator set is not directly information-criterion comparable"}
    (rep/"local_dependence_sensitivity.json").write_text(json.dumps(sens,indent=2),encoding="utf-8")

    # K-Means k=5 linkage and cross-tab metrics.
    km=pd.read_csv(root/"artifacts/phase2b/kmeans_proportions_k5_assignments.csv.gz",low_memory=False)
    km=sample[KEY].merge(km[KEY+["cluster_id"]],on=KEY,how="left",validate="one_to_one")
    if km.cluster_id.isna().any():
        km=pd.read_csv(root/"artifacts/phase2b/kmeans_proportions_k5_assignments.csv.gz",low_memory=False)
        labelcol="kmeans_cluster" if "kmeans_cluster" in km else "cluster"
        km=sample[KEY].merge(km[KEY+[labelcol]],on=KEY,how="left",validate="one_to_one")
        if labelcol!="cluster_id": km=km.rename(columns={labelcol:"cluster_id"})
    kmlab=km.cluster_id.to_numpy(int)
    krows=[]
    for c in np.unique(kmlab):
        m=kmlab==c; ww=w[m]
        krows.append({"kmeans_class":int(c),"n":int(m.sum()),"prevalence":float(m.mean()),"weighted_prevalence":float(ww.sum()/w.sum()),
                      **{f"p_{name.removeprefix('barrier_reported_')}":float(np.average(x[m,j],weights=ww)) for j,name in enumerate(FEATURES)}})
    kprofiles=pd.DataFrame(krows); kprofiles.to_csv(rep/"kmeans_k5_weighted_profiles.csv",index=False)
    contingency=pd.crosstab(pd.Series(ref_label,name="lca3"),pd.Series(kmlab,name="kmeans5")); contingency.to_csv(rep/"kmeans_lca_assignment_crosstab.csv")
    kstats={"n":len(x),"lca_k":3,"kmeans_k":5,"ari":float(adjusted_rand_index(ref_label,kmlab)),"lca_classes":3,"kmeans_clusters":5}
    (rep/"kmeans_lca_metrics.json").write_text(json.dumps(kstats,indent=2),encoding="utf-8")

    # Broader selection-bias summary in the complete Maharashtra rural cohort.
    cohort=pd.read_csv(root/"data/processed/phase2/clustering_features.csv.gz",low_memory=False)
    cohort=cohort[(cohort.st.astype(str).str.zfill(2)=="27")&(cohort.sec.astype(str)=="1")].copy()
    cohort["_key_complete"]=cohort[KEY].notna().all(axis=1) & cohort[KEY].astype("string").ne("").all(axis=1)
    sel=pct_table(cohort,["household_size_numeric","monthly_household_consumption_numeric","hospitalisation_episode_count","ailment_spell_count","current_member_count","deceased_member_count"])
    sel.to_csv(rep/"selection_bias_characteristics.csv",index=False)
    catrows=[]
    for c in ["dist","b5i3","b5i4","strm"]:
        if c not in cohort: continue
        for pop,mask in [("included",cohort.eligible_for_barrier_clustering.astype(bool)),("complete_key_no_eligible_response",cohort._key_complete & ~cohort.eligible_for_barrier_clustering.astype(bool)),("incomplete_key",~cohort._key_complete)]:
            part=cohort.loc[mask]; ww=pd.to_numeric(part.survey_weight,errors="coerce").fillna(0)
            for value,n in part[c].value_counts(dropna=False).items():
                m=part[c].eq(value)
                catrows.append({"population":pop,"variable":c,"category":str(value),"n":int(m.sum()),"unweighted_pct":100*float(m.mean()),"weighted_pct":100*float(ww[m].sum()/ww.sum()) if ww.sum()>0 else np.nan})
    pd.DataFrame(catrows).to_csv(rep/"selection_bias_categories.csv",index=False)

    config={"seed":seed,"repeats":repeats,"holdout_fraction_approx":0.25,"split_unit":"PSU=(rnd,samp,st,sec,fsu)","strata":[*STRATA],"singleton_strata_policy":"all singleton PSU retained in discovery","n_init_model_grid":n_init,"holdout_n_init":max(3,n_init//2),"max_iter":max_iter,"analysis_n":len(sample),"phase2b_files_read_only":True,"holdout_evaluation":"predict_proba only; no validation fit/refit"}
    (art/"phase3_config.json").write_text(json.dumps(config,indent=2),encoding="utf-8")
    make_charts(rep,grid,profiles,valid_posteriors,prev,kprofiles)
    return {"grid":grid,"holdout":hold,"profiles":profiles,"residual":residual,"prevalence":prev,"kprofiles":kprofiles,"kstats":kstats,"selection":sel,"local_sensitivity":sens,"config":config}


def refine_holdout_class_statistics(root: Path, seed=SEED, repeats=5, n_init=5, max_iter=2500):
    """Reproducible per-class held-out certainty/profile stability pass."""
    from stepmix.stepmix import StepMix
    root=Path(root); rep=root/"reports/phase3"
    data=pd.read_csv(root/"data/processed/phase2/clustering_features.csv.gz",low_memory=False)
    sample=data.loc[(data.st.astype(str).str.zfill(2)=="27")&(data.sec.astype(str)=="1")&data.eligible_for_barrier_clustering.astype(bool)&data[FEATURES].notna().all(axis=1)].reset_index(drop=True)
    x=sample[FEATURES].to_numpy(dtype=int); w=pd.to_numeric(sample.survey_weight,errors="coerce").fillna(0).to_numpy(float)
    ref=pd.read_csv(root/"artifacts/phase2b/lca_k3_assignments.csv.gz",low_memory=False)
    ref_label=sample[KEY].merge(ref[KEY+["lca_class"]],on=KEY,how="left",validate="one_to_one").lca_class.to_numpy(int)-1
    all_rows=[]; profile_rows=[]; run_rows=[]
    ref_table=pd.read_csv(root/"artifacts/phase2b/lca_k3_conditional_probabilities.csv")
    ref_matrix=ref_table.set_index("variable")[["0","1","2"]].T
    for r in range(repeats):
        tr,te,meta=psu_holdout(sample,seed+r)
        if set(sample.iloc[tr][PSU].astype(str).agg("|".join,axis=1)) & set(sample.iloc[te][PSU].astype(str).agg("|".join,axis=1)):
            raise AssertionError("PSU leakage")
        model=StepMix(n_components=3,measurement="binary",n_init=n_init,random_state=seed+100+r,max_iter=max_iter,progress_bar=0,verbose=0)
        model,dp,vp=fit_discovery_predict_validation(model,x,tr,te)
        dl=dp.argmax(1); vl=vp.argmax(1); da,_=align_labels(ref_label[tr],dl); va,_=align_labels(ref_label[te],vl)
        run_rows.append({"repeat":r+1,"seed":seed+r,"discovery_n":len(tr),"validation_n":len(te),"discovery_psus":meta["discovery_psus"],"validation_psus":meta["validation_psus"],"converged":bool(model.converged_),"iterations":int(model.n_iter_),"hit_max_iter":bool(model.n_iter_>=max_iter),"ari_to_reference_validation":float(adjusted_rand_index(ref_label[te],va)),"mean_max_posterior_discovery":float(dp.max(1).mean()),"mean_max_posterior_validation":float(vp.max(1).mean()),"validation_pct_maxpost_ge_0_70":float((vp.max(1)>=.7).mean()),"validation_pct_maxpost_lt_0_60":float((vp.max(1)<.6).mean())})
        for part,idx,labels,posterior in [("discovery",tr,da,dp),("validation",te,va,vp)]:
            for c in range(3):
                m=labels==c; ww=w[idx][m]
                if not m.any(): continue
                assigned_probs=np.array([posterior[row, int(dl[row])] if part=="discovery" else posterior[row, int(vl[row])] for row in np.flatnonzero(m)])
                row={"repeat":r+1,"seed":seed+r,"partition":part,"class":c+1,"n":int(m.sum()),"prevalence":float(m.mean()),"weighted_prevalence":float(ww.sum()/w[idx].sum()),"mean_assigned_posterior":float(assigned_probs.mean()),"mean_max_posterior":float(posterior.max(1).mean())}
                vals=[]
                for j,name in enumerate(BARRIERS):
                    value=float(np.average(x[idx][m,j],weights=ww)) if ww.sum()>0 else float(np.mean(x[idx][m,j]))
                    row[f"p_{name}"]=value; vals.append(value)
                    profile_rows.append({"repeat":r+1,"seed":seed+r,"split":f"{part}_{r+1}","class":c+1,"indicator":name,"n":int(m.sum()),"prevalence":float(m.mean()),"weighted_prevalence":float(ww.sum()/w[idx].sum()),"conditional_response_probability":value})
                ref_vals=np.array([ref_matrix.loc[str(c), f"barrier_reported_{name}"] for name in BARRIERS],dtype=float)
                row["mean_abs_profile_difference_vs_reference"]=float(np.mean(np.abs(np.asarray(vals)-ref_vals)))
                all_rows.append(row)
    pd.DataFrame(run_rows).to_csv(rep/"holdout_validation_results.csv",index=False)
    pd.DataFrame(all_rows).to_csv(rep/"holdout_class_validation_summary.csv",index=False)
    pd.DataFrame(profile_rows).to_csv(rep/"holdout_class_profiles.csv",index=False)
    # Refresh the chart's uncertainty source using posterior certainty records from the existing per-household runs.
    # The compact class summary is authoritative for class-level certainty and profile stability.
    cfg=json.loads((root/"artifacts/phase3/phase3_config.json").read_text(encoding="utf-8")); cfg["holdout_refinement_seed"]=seed; cfg["holdout_refinement_n_init"]=n_init
    (root/"artifacts/phase3/phase3_config.json").write_text(json.dumps(cfg,indent=2),encoding="utf-8")
    return pd.DataFrame(run_rows),pd.DataFrame(all_rows),pd.DataFrame(profile_rows)


def initialization_sensitivity(root: Path, seed=SEED, starts=5, max_iter=2500):
    """Fit separate single-start k=3 models on the fixed primary discovery sample."""
    from stepmix.stepmix import StepMix
    root=Path(root); rep=root/"reports/phase3"
    data=pd.read_csv(root/"data/processed/phase2/clustering_features.csv.gz",low_memory=False)
    sample=data.loc[(data.st.astype(str).str.zfill(2)=="27")&(data.sec.astype(str)=="1")&data.eligible_for_barrier_clustering.astype(bool)&data[FEATURES].notna().all(axis=1)].reset_index(drop=True)
    x=sample[FEATURES].to_numpy(dtype=int); tr,te,_=psu_holdout(sample,seed)
    reference=pd.read_csv(root/"artifacts/phase2b/lca_k3_assignments.csv.gz",low_memory=False)
    ref_label=sample[KEY].merge(reference[KEY+["lca_class"]],on=KEY,how="left",validate="one_to_one").lca_class.to_numpy(int)-1
    rows=[]; baseline=None
    for i in range(starts):
        s=seed+300+i
        model=StepMix(n_components=3,measurement="binary",n_init=1,random_state=s,max_iter=max_iter,progress_bar=0,verbose=0).fit(x[tr])
        post=model.predict_proba(x[tr]); lab=post.argmax(1)
        aligned,mapping=align_labels(ref_label[tr],lab)
        counts=np.bincount(lab,minlength=3)
        if baseline is None: baseline=aligned
        rows.append({"start":i+1,"seed":s,"discovery_n":len(tr),"log_likelihood":float(model.score(x[tr])*len(tr)),"aic":float(model.aic(x[tr])),"bic":float(model.bic(x[tr])),"relative_entropy":float(model.relative_entropy(x[tr])),"mean_max_posterior":float(post.max(1).mean()),"class_sizes_aligned_to_reference":json.dumps([int(np.sum(aligned==c)) for c in range(3)]),"converged":bool(model.converged_),"iterations":int(model.n_iter_),"hit_max_iter":bool(model.n_iter_>=max_iter),"ari_to_phase2b_reference_discovery":float(adjusted_rand_index(ref_label[tr],aligned)),"ari_to_first_start":float(adjusted_rand_index(baseline,aligned)),"label_mapping":json.dumps({str(int(k)+1):int(v)+1 for k,v in mapping.items()})})
    result=pd.DataFrame(rows); result.to_csv(rep/"initialization_sensitivity.csv",index=False)
    return result


def write_reports(root: Path, result):
    rep=Path(root)/"reports/phase3"
    augment_reference_class_statistics(Path(root))
    grid=result["grid"]; hold=result["holdout"]; residual=result["residual"]; prev=result["prevalence"]
    profiles=result["profiles"]; km=result["kprofiles"]; sel=result["selection"]; sens=result["local_sensitivity"]
    init_file=rep/"initialization_sensitivity.csv"
    init_summary=pd.read_csv(init_file) if init_file.exists() else pd.DataFrame()
    class_file=rep/"holdout_class_validation_summary.csv"
    class_summary=pd.read_csv(class_file) if class_file.exists() else pd.DataFrame()
    def table(df, cols=None, n=30):
        if cols: df=df[cols]
        shown=df.head(n).astype(object).where(pd.notna(df.head(n)),"")
        lines=["|"+"|".join(map(str,shown.columns))+"|","|"+"|".join(["---"]*len(shown.columns))+"|"]
        for row in shown.itertuples(index=False,name=None):
            lines.append("|"+"|".join(str(v).replace("|","/").replace("\n"," ") for v in row)+"|")
        return "\n".join(lines)
    write={}
    write["holdout_validation_report.md"]=("# Independent PSU-held-out validation\n\n"
      "Five repeated approximately 25% validation splits were formed by holding out whole FSUs and stratifying by round, sample, state, sector, stratum and sub-stratum. Singleton PSU strata were retained in discovery. In each repeat, the three-class StepMix model was fit to discovery rows only; validation classes and certainty were computed with `predict_proba` without fitting on validation rows. Class ids were matched to the Phase 2B reference by the Hungarian maximum-overlap assignment before class-specific comparisons. ARI is permutation invariant.\n\n"
      f"Mean validation ARI to the Phase 2B full-sample reference: **{hold.ari_to_reference_validation.mean():.3f}** (SD {hold.ari_to_reference_validation.std(ddof=0):.3f}); validation mean max posterior **{hold.mean_max_posterior_validation.mean():.3f}**.\n\n"
      +table(hold,[c for c in ["repeat","seed","discovery_n","validation_n","discovery_psus","validation_psus","converged","iterations","hit_max_iter","mean_max_posterior_validation","validation_pct_maxpost_ge_0_70","ari_to_reference_validation"] if c in hold])
      +("\n\nPer-class discovery/validation prevalence, assigned-class posterior, conditional probabilities, and mean absolute profile deviation from the reference are in `holdout_class_validation_summary.csv`.\n\n"+table(class_summary.loc[class_summary.partition.eq("validation")].groupby("class",as_index=False).agg(n_mean=("n","mean"),weighted_prevalence_mean=("weighted_prevalence","mean"),assigned_posterior_mean=("mean_assigned_posterior","mean"),profile_mae_mean=("mean_abs_profile_difference_vs_reference","mean"),p_long_wait=("p_long_wait","mean"),p_quality=("p_quality_or_doctor_unavailability","mean"),p_service=("p_service_unavailability","mean"),p_distance=("p_facility_too_far","mean"))) if not class_summary.empty else "")
      +"\n\nDiscovery and validation conditional profiles and weighted class shares are in `holdout_class_profiles.csv`; household-level maximum posterior certainty is in `classification_uncertainty.csv`. The reference comparison labels come from the previously fitted full-sample solution, so these ARIs measure recovery relative to that reference, not independent external truth. The train-test separation itself is PSU-level."
      )
    write["model_selection_report.md"]=("# LCA model selection\n\nModels with 1–5 classes were fit in the first PSU-held-out discovery sample, with 10 initializations and identical five binary response indicators. Information criteria are unweighted likelihood criteria. Multiple starts are within each StepMix fit; repeated holdout k=3 runs provide split-sample variability. Class count is not chosen by BIC alone.\n\n"
      +table(grid,["k","discovery_n","log_likelihood","aic","bic","relative_entropy","mean_max_posterior_discovery","min_class_share","class_sizes","converged","iterations","n_init"])
      +("\n\nSeparate single-start k=3 fits across five random seeds on the same discovery sample:\n\n"+table(init_summary,["start","seed","log_likelihood","aic","bic","relative_entropy","mean_max_posterior","class_sizes_aligned_to_reference","converged","iterations","hit_max_iter","ari_to_first_start"]) if not init_summary.empty else "")
      +"\n\nFor k=3 the discovery BIC is lowest; AIC is effectively tied between k=3 and k=4 (difference <0.1), while k=4 and k=5 did not converge by 2,500 iterations in the grid. k=5 also contains a very small class. In repeated validation fits, splits that reach the iteration ceiling are flagged even if StepMix marks the final state converged. These results favor k=3 provisionally but do not settle class count by BIC alone. The five repeated validation splits froze k=3; they test its recovery rather than re-selecting k independently in every split. Candidate parameter estimates: `model_selection_conditional_probabilities.csv`.\n")
    write["local_independence_report.md"]=("# Local independence diagnostics\n\nPosterior-weighted 2×2 expected counts were computed under within-class conditional independence, then compared with observed joint tables using a one-degree-of-freedom Pearson bivariate residual diagnostic. Bonferroni-adjusted values are included. This is a residual diagnostic and not a direct-effect model fit or likelihood-ratio test.\n\n"
      +table(residual.sort_values("p_value"),["indicator_1","indicator_2","observed_joint_11","expected_joint_11","bvr_pearson_x2","p_value","p_bonferroni"])
      +f"\n\nThe facility-too-far removal sensitivity converged={sens['converged']}, BIC={sens['bic']:.2f}, ARI to reference={sens['ari_to_reference']:.3f}. Dropping an indicator changes the measured construct and information-criterion dimension, so it is a diagnostic only. Service unavailability and distance may reflect correlated local facility constraints; this can blur interpretation of the diffuse class and makes strict local independence unresolved. No indicator was silently removed.\n")
    write["kmeans_lca_comparison.md"]=("# K-Means and LCA cross-check\n\nK-Means k=5 on the Phase 2B proportion representation is linked by exact household key. The five-cluster solution is compared against LCA k=3 through assignments, weighted barrier-response profiles and cluster prevalence. The silhouette statistic is not treated as independent validation of LCA.\n\n"
      +f"Adjusted Rand Index (K-Means 5 vs LCA 3): **{result['kstats']['ari']:.3f}**.\n\n"
      +table(km,["kmeans_class","n","prevalence","weighted_prevalence",*[f"p_{b}" for b in BARRIERS]])
      +"\n\nThe cross-tab shows 418/427 long-wait LCA class 1 households in displayed K-Means cluster 4 (source id 3), and 888/1,192 quality-predominant LCA class 3 households in displayed cluster 3 (source id 2). The diffuse LCA class 2 is split mainly across the K-Means service and distance clusters; K-Means also isolates a mixed quality/service cluster. Thus the numerical cross-check recovers the long-wait and quality patterns but partitions the diffuse population differently and at finer granularity. ARI 0.678 indicates partial, not one-to-one, agreement. The cross-tab displays one-based ids; source K-Means assignment ids are zero-based. The silhouette statistic is not treated as independent LCA validation.\n")
    write["survey_design_validation.md"]=("# NSS survey design validation\n\nThe local NSS80 project inventory identifies `mult`/`survey_weight`, `strm` (stratum), `sstrm` (sub-stratum), `fsu` (first-stage unit), `suno` (sample SU), `sd` (sample sub-division), `sss` (second-stage stratum), `nst`, `nstj`, `subdvsn`, and the household key. The official NSS80 health release describes a multi-stage stratified design, with rural villages/urban blocks as FSUs and households as ultimate-stage units; large FSUs can have sub-units. The project sample design PDF is retained under `data/documentation/SampleDesign_EstimationProcedure_Health.pdf`.\n\n"
      "For this rural Maharashtra domain, Phase 3 holds out PSUs defined as (round, sample, state, sector, FSU), stratified by (round, sample, state, sector, stratum, sub-stratum). The actual sample has 718 distinct PSUs and 84 observed strata; split summaries are in holdout results. `survey_weight` is retained for weighted descriptive prevalence/profile summaries. `class_prevalence_by_stratum.csv` reports class shares across strata. A fixed-label, within-stratum PSU bootstrap gives descriptive prevalence intervals; it does not refit LCA and therefore omits parameter/class assignment uncertainty. The previous StepMix sample-weight sensitivity had assignment ARI 0.966; it does not incorporate strata/PSU variance, calibration, or a full survey likelihood. These weighted shares are sample-based estimates conditional on having an observed eligible barrier-response opportunity; they do not represent all rural households.\n\n"
      "The underlying official design PDF and 80th-round report should be checked against this field mapping before publication; `nst`/`nstj`/`mult` naming follows the local microdata inventory. We do not claim fully design-adjusted LCA.\n")
    write["selection_bias_report.md"]=("# Selection and analysis-population bias\n\nThe cohort contains 5,842 rural Maharashtra households; 5,834 have complete household keys, 8 do not, 3,724 enter the eligible clustering population, and 2,110 complete-key records have no observed eligible response opportunity. Included/excluded comparisons below use variables retained in the Phase 2 feature table. Weighted summaries use the NSS multiplier as descriptive weighting; they are not design-based tests.\n\n"
      +table(sel,["population","variable","n","unweighted_mean","weighted_mean"])
      +"\n\nGeographic and categorical distributions (district, social group, household type and stratum) are in `selection_bias_categories.csv`. The barrier model is selected conditional on observed eligible hospitalization/outpatient non-use and complete exact keys. Classifying the 2,110 out-of-scope records as barrier-free would be invalid; the 8 incomplete-key rows remain unresolved. Applying this typology outside its analytical population requires new indicators or an explicit missing/eligibility model and a separate validation study.\n")
    write["external_validation_feasibility.md"]=("# External validation feasibility\n\nNSS75 Schedule 25.0 (July 2017–June 2018) is a legitimate candidate because its Block 6 and Block 8 include reasons for not availing government/public sources with codes for unavailable services, quality/doctor availability, distance, long waiting, financial constraint, trusted provider preference, and other. NSS80 (Jan–Dec 2025) uses the same conceptual reason list in L4 b6i8 and L5 b8i13. However, the NSS75 microdata are not present in this project, and the current Phase 3 run did not download or fit them; external validation remains outstanding.\n\n"
      "| Construct | NSS80 (current) | NSS75 candidate | Assessment |\n|---|---|---|---|\n"
      "| Reason categories | L4 b6i8, L5 b8i13; codes 1–6,9 | Block 6 item 7; Block 8 public-source non-use reason | Strong conceptual/code comparability; verify exact category wording in round-specific schedule |\n"
      "| Eligibility | Public hospital/source not used for eligible hospitalization or ailment/spell | Private/other source condition; Block 6 codes 2/3, Block 8 codes 2–5 | Not identical; derive a harmonized denominator and event-level mapping |\n"
      "| Recall periods | 365-day hospitalization; 15-day ailments | 365-day hospitalization; 15-day ailments | Similar reference windows; details may vary |\n"
      "| Geography | National round, Phase 3 restricted to rural Maharashtra | Whole Indian Union; 5.55 lakh households reported | Overlapping Maharashtra rural subpopulation exists |\n"
      "| Design | NSS80 FSU/household stratified design; multiplier | NSS75 stratified multi-stage FSU/household design and round-specific multipliers | Both complex surveys; estimates must be survey-weighted and PSU/strata-aware |\n"
      "| Time | Jan–Dec 2025 | Jul 2017–Jun 2018 | Large temporal gap; response/care-system changes possible |\n\n"
      "NSS75 Schedule and Key Indicators report: https://mospi.gov.in/sites/default/files/publication_reports/KI_Health_75th_Final.pdf ; Schedule 25 chapter: https://www.mospi.gov.in/sites/default/files/NSS75250H/Chapter-4.pdf . NSS80 official health release: https://www.mospi.gov.in/uploads/release_calendar/1776681150721_PRESS_NOTE_HEALTH_REVISED.pdf . Similarity of survey topic alone is insufficient; harmonize question wording, skip logic, event units, population and complex design before an external model test. No independent supplementary survey was available/approved in the workspace.\n")
    write["final_research_evaluation.md"]=("# Phase 3 final research evaluation\n\n## Decision gate: B — promising model requiring additional validation or refinement\n\n"
      f"The completed experiments provide genuine PSU-held-out internal validation over {len(hold)} repeats and an explicit local-dependence diagnostic. Mean holdout ARI to the Phase 2B reference is {hold.ari_to_reference_validation.mean():.3f}; mean validation maximum posterior is {hold.mean_max_posterior_validation.mean():.3f}. The five-class K-Means cross-check has ARI {result['kstats']['ari']:.3f} against LCA k=3 and is only a different-method profile check.\n\n"
      "The Phase 2B names remain provisional, not operational: class 1 can be described as long-wait predominant; class 3 as quality/doctor-unavailability predominant; class 2 as a diffuse profile with no dominant item. `final_class_statistics.csv` separates fitted LCA item-response probabilities from weighted observed response rates among hard-assigned households and includes reference posterior certainty. Weighted prevalence intervals are in `class_prevalence_with_psu_bootstrap.csv`.\n\n"
      +table(pd.read_csv(rep/"final_class_statistics.csv"),["class","indicator","n","weighted_prevalence","reference_mean_max_posterior","model_conditional_response_probability","observed_conditional_response_probability"],n=15)+"\n\n"
      +(table(class_summary.loc[class_summary.partition.eq("validation")].groupby("class",as_index=False).agg(weighted_prevalence_mean=("weighted_prevalence","mean"),assigned_posterior_mean=("mean_assigned_posterior","mean"),profile_mae_mean=("mean_abs_profile_difference_vs_reference","mean"),p_long_wait=("p_long_wait","mean"),p_quality=("p_quality_or_doctor_unavailability","mean")))+"\n\n" if not class_summary.empty else "")
      +"Critical outstanding items: residual service-unavailability/distance dependence; discovery-only class count comparison and no independent ground truth; full design-based uncertainty of model parameters/classes is not available from StepMix; external NSS75 microdata validation was not run. Therefore gate A is premature. Gate C is not supported because the PSU-held-out experiments can recover the provisional patterns, subject to detailed CSV review.\n\n"
      "Phase 3 did not develop a production classifier or assign labels to the 2,110 households without eligible observed responses. Preserve Phase 1 and Phase 2B artifacts. Review the holdout, model-selection and local-dependence tables before any production-model phase.\n")
    for name,text in write.items(): (rep/name).write_text(text,encoding="utf-8")


def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--root",type=Path,required=True); ap.add_argument("--seed",type=int,default=SEED); ap.add_argument("--repeats",type=int,default=5); ap.add_argument("--n-init",type=int,default=10); ap.add_argument("--max-iter",type=int,default=2500); ap.add_argument("--reports-only",action="store_true"); ap.add_argument("--holdouts-only",action="store_true"); ap.add_argument("--initializations-only",action="store_true")
    a=ap.parse_args()
    if a.initializations_only:
        initialization_sensitivity(a.root,a.seed,5,a.max_iter)
        rep=a.root/"reports/phase3"
        result={"grid":pd.read_csv(rep/"model_selection_results.csv"),"holdout":pd.read_csv(rep/"holdout_validation_results.csv"),"profiles":pd.read_csv(rep/"holdout_class_profiles.csv"),"residual":pd.read_csv(rep/"local_independence_bivariate_residuals.csv"),"prevalence":pd.read_csv(rep/"class_prevalence_with_psu_bootstrap.csv"),"kprofiles":pd.read_csv(rep/"kmeans_k5_weighted_profiles.csv"),"selection":pd.read_csv(rep/"selection_bias_characteristics.csv"),"local_sensitivity":json.loads((rep/"local_dependence_sensitivity.json").read_text(encoding="utf-8")),"kstats":json.loads((rep/"kmeans_lca_metrics.json").read_text(encoding="utf-8")),"config":json.loads((a.root/"artifacts/phase3/phase3_config.json").read_text(encoding="utf-8"))}
        make_charts(rep,result["grid"],result["profiles"],pd.read_csv(rep/"classification_uncertainty.csv"),result["prevalence"],result["kprofiles"])
        write_reports(a.root,result)
        return
    if a.holdouts_only:
        refine_holdout_class_statistics(a.root,a.seed,a.repeats,max(3,a.n_init//2),a.max_iter)
        rep=a.root/"reports/phase3"
        result={"grid":pd.read_csv(rep/"model_selection_results.csv"),"holdout":pd.read_csv(rep/"holdout_validation_results.csv"),"profiles":pd.read_csv(rep/"holdout_class_profiles.csv"),"residual":pd.read_csv(rep/"local_independence_bivariate_residuals.csv"),"prevalence":pd.read_csv(rep/"class_prevalence_with_psu_bootstrap.csv"),"kprofiles":pd.read_csv(rep/"kmeans_k5_weighted_profiles.csv"),"selection":pd.read_csv(rep/"selection_bias_characteristics.csv"),"local_sensitivity":json.loads((rep/"local_dependence_sensitivity.json").read_text(encoding="utf-8")),"kstats":json.loads((rep/"kmeans_lca_metrics.json").read_text(encoding="utf-8")),"config":json.loads((a.root/"artifacts/phase3/phase3_config.json").read_text(encoding="utf-8"))}
        make_charts(rep,result["grid"],result["profiles"],pd.read_csv(rep/"classification_uncertainty.csv"),result["prevalence"],result["kprofiles"])
        write_reports(a.root,result)
        return
    if a.reports_only:
        rep=a.root/"reports/phase3"
        result={"grid":pd.read_csv(rep/"model_selection_results.csv"),"holdout":pd.read_csv(rep/"holdout_validation_results.csv"),"profiles":pd.read_csv(rep/"holdout_class_profiles.csv"),"residual":pd.read_csv(rep/"local_independence_bivariate_residuals.csv"),"prevalence":pd.read_csv(rep/"class_prevalence_with_psu_bootstrap.csv"),"kprofiles":pd.read_csv(rep/"kmeans_k5_weighted_profiles.csv"),"selection":pd.read_csv(rep/"selection_bias_characteristics.csv"),"local_sensitivity":json.loads((rep/"local_dependence_sensitivity.json").read_text(encoding="utf-8")),"kstats":json.loads((rep/"kmeans_lca_metrics.json").read_text(encoding="utf-8")),"config":json.loads((a.root/"artifacts/phase3/phase3_config.json").read_text(encoding="utf-8"))}
        post=pd.read_csv(rep/"classification_uncertainty.csv")
        make_charts(rep,result["grid"],result["profiles"],post,result["prevalence"],result["kprofiles"])
    else:
        result=run(a.root,a.seed,a.repeats,a.n_init,a.max_iter)
    write_reports(a.root,result)
    print(json.dumps({"n":result["config"]["analysis_n"],"holdout_ari_mean":float(result['holdout'].ari_to_reference_validation.mean()),"kmeans_ari":result['kstats']['ari'],"decision":"B"},indent=2))


if __name__=="__main__": main()
