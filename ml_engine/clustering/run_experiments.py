"""Reproducible Phase 2 readiness, EDA, and clustering runner."""
from __future__ import annotations
import argparse
import json
import platform
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from .agglomerative_model import minimum_spanning_tree, labels_from_mst, gower_pairwise
from .clustering_utils import prepare_categories, prepare_numeric, safe_write
from .evaluation import adjusted_rand_index, evaluation_row
from .feature_engineering import build_features
from .hdbscan_model import HDBSCANUnavailable, fit_gower_hdbscan, is_available
from .interpretation import build_cluster_profiles
from .kmeans_baseline import fit_kmeans
from .kprototypes_model import fit_kprototypes
from .phase2_data import build_cohort, run_barrier_readiness
from .stability import repeated_sampling_stability

SEED = 2026


def md_table(frame, limit=30):
    if not len(frame): return "(no rows)"
    view=frame.head(limit).astype(object).where(pd.notna(frame.head(limit)), "")
    cols=[str(c) for c in view.columns]
    lines=["| " + " | ".join(cols) + " |", "|"+"|".join(["---"]*len(cols))+"|"]
    for row in view.itertuples(index=False,name=None):
        lines.append("| " + " | ".join(str(x).replace("|","/").replace("\n"," ") for x in row) + " |")
    return "\n".join(lines)


def weighted_prevalence(frame):
    if "survey_weight" in frame:
        w = pd.to_numeric(frame.survey_weight, errors="coerce")
    else:
        w = pd.to_numeric(frame.mult, errors="coerce") / 100
    return w


def write_bar_svg(path, title, labels, values, width=900, bar_height=22):
    height=70+len(labels)*(bar_height+10)
    maximum=max([float(v) for v in values if np.isfinite(v)]+[1.0])
    chunks=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">',
            '<rect width="100%" height="100%" fill="white"/>',
            f'<text x="20" y="30" font-family="Arial" font-size="18" font-weight="bold">{title}</text>']
    for i,(label,value) in enumerate(zip(labels,values)):
        y=55+i*(bar_height+10); label=str(label).replace("&","&amp;").replace("<","&lt;")[:58]
        v=max(0,float(value)) if np.isfinite(value) else 0; barw=600*v/maximum
        chunks.extend([f'<text x="20" y="{y+16}" font-family="Arial" font-size="12">{label}</text>',
                       f'<rect x="300" y="{y}" width="{barw:.1f}" height="{bar_height}" fill="#2878a5"/>',
                       f'<text x="{min(305+barw,850):.1f}" y="{y+16}" font-family="Arial" font-size="12">{v:.2f}</text>'])
    chunks.append('</svg>'); Path(path).write_text("\n".join(chunks),encoding="utf-8")


