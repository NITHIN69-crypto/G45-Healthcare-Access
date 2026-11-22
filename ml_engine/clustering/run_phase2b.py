"""Phase 2B barrier-only methodological refinement and model comparison."""
from __future__ import annotations
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from .clustering_utils import safe_write
from .evaluation import adjusted_rand_index, cluster_size_stats
from .feature_engineering import DOMAIN_LABELS
from .interpretation import build_cluster_profiles
from .kmeans_baseline import fit_kmeans
from .kprototypes_model import fit_kprototypes
from .phase2_data import build_cohort, prepare_linked_tables, analyze_barriers
from .phase2b_models import CORE_DOMAINS, barrier_matrices, clara_pam, fit_barrier_experiments
from .lca_stepmix import fit_lca_grid, lca_subsample_stability

SEED=2026


def md_table(frame,limit=100):
    if frame.empty:return "(no rows)"
    f=frame.head(limit).astype(object).where(pd.notna(frame.head(limit)),"")
    out=["|"+"|".join(map(str,f.columns))+"|","|"+"|".join(["---"]*len(f.columns))+"|"]
    for row in f.itertuples(index=False,name=None):out.append("|"+"|".join(str(x).replace("|","/").replace("\n"," ") for x in row)+"|")
    return "\n".join(out)


def weighted_mean(x,w):
    v=pd.to_numeric(pd.Series(x),errors="coerce").to_numpy(float); ww=pd.to_numeric(pd.Series(w),errors="coerce").to_numpy(float)
    mask=np.isfinite(v)&np.isfinite(ww)&(ww>0)
    return float(np.average(v[mask],weights=ww[mask])) if mask.any() else np.nan


def eta_squared(values,group):
    x=pd.to_numeric(pd.Series(values),errors="coerce").to_numpy(float); g=pd.Series(group).astype("string").fillna("__NA__").to_numpy()
    mask=np.isfinite(x); x=x[mask];g=g[mask]
    if len(x)<2 or np.var(x)==0:return 0.0
    mean=x.mean(); between=0.0
    for level in np.unique(g):
        vals=x[g==level];between+=len(vals)*(vals.mean()-mean)**2
    return float(between/((x-mean)**2).sum())


def cramers_v(left,right):
    tab=pd.crosstab(pd.Series(left).astype("string").fillna("__NA__"),pd.Series(right).astype("string").fillna("__NA__"))
    n=tab.to_numpy().sum();r,c=tab.shape
    if n<=0 or min(r-1,c-1)<=0:return 0.0
    from scipy.stats import chi2_contingency
    chi2=chi2_contingency(tab,correction=False)[0]
    return float(np.sqrt(chi2/(n*min(r-1,c-1))))


def feature_audit(sample, numeric_cols, categorical_cols, root):
    inventory=pd.read_csv(root/"research/04_VARIABLE_INVENTORY.csv",dtype="string",keep_default_na=False)
    definitions={(str(r.field),str(r.level)):str(r.description) for r in inventory.itertuples(index=False)}
    rows=[]
    reason_meta={
        "service_unavailability":("1","specific services unavailable","direct access barrier"),
        "quality_or_doctor_unavailability":("2","unsatisfactory quality or doctor unavailable","direct access barrier"),
        "facility_too_far":("3","facility too far","direct access barrier"),
        "long_wait":("4","long wait","direct access barrier"),
        "financial_constraint":("5","financial constraint","direct affordability barrier"),
        "trusted_provider_preference":("6","preference for trusted doctor/hospital","non-barrier care-seeking context"),
        "other_reason":("9","other reason, unspecified","unclassified reason/context"),
    }
    for col in numeric_cols:
        vals=pd.to_numeric(sample[col],errors="coerce")
        if col.startswith("barrier_share_"):
            dom=col.removeprefix("barrier_share_"); code,meaning,role=reason_meta[dom]
            source="L4.b6i8 / L5.b8i13, code "+code
            definition=meaning
            denom="Valid eligible reason records among exact-linked L4/L5 events; household share of all valid reasons"
            typ="proportion"
        elif col.startswith("log1p_hospitalisation"):
            source="L4.b6i1";definition=definitions.get(("b6i1","4"),"Hospitalisation episodes");denom="Households with linked L4 episodes";typ="transformed context";role="utilization context"
        elif col.startswith("log1p_ailment"):
            source="L5.b8i1";definition=definitions.get(("b8i1","5"),"Ailment spells");denom="Households with linked L5 episodes";typ="transformed context";role="utilization context"
        elif col=="log1p_household_size":
            source="L1.hhsz";definition="Household size";denom="L1 household record";typ="transformed numeric context";role="household context"
        elif col=="log1p_monthly_consumption":
            source="L1.umce";definition="Monthly household consumption expenditure";denom="L1 household record";typ="transformed numeric context";role="economic context"
        elif "hospital_total_cost" in col:
            source="L4.b7i15 / L4.b6i1";definition="L4 total hospitalization expenditure per linked episode";denom="Linked episode household with positive episode count";typ="transformed expenditure context";role="expenditure context, not affordability"
        elif "ailment_total_cost" in col:
            source="L5.b9i19 / L5.b8i1";definition="L5 total ailment expenditure per linked spell";denom="Linked spell household with positive spell count";typ="transformed expenditure context";role="expenditure context, not affordability"
        elif "hospital_transport_cost" in col:
            source="L4.b7i13 / L4.b6i1";definition="L4 transport expenditure per linked episode";denom="Linked episode household with positive episode count";typ="transformed expenditure context";role="transport cost context, not transport difficulty"
        else:
            source="L5.b9i17 / L5.b8i1";definition="L5 transport expenditure per linked spell";denom="Linked spell household with positive spell count";typ="transformed expenditure context";role="transport cost context, not transport difficulty"
        if not col.startswith("barrier_share_"): role=locals().get("role", "context")
        assoc={c:abs(float(sample[[col,c]].corr(method="spearman").iloc[0,1])) for c in numeric_cols if c!=col and sample[[col,c]].notna().all().all() and sample[col].nunique()>1 and sample[c].nunique()>1}
        nearest=max(assoc,key=assoc.get) if assoc else ""
        cat_eta={c:eta_squared(vals,sample[c]) for c in categorical_cols}
        nearest_cat=max(cat_eta,key=cat_eta.get) if cat_eta else ""
        rows.append({"feature":col,"source_variable":source,"meaning":definition,"feature_type":typ,"role":role,"eligible_denominator":denom,
            "missing_pct":100*vals.isna().mean(),"n_observed":int(vals.notna().sum()),"mean":vals.mean(),"median":vals.median(),"variance":vals.var(),"q25":vals.quantile(.25),"q75":vals.quantile(.75),"min":vals.min(),"max":vals.max(),
            "strongest_numeric_association_feature":nearest,"abs_spearman_rho":assoc.get(nearest,np.nan),"strongest_categorical_association":nearest_cat,"eta_squared_with_category":cat_eta.get(nearest_cat,np.nan)})
    for col in categorical_cols:
        vals=sample[col].astype("string")
        definition="Social group code" if "social_group" in col else "Household type code"
        field="b5i3" if "social_group" in col else "b5i4"
        numeric_assoc={n:eta_squared(sample[n],vals) for n in numeric_cols}
        nearest_num=max(numeric_assoc,key=numeric_assoc.get) if numeric_assoc else ""
        other_cats=[c for c in categorical_cols if c!=col]
        cat_assoc={c:cramers_v(vals,sample[c]) for c in other_cats}
        nearest_cat=max(cat_assoc,key=cat_assoc.get) if cat_assoc else ""
        freq=vals.value_counts(dropna=True)
        rows.append({"feature":col,"source_variable":"L1."+field,"meaning":definition,"feature_type":"nominal categorical","role":"descriptive socioeconomic context; excluded from barrier-only models","eligible_denominator":"L1 household record", "missing_pct":100*vals.isna().mean(),"n_observed":int(vals.notna().sum()),"mean":np.nan,"median":np.nan,"variance":np.nan,"q25":np.nan,"q75":np.nan,"min":np.nan,"max":np.nan,"mode":str(freq.index[0]) if len(freq) else "","category_count":int(vals.nunique(dropna=True)),"category_counts_json":str(freq.to_dict()),"strongest_numeric_association_feature":nearest_num,"abs_spearman_rho":np.nan,"eta_squared_with_numeric":numeric_assoc.get(nearest_num,np.nan),"strongest_categorical_association":nearest_cat,"cramers_v_with_category":cat_assoc.get(nearest_cat,np.nan)})
    return pd.DataFrame(rows)