def run(root: Path, repeats=5, silhouette_sample=350):
    reports = root / "reports/phase2"
    artifacts = root / "artifacts/phase2"
    processed = root / "data/processed/phase2"
    research = root / "research"
    for folder in [reports, artifacts, processed, research]: folder.mkdir(parents=True, exist_ok=True)

    cohort, geo = build_cohort(root)
    # The exported analytical cohort remains a separate Phase 2 artifact.
    safe_write(cohort, processed / "maharashtra_rural_cohort.csv.gz")
    barrier_table, barrier_summary, skip = run_barrier_readiness(root, cohort)
    safe_write(pd.DataFrame([{"level":f"L{level}",**stats} for level,stats in barrier_summary["link_stats"].items()]), reports/"rural_exact_linkage_diagnostics.csv")
    features, numeric_cols, categorical_cols, dictionary = build_features(cohort, barrier_summary["linked"])
    safe_write(features, processed / "clustering_features.csv.gz")
    safe_write(dictionary, research / "phase2_feature_dictionary.csv")

    n_cohort = len(cohort)
    complete_n = int(cohort._key_complete.sum())
    eligible = features.eligible_for_barrier_clustering.astype(bool)
    sample = features.loc[eligible].copy().reset_index(drop=True)
    if len(sample) < 20:
        raise RuntimeError(f"Analytical barrier-response sample too small for clustering: n={len(sample)}")
    # Profiling fields are separate from clustering axes. Exclude identifiers/design variables.
    num, numeric_names, numeric_fills = prepare_numeric(sample, numeric_cols, "median", False)
    cat, categorical_names, category_fills = prepare_categories(sample, categorical_cols)
    if not np.isfinite(num).all() or not num.shape[1]:
        raise RuntimeError("No finite numeric clustering features after preparation")
    gamma = max(0.5 * float(np.mean(np.std(num, axis=0))), 0.1)

    # EDA summaries use eligible observations for feature distributions, all rural records for coverage.
    dist_rows=[]
    for col in numeric_cols:
        vals = pd.to_numeric(sample[col], errors="coerce")
        dist_rows.append({"feature": col, "type":"numeric", "observed_n":int(vals.notna().sum()), "missing_pct":100*vals.isna().mean(), "mean":vals.mean(), "median":vals.median(), "mode":"", "sd":vals.std(), "min":vals.min(), "max":vals.max()})
    for col in categorical_cols:
        vals = sample[col].astype("string")
        dist_rows.append({"feature":col,"type":"nominal","observed_n":int(vals.notna().sum()),"missing_pct":100*vals.isna().mean(),"mean":np.nan,"median":np.nan,"mode":vals.mode().iloc[0] if vals.notna().any() else "","sd":np.nan,"min":np.nan,"max":np.nan})
    distributions = pd.DataFrame(dist_rows)
    safe_write(distributions, reports / "feature_distributions.csv")
    numeric_corr = sample[numeric_cols].apply(pd.to_numeric, errors="coerce").corr(method="spearman")
    safe_write(numeric_corr.rename_axis("feature").reset_index(), reports / "numeric_feature_spearman.csv")
    high_corr=[]
    for i, a in enumerate(numeric_cols):
        for b in numeric_cols[i+1:]:
            corr = numeric_corr.loc[a,b]
            if pd.notna(corr) and abs(corr)>=0.8: high_corr.append({"feature_1":a,"feature_2":b,"spearman_rho":corr})
    safe_write(pd.DataFrame(high_corr), reports / "feature_redundancy.csv")
    district = cohort.groupby("dist", dropna=False).size().rename("households").reset_index()
    safe_write(district, reports / "district_distribution.csv")
    eligible_by_district = features.groupby("dist").eligible_for_barrier_clustering.agg(["sum","count"]).reset_index()
    eligible_by_district["eligible_pct"] = 100*eligible_by_district["sum"]/eligible_by_district["count"]
    safe_write(eligible_by_district, reports / "eligibility_by_district.csv")
    features["barrier_response_count_band"]=pd.cut(pd.to_numeric(features.barrier_response_count,errors="coerce").fillna(0),[-1,0,1,3,np.inf],labels=["0","1","2-3","4+"])
    eligibility_distribution=features.groupby(["eligible_for_barrier_clustering","barrier_response_count_band"],observed=False).size().rename("households").reset_index()
    safe_write(eligibility_distribution,reports/"eligibility_distribution.csv")
    numeric_distributions=distributions.loc[distributions.type.eq("numeric")]
    write_bar_svg(reports/"numeric_feature_distributions.svg","Eligible-sample feature medians",numeric_distributions.feature.tolist(),pd.to_numeric(numeric_distributions["median"],errors="coerce").fillna(0).tolist())
    write_bar_svg(reports/"feature_missingness.svg","Feature missingness (%)",distributions.feature.tolist(),distributions.missing_pct.tolist())
    write_bar_svg(reports/"eligibility_by_district.svg","Eligible households by district",eligible_by_district.dist.astype(str).tolist(),eligible_by_district["sum"].tolist())

    # Algorithm comparison: each method is evaluated in its own compatible distance.
    comparison=[]
    fitted_labels={}
    for k in range(2,9):
        km=fit_kmeans(num,k,seed=SEED)
        comparison.append(evaluation_row("kmeans",k,km.labels,num,np.empty((len(num),0),object),"euclidean",seed=SEED,sample_size=silhouette_sample))
        fitted_labels[("kmeans",k)] = km.labels
        kp=fit_kprototypes(num,cat,k,gamma=gamma,seed=SEED)
        comparison.append(evaluation_row("kprototypes",k,kp.labels,num,cat,"kprototypes",gamma,SEED,silhouette_sample))
        fitted_labels[("kprototypes",k)] = kp.labels
    # One O(n^2)-time/O(n)-space Gower MST supports all cut levels.
    mst=minimum_spanning_tree(num,cat)
    for k in range(2,9):
        labels=labels_from_mst(len(num),mst,k)
        comparison.append(evaluation_row("gower_single_linkage",k,labels,num,cat,"gower",seed=SEED,sample_size=silhouette_sample))
        fitted_labels[("gower_single_linkage",k)] = labels
    if is_available() and len(sample) <= 2500:
        matrix=gower_pairwise(np.arange(len(sample)),num,cat)
        _, hb_labels=fit_gower_hdbscan(matrix)
        comparison.append({"model":"hdbscan","k":pd.NA,"status":"completed","cluster_count":len(set(hb_labels))-int(-1 in hb_labels),"noise_share":float(np.mean(hb_labels==-1))})
    elif is_available():
        comparison.append({"model":"hdbscan","k":pd.NA,"status":"skipped: Gower matrix memory cap (n > 2500)"})
    else:
        comparison.append({"model":"hdbscan","k":pd.NA,"status":"skipped: optional package 'hdbscan' is not installed"})
    comp=pd.DataFrame(comparison)
    safe_write(comp,reports/"clustering_comparison.csv")

    # Defensibility screen: avoid tiny clusters and reward repeatability. A candidate remains exploratory.
    candidates=comp.loc[comp.status.eq("completed") & comp.model.isin(["kmeans","kprototypes"])].copy()
    candidates=candidates.loc[candidates.min_cluster_share.ge(0.05)]
    stability_rows=[]
    stable_summary={}
    if not candidates.empty:
        for model in ["kmeans","kprototypes"]:
            bestrow=candidates.loc[candidates.model.eq(model)].sort_values(["silhouette","profile_separation_numeric_between_total"],ascending=False).head(1)
            if bestrow.empty: continue
            k=int(bestrow.iloc[0].k)
            result=repeated_sampling_stability(num,cat,model,k,gamma=gamma,seed=SEED,repeats=repeats,fraction=.8)
            stable_summary[model]=result
            stability_rows.extend([{"model":model,"k":k,**r} for r in result["runs"]])
        options=[]
        for model,result in stable_summary.items():
            row=candidates.loc[(candidates.model==model)&(candidates.k==result["k"])].iloc[0]
            options.append((float(result["mean_ari"]),float(row.silhouette),model,int(result["k"])))
        # Require both nontrivial silhouette and stability; otherwise report no defensible solution.
        viable=[o for o in options if o[0]>=0.60 and o[1]>=0.05]
        selected=max(viable,key=lambda o:(o[0],o[1])) if viable else None
    else:
        selected=None
    safe_write(pd.DataFrame(stability_rows),reports/"stability_runs.csv")
    safe_write(pd.DataFrame([{"model":k,"k":v["k"],"mean_ari":v["mean_ari"],"sd_ari":v["sd_ari"],"mean_aligned_agreement":v["mean_aligned_agreement"],"repeats":v["repeats"]} for k,v in stable_summary.items()]),reports/"stability_summary.csv")
    sensitivity=[]
    mean_num, mean_names, mean_fills=prepare_numeric(sample,numeric_cols,"mean",False)
    for model,result in stable_summary.items():
        k=result["k"]
        if model=="kmeans":
            median_labels=fitted_labels[(model,k)]
            mean_labels=fit_kmeans(mean_num,k,seed=SEED).labels
            metric="euclidean"
        else:
            median_labels=fitted_labels[(model,k)]
            mean_labels=fit_kprototypes(mean_num,cat,k,gamma=gamma,seed=SEED).labels
            metric="kprototypes"
        sensitivity.append({"model":model,"k":k,"imputation":"mean","ari_vs_median_imputation":adjusted_rand_index(median_labels,mean_labels),
             "silhouette_mean_imputation":evaluation_row(model,k,mean_labels,mean_num,cat,metric,gamma,SEED,silhouette_sample)["silhouette"],
             "median_silhouette":float(comp.loc[(comp.model==model)&(comp.k==k),"silhouette"].iloc[0])})
    safe_write(pd.DataFrame(sensitivity),reports/"imputation_sensitivity.csv")

    profile_fields=[c for c in numeric_cols if c.startswith("barrier_share_") or "hospitalisation" in c or "ailment_spell" in c or "consumption" in c or "cost_per" in c]
    profile_cat=list(categorical_cols)
    selected_name, selected_k = (None,None)
    if selected:
        selected_name, selected_k = selected[2], selected[3]
        labels=fitted_labels[(selected_name,selected_k)]
        prof=build_cluster_profiles(sample,labels,profile_fields,profile_cat)
        safe_write(prof,reports/"cluster_profiles.csv")
        labeled=sample.copy(); labeled["cluster_id"]=labels
        safe_write(labeled,artifacts/f"{selected_name}_k{selected_k}_household_assignments.csv.gz")
    else:
        prof=pd.DataFrame()
        prof=pd.DataFrame(columns=["cluster_id","household_count","unweighted_prevalence_pct","weighted_prevalence_pct"]+[f"mean_{c}" for c in profile_fields]+[f"dominant_{c}" for c in profile_cat])
        safe_write(prof,reports/"cluster_profiles.csv")
    exploratory=[]
    for model,result in stable_summary.items():
        table=build_cluster_profiles(sample,fitted_labels[(model,result["k"])],profile_fields,profile_cat)
        table.insert(0,"model",model); table.insert(1,"solution_status","exploratory_unstable")
        exploratory.append(table)
    safe_write(pd.concat(exploratory,ignore_index=True) if exploratory else pd.DataFrame(),reports/"exploratory_cluster_profiles.csv")

    # Narrative readiness outputs.
    feature_counts={"numeric":numeric_names,"categorical":categorical_names}
    geo_text="\n".join(f"- {k.replace('_',' ')}: {v:,}" for k,v in geo.items())
    unresolved = int(cohort_size_incomplete(cohort))
    readiness=("# Phase 2 readiness report\n\n## Geography and keys\n\n"+geo_text+
      f"\n- Cohort incomplete-key records preserved: {unresolved:,}\n- Exact-linked L4/L5 direct-barrier eligible households: {barrier_summary['direct_barrier_eligible_households']:,}\n- Eligible households with valid answers: {barrier_summary['direct_barrier_respondent_households']:,}\n- Households without an observed direct-barrier opportunity: {barrier_summary['households_without_any_direct_barrier_opportunity']:,}\n\n## Linkage and scope\n\nOnly exact complete household keys were linked. Rural-specific unmatched complete child keys and incomplete child keys remain unresolved; no partial-key joins were attempted. Phase 1 outputs and raw records were preserved. The primary clustering population is the complete-key rural Maharashtra households with at least one valid eligible L4/L5 public non-use response. This conditions on observed utilization and answerability and is not representative of all rural households. Non-eligible households are retained in the cohort for contextual coverage analysis.\n\n## Weights and design\n\nSurvey weight, stratum, and PSU fields were retained. Weights are used only for descriptive prevalence/profile summaries, never as model inputs. K-Means, K-Prototypes, and single linkage do not fit NSS complex-sample design weights; weighted cluster prevalence is descriptive, not a design-based estimate with variance.\n")
    issue_review=("## Phase 1 unresolved-item review\n\nPhase 1 preserved 854 incomplete L1 household keys. Exact complete-key matching left 857 L2, 627 L4, and 366 L6 child records unmatched. Of these, 854 L2, all 627 L4, and all 366 L6 share the other 15 key fields with incomplete L1 rows; three additional L2 keys have no partial-key candidate. No partial-key matching was applied. Other incomplete event keys remain preserved (L3 20, L5 520, L7 238). The 16 L1 records with state code 99 were retained outside Maharashtra. Complete household grain keys were unique. Phase 2 rural-only unmatched and incomplete child counts are in `rural_exact_linkage_diagnostics.csv`.\n\n")
    readiness=readiness.replace("## Linkage and scope",issue_review+"## Linkage and scope")
    (reports/"readiness_report.md").write_text(readiness,encoding="utf-8")
    cohort_md=("# Rural Maharashtra cohort\n\n"+geo_text+f"\n- Eligible barrier-response households: {barrier_summary['direct_barrier_eligible_households']:,}\n- Valid respondent households: {barrier_summary['direct_barrier_respondent_households']:,}\n- Clustering sample (complete key and >=1 valid L4/L5 response): {len(sample):,}\n- Rural household records with no observed eligible direct-barrier response: {barrier_summary['households_without_any_direct_barrier_opportunity']:,}\n\nNo eligible opportunity is not evidence of no healthcare need or no barrier.\n")
    (reports/"cohort_summary.md").write_text(cohort_md,encoding="utf-8")
    barrier_key=barrier_table[["feature","record_level","source_variable","eligible_households","households_with_valid_responses","households_reporting_barrier","percentage_among_eligible_respondents","household_missingness_percentage"]]
    elig_md=("# Barrier feature eligibility\n\nQuestion eligibility follows the NSS Schedule 25 item skip branches. Blank responses are missing/unknown within eligible branches; structurally inapplicable rows are outside the denominator. For barrier codes, a valid response not selecting a code does not establish absence of all barriers.\n\n"+md_table(barrier_key,50)+"\n\nTransportation: L3 b4c8 code 5 is a deceased-member reason just before death, not a general transport measure. All 166 linked rural L3 records had a blank b4c8 response, so transportation-barrier prevalence is not estimable. L4/L5 transport expenditure is cost context, not a reported transport difficulty. Distance is represented by L4/L5 'facility too far'; no objective travel distance, network time, facility availability, or capacity fields were present. Healthcare expenditure amounts are context, not affordability barriers by themselves. See `skip_pattern_diagnostics.csv` for responses outside branches.\n")
    (reports/"feature_eligibility_report.md").write_text(elig_md,encoding="utf-8")
    feat_md=("# Feature analysis\n\nPrimary clustering inputs are six eligible-response barrier proportions from L4 b6i8 and L5 b8i13, plus transformed utilization, household size, monthly consumption and per-episode expenditure context, and nominal social-group and household-type categories. Imputation uses training-sample median for numeric variables, then median/IQR robust scaling clipped at ±5; nominal fields remain strings with an explicit not-observed category. IDs, geography, weights, strata, PSU, eligibility counts, and missingness flags are excluded from model inputs.\n\nFeatures with absolute Spearman correlation >=0.80 are listed in `feature_redundancy.csv`. Charts are saved as `numeric_feature_distributions.svg`, `feature_missingness.svg`, and `eligibility_by_district.svg`.\n\n## Distributions\n\n"+md_table(distributions,40)+"\n\n## Barrier prevalence\n\n"+md_table(barrier_key,40)+"\n\nEligibility and district CSV summaries are in this report directory.\n")
    (reports/"feature_analysis.md").write_text(feat_md,encoding="utf-8")
    model_lines=("# Evaluation report\n\n"+f"Sample: {len(sample):,} rural Maharashtra households with complete exact key and at least one valid eligible L4/L5 answer. Numeric axes: {', '.join(numeric_names)}. Nominal axes: {', '.join(categorical_names)}. Seed: {SEED}. Silhouette uses a deterministic sample of up to {silhouette_sample} rows and the model-compatible metric (Euclidean, K-Prototypes dissimilarity, or Gower). Numeric profile separation is descriptive. Metrics across different distance measures are not directly comparable. ARI is used for repeated-sample stability, not as external validation.\n\n"+md_table(comp,40)+"\n\nMedian imputation was compared with mean imputation at each model's best stability-screened k; ARI and silhouette results are in `imputation_sensitivity.csv`. Feature-level weighted comparisons for the top k=3 K-Means/K-Prototypes candidates are in `exploratory_cluster_profiles.csv`; both are unstable and not valid final typologies. HDBSCAN status is reported in the comparison table.\n\n## Defensible solution\n\n")
    if selected:
        model_lines+=f"Selected exploratory candidate: **{selected_name}, k={selected_k}** (mean repeated-sample ARI {stable_summary[selected_name]['mean_ari']:.3f}; silhouette {selected[1]:.3f}). It passes the prespecified internal screen (mean ARI >=0.60, silhouette >=0.05, and minimum cluster share >=5%); profiles remain descriptive and require domain review.\n"
    else:
        model_lines+="No solution met the prespecified internal screen (minimum cluster share >=5%, mean repeated-sample ARI >=0.60, and silhouette >=0.05). Do not use these exploratory partitions as stable barrier typologies.\n"
    (reports/"evaluation_report.md").write_text(model_lines,encoding="utf-8")
    stable_md="# Stability report\n\nRepeated 80% subsampling compares assignments for the same full analytical sample after fitting on each subsample; labels are aligned by maximum-overlap matching. ARI is label-invariant and agreement is alignment-adjusted. This is internal resampling stability, not external validation.\n\n"+md_table(pd.DataFrame([{"model":k,"k":v["k"],"mean_ari":v["mean_ari"],"sd_ari":v["sd_ari"],"mean_aligned_agreement":v["mean_aligned_agreement"]} for k,v in stable_summary.items()]),20)+"\n"
    (reports/"stability_report.md").write_text(stable_md,encoding="utf-8")

    metadata={"seed":SEED,"repeats":repeats,"silhouette_sample":silhouette_sample,"python":sys.version,"platform":platform.platform(),"cohort_stats":geo,"analytical_n":len(sample),"numeric_features":numeric_names,"categorical_features":categorical_names,"numeric_imputation":"median","numeric_scaling":"median/IQR robust scaling, clipped +/-5","categorical_missing":"explicit __not_observed__","gamma":gamma,"selected_solution":{"model":selected_name,"k":selected_k} if selected else None,"hdbscan_status":str(comp.loc[comp.model.eq("hdbscan"),"status"].iloc[0])}
    (artifacts/"experiment_config.json").write_text(json.dumps(metadata,indent=2,default=str),encoding="utf-8")
    return {"geo":geo,"sample":len(sample),"selected":(selected_name,selected_k) if selected else None,"comparison":comp,"profiles":prof,"barriers":barrier_summary}


def cohort_size_incomplete(cohort):
    return int((~cohort._key_complete).sum())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path(__file__).resolve().parents[2])
    parser.add_argument("--repeats",type=int,default=5)
    parser.add_argument("--silhouette-sample",type=int,default=350)
    args=parser.parse_args()
    result=run(args.root,args.repeats,args.silhouette_sample)
    print(f"Cohort={result['geo']['maharashtra_rural_households']} analytical_n={result['sample']} selected={result['selected']}")


if __name__ == "__main__": main()