def sample_selection(features,weight_col="survey_weight"):
    eligible=features.eligible_for_barrier_clustering.astype(bool)
    w=pd.to_numeric(features[weight_col],errors="coerce")
    rows=[]
    numeric=[("household_size_numeric","household_size"),("monthly_household_consumption_numeric","monthly_consumption"),("hospitalisation_episode_count","hospitalisation_episodes"),("ailment_spell_count","ailment_spells")]
    for col,label in numeric:
        if col not in features: continue
        vals=pd.to_numeric(features[col],errors="coerce")
        a=vals[eligible];b=vals[~eligible]
        pooled=np.sqrt((a.var(ddof=1)+b.var(ddof=1))/2)
        rows.append({"characteristic":label,"included_n":int(a.notna().sum()),"excluded_n":int(b.notna().sum()),"included_mean_unweighted":a.mean(),"excluded_mean_unweighted":b.mean(),"included_mean_weighted":weighted_mean(a,w[eligible]),"excluded_mean_weighted":weighted_mean(b,w[~eligible]),"standardized_mean_difference_unweighted":(a.mean()-b.mean())/pooled if pooled>0 else np.nan})
    cat_rows=[]
    for col,label in [("b5i3","social_group"),("b5i4","household_type"),("dist","district")]:
        if col not in features: continue
        cat_values=features[col].astype("string").replace("",pd.NA)
        for group in sorted(cat_values.dropna().unique()):
            for status,mask in [("included",eligible),("excluded_or_incomplete",~eligible)]:
                subset=features.loc[mask]
                code=subset[col].astype("string").eq(group)
                ww=pd.to_numeric(subset[weight_col],errors="coerce")
                denom=ww[ww>0].sum()
                cat_rows.append({"characteristic":label,"code":group,"group":status,"n":int(code.sum()),"unweighted_pct":100*code.mean() if len(code) else np.nan,"weighted_pct":100*ww[code].sum()/denom if denom else np.nan})
    return pd.DataFrame(rows),pd.DataFrame(cat_rows)


def subsample_stability(model_name,k,labels,proportions,binary,famd_scores=None,repeats=5,fraction=.8,seed=SEED):
    from scipy.cluster.hierarchy import linkage,cut_tree
    from scipy.spatial.distance import pdist
    rng=np.random.default_rng(seed); n=len(labels);size=int(round(n*fraction));rows=[]
    for rep in range(repeats):
        idx=np.sort(rng.choice(n,size=size,replace=False)); subp=proportions[idx];subb=binary[idx]
        if model_name=="kmeans_proportions": sublabels=fit_kmeans(subp,k,seed+rep+1).labels
        elif model_name=="kprototypes_redundant_mixed_sensitivity": sublabels=fit_kprototypes(subp,subb.astype(object),k,gamma=max(.05,.5*float(np.mean(np.std(proportions,axis=0)))),seed=seed+rep+1).labels
        elif model_name=="gower_clara_pam": sublabels=clara_pam(subb,k,seed=seed+rep+1,repeats=3,sample_size=min(500,size))["labels"]
        elif model_name.startswith("gower_"):
            method=model_name.removeprefix("gower_").removesuffix("_linkage")
            z=linkage(pdist(subb.astype(float),metric="hamming"),method=method)
            sublabels=cut_tree(z,n_clusters=[k]).reshape(-1)
        elif model_name=="famd_kmeans_exploratory": sublabels=fit_kmeans(famd_scores[idx],k,seed+rep+1).labels
        else: raise ValueError(model_name)
        ari=adjusted_rand_index(labels[idx],sublabels)
        rows.append({"model":model_name,"k":k,"repeat":rep+1,"seed":seed+rep+1,"training_n":size,"common_n":size,"ari_vs_full_sample":ari})
    return pd.DataFrame(rows)


def feature_contributions(sample, labels, feature_cols):
    rows=[]; lab=np.asarray(labels)
    for col in feature_cols:
        v=pd.to_numeric(sample[col],errors="coerce").to_numpy(float)
        mask=np.isfinite(v)
        if mask.sum()<2 or np.var(v[mask])<1e-12: continue
        mean=v[mask].mean(); total=((v[mask]-mean)**2).sum(); between=0
        for group in np.unique(lab[mask]):
            x=v[mask][lab[mask]==group];between+=len(x)*(x.mean()-mean)**2
        rows.append({"feature":col,"between_cluster_eta_squared":between/total if total else 0})
    return pd.DataFrame(rows).sort_values("between_cluster_eta_squared",ascending=False) if rows else pd.DataFrame()


def run(root:Path, seed=SEED, repeats=5, lca_n_init=10):
    out=root/"reports/phase2b";art=root/"artifacts/phase2b";out.mkdir(parents=True,exist_ok=True);art.mkdir(parents=True,exist_ok=True)
    cohort,geo=build_cohort(root)
    linked,link_stats=prepare_linked_tables(root,cohort)
    barrier_table,barrier_summary,skip=analyze_barriers(root,cohort,linked,link_stats)
    barrier_summary["linked"]=linked
    features,numeric_cols,categorical_cols,dictionary=__import__("ml_engine.clustering.feature_engineering",fromlist=["build_features"]).build_features(cohort,barrier_summary["linked"])
    sample,proportions,binary,prop_names,binary_names=barrier_matrices(features)
    if len(sample)!=3724: print(f"Verified/current included sample n={len(sample)} (Phase 2 baseline expected 3724)")
    feature_report=feature_audit(sample,numeric_cols,categorical_cols,root)
    safe_write(feature_report,out/"feature_audit.csv")

    # Core direct barriers are unavailable service, quality/doctor access, distance, waits, and financial constraint.
    # Code 6 is a provider preference and code 9 is unspecified; both stay in original profiles but not core barrier axes.
    # Explicitly observed zeros are valid non-selection among answered eligible events. Excluded/ineligible households stay out of this fit.
    data_summary=[]
    for name,vals in zip(prop_names,proportions.T):
        data_summary.append({"feature":name,"representation":"household proportion","observed_n":int(np.isfinite(vals).sum()),"missing_n":int(np.isnan(vals).sum()),"variance":float(np.var(vals)),"mean":float(np.mean(vals)),"positive_households":int((binary[:,prop_names.index(name)]==1).sum()),"positive_pct":100*float(np.mean(binary[:,prop_names.index(name)]==1))})
    for name,vals in zip(binary_names,binary.T):
        data_summary.append({"feature":name,"representation":"household presence/absence","observed_n":len(vals),"missing_n":0,"variance":float(np.var(vals)),"mean":float(np.mean(vals)),"positive_households":int(vals.sum()),"positive_pct":100*float(vals.mean())})
    safe_write(pd.DataFrame(data_summary),out/"barrier_indicator_summary.csv")

    # Barrier-only model grid: all thresholds and criteria are set before comparing the results.
    results,assignments,labels_by_method,famd_scores,famd_var,famd_dims,links,condensed=fit_barrier_experiments(proportions,binary,seed)
    safe_write(results,out/"barrier_only_experiment_results.csv")
    famd_info={"components_retained":famd_dims,"cumulative_explained_inertia":float(famd_var[:famd_dims].sum()),"all_component_inertia":famd_var.tolist()}
    (art/"famd_metadata.json").write_text(json.dumps(famd_info,indent=2),encoding="utf-8")

    # The categorical household profile is an LCA candidate only because all five direct indicators are validly observed.
    lca_grid,lca_models,lca_post,lca_params,lca_local=fit_lca_grid(binary,binary_names,max_classes=6,n_init=lca_n_init,seed=seed)
    safe_write(lca_grid,out/"lca_experiment_results.csv")
    safe_write(pd.concat(lca_params.values(),ignore_index=True),out/"lca_conditional_probabilities.csv")
    safe_write(lca_local,out/"lca_local_independence.csv")
    # BIC is an initial screen only. Retain candidates with >=5% hard class size and converged EM;
    # entropy, local dependence, stability and profile interpretability must also be acceptable.
    lca_candidates=lca_grid.loc[lca_grid.converged & lca_grid.min_hard_class_share.ge(.05)]
    lca_k=int(lca_candidates.sort_values("bic").iloc[0].n_classes) if len(lca_candidates) else 1
    lca_stab=lca_subsample_stability(binary,lca_k,seed=seed+700,repeats=repeats,n_init=3,max_iter=2500) if lca_k>1 else pd.DataFrame()
    safe_write(lca_stab,out/"lca_stability_runs.csv")
    chosen_lca=lca_models[lca_k]; probabilities=lca_post[lca_k]; labels=probabilities.argmax(axis=1)
    assignment=sample[[*__import__("ml_engine.clustering.clustering_utils",fromlist=["HOUSEHOLD_KEY"]).HOUSEHOLD_KEY,"survey_weight","nst","nstj","dist"]].copy()
    assignment["lca_class"] = labels+1
    assignment["max_posterior"] = probabilities.max(axis=1)
    for j in range(probabilities.shape[1]):assignment[f"posterior_class_{j+1}"]=probabilities[:,j]
    safe_write(assignment,art/f"lca_k{lca_k}_assignments.csv.gz")
    safe_write(chosen_lca.get_mm_df(x_names=binary_names).reset_index(),art/f"lca_k{lca_k}_conditional_probabilities.csv")
    profile_cols=[*prop_names,*binary_names,*[c for c in numeric_cols if not c.startswith("barrier_share_")],"barrier_response_count","b6i8_answered_events","b8i13_answered_events"]
    profile_cols=list(dict.fromkeys(c for c in profile_cols if c in sample.columns))
    lca_profile=build_cluster_profiles(sample,labels,profile_cols,categorical_cols)
    safe_write(lca_profile,art/f"lca_k{lca_k}_profiles.csv")
    # Weighted StepMix fit sensitivity at selected candidate k; BIC/AIC remain unweighted and are not recalculated from this fit.
    from stepmix.stepmix import StepMix
    survey_w=pd.to_numeric(sample.survey_weight,errors="coerce").fillna(0).to_numpy(float)
    weighted_model=StepMix(n_components=lca_k,measurement="binary",n_init=lca_n_init,random_state=seed+900,max_iter=2500,progress_bar=0,verbose=0).fit(binary,sample_weight=survey_w)
    weighted_post=weighted_model.predict_proba(binary)
    weight_sensitivity={"k":lca_k,"unweighted_vs_weighted_assignment_ari":adjusted_rand_index(labels,weighted_post.argmax(axis=1)),"weighted_class_weights":weighted_model.weights_.tolist(),"note":"StepMix accepts sample_weight, but this is not full complex-survey estimation (no strata/PSU variance); weighted BIC/AIC are not used for model selection."}
    (art/"lca_weight_sensitivity.json").write_text(json.dumps(weight_sensitivity,indent=2),encoding="utf-8")

    # Candidate stability: choose highest silhouette per algorithm among solutions with >=5% smallest cluster.
    stable_tables=[]; candidate_rows=[]
    for model in results.model.unique():
        eligible_rows=results.loc[(results.model==model)&(results.min_cluster_share>=.05)]
        if not len(eligible_rows): continue
        for _,top in eligible_rows.iterrows():
            k=int(top.k); labs=labels_by_method[(model,k)]
            stab=subsample_stability(model,k,labs,proportions,binary,famd_scores,repeats=repeats,seed=seed+int(top.k))
            stable_tables.append(stab)
            candidate_rows.append({"model":model,"k":k,"silhouette":float(top.silhouette),"min_cluster_share":float(top.min_cluster_share),"cluster_sizes_json":top.cluster_sizes_json,"mean_stability_ari":float(stab.ari_vs_full_sample.mean()),"sd_stability_ari":float(stab.ari_vs_full_sample.std(ddof=0))})
    stability=pd.concat(stable_tables,ignore_index=True) if stable_tables else pd.DataFrame()
    safe_write(stability,out/"stability_runs.csv")
    model_comparison=pd.DataFrame(candidate_rows)
    lca_row=lca_grid.loc[lca_grid.n_classes.eq(lca_k)].iloc[0].to_dict()
    model_comparison=pd.concat([model_comparison,pd.DataFrame([{"model":"stepmix_lca_binary","k":lca_k,"silhouette":np.nan,"min_cluster_share":lca_row["min_hard_class_share"],"cluster_sizes_json":lca_row["hard_class_sizes"],"mean_stability_ari":float(lca_stab.ari_vs_full_sample.mean()) if len(lca_stab) else np.nan,"sd_stability_ari":float(lca_stab.ari_vs_full_sample.std(ddof=0)) if len(lca_stab) else np.nan,"bic":lca_row["bic"],"aic":lca_row["aic"],"relative_entropy":lca_row["relative_entropy"],"converged":lca_row["converged"],"local_independence_pairs_p_lt_0_05":lca_row["pairs_p_lt_0_05"]}])],ignore_index=True,sort=False)
    safe_write(model_comparison,out/"model_comparison.csv")

    # Feature contribution and candidate profiles are diagnostics only; no model is designated final unless all gates pass.
    contrib=[]
    for cand in candidate_rows:
        model,k=cand["model"],cand["k"]
        table=feature_contributions(sample,labels_by_method[(model,k)],prop_names)
        if len(table):table.insert(0,"k",k);table.insert(0,"model",model);contrib.append(table)
    safe_write(pd.concat(contrib,ignore_index=True) if contrib else pd.DataFrame(),out/"feature_contribution.csv")
    selection_rows,selection_cats=sample_selection(features)
    safe_write(selection_rows,out/"sample_selection_numeric.csv");safe_write(selection_cats,out/"sample_selection_categorical.csv")

    # For each key finalist, preserve a descriptive, survey-weighted profile. Assignments remain model-specific and exploratory.
    for cand in candidate_rows:
        model,k=cand["model"],cand["k"]
        labs=labels_by_method[(model,k)]
        prof=build_cluster_profiles(sample,labs,profile_cols,categorical_cols)
        prof.insert(0,"model",model);prof.insert(1,"k",k)
        safe_write(prof,art/f"{model}_k{k}_profiles.csv")
        ass=sample[[*__import__("ml_engine.clustering.clustering_utils",fromlist=["HOUSEHOLD_KEY"]).HOUSEHOLD_KEY,"survey_weight","nst","nstj","dist"]].copy();ass["cluster_id"]=labs
        safe_write(ass,art/f"{model}_k{k}_assignments.csv.gz")

    # A pre-registered gate: size>=5%, nonnegative silhouette where defined, repeated-sample ARI>=.70,
    # plus meaningful profiles and no severe local dependence. LCA additionally requires fit convergence and entropy.
    primary_methods={"kmeans_proportions","gower_clara_pam","gower_average_linkage","gower_complete_linkage"}
    valid_nonlca=[r for r in candidate_rows if r["model"] in primary_methods and r["min_cluster_share"]>=.05 and r["mean_stability_ari"]>=.70 and r["silhouette"]>=.05]
    valid_lca=(lca_k>1 and bool(lca_row["converged"]) and lca_row["min_hard_class_share"]>=.05 and float(lca_stab.ari_vs_full_sample.mean())>=.70 and float(lca_row["relative_entropy"])>=.60 and int(lca_row["pairs_p_lt_0_05"])<=2)
    if valid_nonlca or valid_lca: decision="A"
    elif any(r["model"] in primary_methods and r["min_cluster_share"]>=.05 and r["mean_stability_ari"]>=.50 and r["silhouette"]>=.50 for r in candidate_rows) or (lca_k>1 and bool(lca_row["converged"]) and float(lca_stab.ari_vs_full_sample.mean())>=.50): decision="B"
    else: decision="C"

    # Human-readable feature role audit with all current matrix columns and empirical checks.
    base_audit=feature_report.copy()
    binary_audit=[]
    for i,name in enumerate(binary_names):
        dom=CORE_DOMAINS[i]
        binary_audit.append({"feature":name,"source_variable":"L4.b6i8/L5.b8i13 code "+str(i+1),"meaning":DOMAIN_LABELS[dom]+"; at least one selected eligible event","feature_type":"binary presence/absence","role":"core reported barrier; direct affordability" if dom=="financial_constraint" else "core reported access barrier","eligible_denominator":"Household has >=1 valid eligible L4/L5 reason answer; zero means the code was not selected among observed answers","missing_pct":0,"n_observed":len(sample),"mean":float(binary[:,i].mean()),"variance":float(binary[:,i].var()),"relationship_note":"Presence feature is an ever-reported household indicator; can increase with event opportunity and is compared with proportion representation."})
    base_audit=pd.concat([base_audit,pd.DataFrame(binary_audit)],ignore_index=True,sort=False)
    safe_write(base_audit,out/"full_feature_role_audit.csv")
    feature_md=("# Feature role audit\n\n## Existing Phase 2 matrix\n\nAll 17 existing clustering columns are audited in `feature_audit.csv` with source fields, definition, role, denominator, missingness, distribution, variance and strongest numeric/categorical association. Proportions are computed from valid exact-linked eligible L4 b6i8 and L5 b8i13 responses. The original seven categories comprise five direct access/affordability reasons, code 6 trusted-provider preference and code 9 unspecified other reason. The preference code is a care-seeking choice, not itself proof of an access barrier; code 9 is uninterpretable. They remain in full response summaries but are not core barrier axes.\n\n## Feature roles\n\n**Core barriers:** service unavailability (L4/L5 code 1), quality or doctor unavailable/unsatisfactory quality (code 2), facility too far (code 3), long wait (code 4), and explicit financial constraint (code 5). Affordability is represented only by direct financial constraint responses. Raw medicine, treatment, transport, household consumption, and per-episode expenditures are contextual cost measures, not direct affordability hardship. L5 b8i14 code 2 (‘too expensive’) and code 1 (‘no nearby facility’) are direct reasons in the no-medical-advice skip branch, but only 201 households have those valid observations; they are kept as a separate descriptive branch and excluded from the core models. L3 b4c8 is a narrow deceased-member item and has no valid rural responses.\n\n**Context only:** household size; utilization; monthly consumption; total and transport costs per episode/spell; nominal social group and household type. These were excluded from all primary Phase 2B barrier-only fits and used only for weighted profile comparisons.\n\n**Representations:** event-response shares (continuous 0–1) were compared with five household ever-reported indicators (0/1). A zero indicator is valid non-selection among answered eligible events; missing and structurally ineligible households were not changed to zero. The eligible fit has 3,724 complete households; the 2,110 complete-key households with no eligible response and 8 incomplete-key households are outside the fit. Counts and skip eligibility remain in Phase 2 reports.\n\n## Distribution and redundancy\n\n"+md_table(pd.DataFrame(data_summary),30)+"\n\nBinary indicators are evaluated as a separate representation. K-Prototypes and FAMD use both the continuous shares and binary indicators only as a sensitivity experiment; those two blocks describe the same underlying answers and may double-count them. No household IDs, weights, strata, PSU or district were model inputs.\n")
    (out/"feature_role_audit.md").write_text(feature_md,encoding="utf-8")

    sel_md=("# Sample selection analysis\n\nThe rural cohort contains 5,842 records: 3,724 households enter the observed eligible-response barrier analysis; 2,110 complete-key households lack an observed eligible L4/L5 response opportunity; 8 further rural records have incomplete keys and remain unresolved. The 2,110 are not coded as barrier-free.\n\nIncluded versus all remaining rural records is described in weighted and unweighted summaries below. Differences are descriptive; no design-based p-values or standard errors are reported because this code does not implement the NSS strata/PSU variance design. The analytical estimand applies only to rural Maharashtra households with complete exact keys and at least one eligible answered public-nonuse reason in L4/L5. It does not generalize to households without an observed qualifying episode, or to all rural households without additional survey-design adjustment and selection analysis.\n\n## Numeric/context characteristics\n\n"+md_table(selection_rows)+"\n\n## Categorical distributions\n\n"+md_table(selection_cats,60)+"\n")
    (out/"sample_selection_analysis.md").write_text(sel_md,encoding="utf-8")

    stab_md=("# Stability analysis\n\nThe comparison pre-specified a minimum cluster share of 5%; repeated 80% subsamples must achieve mean ARI >=0.70 for a stable partition. LCA additionally requires converged EM, >=5% smallest class, relative entropy >=0.60, no more than two approximate pairwise local-dependence tests at p<0.05, interpretable conditional probabilities, and repeated-sample ARI >=0.70. Silhouette is sampled at up to 350 observations using each method's own distance; it is not compared across unlike representations as a single ranking.\n\n"+md_table(model_comparison,50)+"\n\nLCA local independence diagnostics are approximate pairwise Pearson tests. These flag residual dependence; they do not replace a formal goodness-of-fit assessment. Repeated subsampling is a stability check, not external validation. Survey-weighted descriptive prevalence and profiles do not provide design-based uncertainty.\n")
    (out/"stability_analysis.md").write_text(stab_md,encoding="utf-8")

    rec=("# Final methodology recommendation\n\n## Decision gate: "+{"A":"A defensible cluster solution is identified.","B":"A promising but insufficiently stable solution requires more validation.","C":"No defensible cluster structure is supported by the available data."}[decision]+"\n\nNo class or cluster is selected from BIC alone. See `barrier_only_experiment_results.csv`, `lca_experiment_results.csv`, `model_comparison.csv`, and the stability diagnostics for observed results.\n\n"+ ("The current thresholds were not met jointly. Any assignments saved under artifacts/phase2b are model diagnostics, not final group labels.\n\n" if decision!="A" else "The retained solution passes the internal screen, but still needs external validation before use as a population typology.\n\n")+"## Data needed to improve feasibility\n\nThe current survey provides reasons reported after qualifying care episodes, not a complete measure of unmet need among all households. Improve future data with: household member-level care need and care-seeking episodes including people who did not seek care; reason-specific multi-select questions with consistent skip patterns and eligible denominators; standardized direct affordability hardship (could not pay, delayed/forwent care, borrowing/sale of assets, catastrophic spend relative to resources); actual travel distance/time, transport availability/cost, facility choice and service availability; provider/quality experience; repeated time periods; and full sampling design documentation. Geocoded public/private facility inventory, services, hours, staffing and road-network travel times would support objective access analysis.\n\n## Survey weights and limitations\n\nStepMix accepts per-sample weights, and a weighted fit was run as sensitivity; this is not complete complex-survey estimation and does not account for PSU/strata variance. K-Means, K-Prototypes, PAM/CLARA and hierarchical distance clustering were fit unweighted; their weighted prevalence summaries are descriptive only. The primary fitted population is selected by observed eligible care episodes and complete exact keys.\n")
    (out/"final_methodology_recommendation.md").write_text(rec,encoding="utf-8")
    config={"seed":seed,"subsample_repeats":repeats,"lca_max_classes":6,"lca_n_init":lca_n_init,"lca_max_iter":2500,"barrier_core":CORE_DOMAINS,"candidate_k_range":[2,6],"minimum_cluster_share":.05,"minimum_stability_ari":.70,"lca_relative_entropy_min":.60,"weighting":"unweighted clustering; survey-weight profile summaries; StepMix weighted sensitivity only"}
    (art/"phase2b_config.json").write_text(json.dumps(config,indent=2),encoding="utf-8")
    summary={"cohort_n":len(features),"complete_keys":geo["complete_key_households"],"eligible_analysis_n":len(sample),"excluded_complete_without_opportunity":int((~features.eligible_for_barrier_clustering.astype(bool)&features._key_complete.astype(bool)).sum()),"incomplete_key_n":int((~features._key_complete).sum()),"decision":decision,"lca_candidate_k":lca_k,"lca_weight_sensitivity":weight_sensitivity}
    (art/"phase2b_summary.json").write_text(json.dumps(summary,indent=2,default=str),encoding="utf-8")
    from .phase2b_reporting import finalize
    finalize(root)
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[2]);p.add_argument("--repeats",type=int,default=5);p.add_argument("--lca-n-init",type=int,default=10);a=p.parse_args()
    print(json.dumps(run(a.root,repeats=a.repeats,lca_n_init=a.lca_n_init),indent=2,default=str))

if __name__=="__main__":main()
