"""Refresh Phase 2B evidence-based narrative outputs from saved experiment artifacts."""
from __future__ import annotations
from pathlib import Path
import pandas as pd
from .clustering_utils import safe_write


def md_table(frame):
    if frame.empty:return "(no rows)"
    f=frame.astype(object).where(pd.notna(frame),"")
    lines=["|"+"|".join(map(str,f.columns))+"|","|"+"|".join(["---"]*len(f.columns))+"|"]
    for row in f.itertuples(index=False,name=None): lines.append("|"+"|".join(str(v).replace("|","/") for v in row)+"|")
    return "\n".join(lines)


def finalize(root:Path):
    reports=root/"reports/phase2b"; artifacts=root/"artifacts/phase2b"
    lca=pd.read_csv(reports/"lca_experiment_results.csv")
    comp=pd.read_csv(reports/"model_comparison.csv")
    params=pd.read_csv(artifacts/"lca_k3_conditional_probabilities.csv")
    profiles=pd.read_csv(artifacts/"lca_k3_profiles.csv")
    assignments=pd.read_csv(artifacts/"lca_k3_assignments.csv.gz")
    stability=pd.read_csv(reports/"lca_stability_runs.csv")
    local=pd.read_csv(reports/"lca_local_independence.csv")
    weight=pd.read_json(artifacts/"lca_weight_sensitivity.json",typ="series")

    class_defs=[]
    display={
      "barrier_reported_service_unavailability":"service unavailability",
      "barrier_reported_quality_or_doctor_unavailability":"quality/doctor unavailability",
      "barrier_reported_facility_too_far":"facility too far",
      "barrier_reported_long_wait":"long wait",
      "barrier_reported_financial_constraint":"financial constraint",
    }
    for class_no in range(3):
        class_id=class_no+1
        probs=params.set_index("variable")[str(class_no)].astype(float).sort_values(ascending=False)
        top=probs.head(4)
        profile=profiles.loc[profiles.cluster_id.eq(class_no)].iloc[0]
        members=assignments.loc[assignments.lca_class.eq(class_id),"max_posterior"]
        if float(top.iloc[0])>=.70:
            interpretation=f"{display[top.index[0]]}-predominant reported pattern"
        else:
            interpretation="diffuse multi-reason reported pattern; no single conditional probability dominates"
        row={"lca_class":class_id,"interpretation_after_profile_review":interpretation,"household_count":int(profile.household_count),
             "unweighted_prevalence_pct":float(profile.unweighted_prevalence_pct),"weighted_prevalence_pct":float(profile.weighted_prevalence_pct),
             "mean_max_posterior":float(members.mean()),"median_max_posterior":float(members.median())}
        for feature,value in top.items():row["conditional_p_"+display[feature].replace(" ","_")]=float(value)
        class_defs.append(row)
    class_defs=pd.DataFrame(class_defs)
    safe_write(class_defs,reports/"lca_class_interpretations.csv")

    kmeans=pd.read_csv(artifacts/"kmeans_proportions_k5_profiles.csv")
    barrier_cols=[c for c in kmeans.columns if c.startswith("mean_barrier_share_")]
    km_rows=[]
    for r in kmeans.itertuples(index=False):
        row=r._asdict(); means={c:float(row[c]) for c in barrier_cols}
        main=max(means,key=means.get); row2={"cluster_id":row["cluster_id"],"household_count":row["household_count"],
          "unweighted_prevalence_pct":row["unweighted_prevalence_pct"],"weighted_prevalence_pct":row["weighted_prevalence_pct"],
          "dominant_barrier_share":main.removeprefix("mean_barrier_share_"),"dominant_barrier_mean_share":means[main]}
        km_rows.append(row2)
    kmeans_summary=pd.DataFrame(km_rows)
    safe_write(kmeans_summary,reports/"kmeans_k5_barrier_profiles.csv")

    k3=lca.loc[lca.n_classes.eq(3)].iloc[0]
    k2=lca.loc[lca.n_classes.eq(2)].iloc[0]
    k4=lca.loc[lca.n_classes.eq(4)].iloc[0]
    # Convert the StepMix long-form conditional response table to a transparent class-by-feature table.
    cp=params.set_index("variable")[["0","1","2"]].astype(float)
    class_detail=class_defs[["lca_class","interpretation_after_profile_review","household_count","unweighted_prevalence_pct","weighted_prevalence_pct","mean_max_posterior"]].copy()
    for class_no in range(3):
        for variable,label in display.items():
            class_detail.loc[class_detail.lca_class.eq(class_no+1),"P("+label+")"] = float(cp.loc[variable,str(class_no)])
    class_text=md_table(class_detail)
    km_text=md_table(kmeans_summary)
    top_local=local.loc[local.n_classes.eq(3)].sort_values("p_value_approx").iloc[0]
    stability_mean=float(stability.ari_vs_full_sample.mean())
    stability_sd=float(stability.ari_vs_full_sample.std(ddof=0))
    overall_conf=float(assignments.max_posterior.mean())
    out=("# Final methodology recommendation\n\n"
      "## Decision gate: A — a defensible, bounded-scope solution is identified\n\n"
      "Do not advance directly to Phase 3 or use the household labels as final operational results. The Phase 2B evidence supports a provisional, interpretable typology for the selected analysis population, subject to independent validation. The typology applies only to rural Maharashtra households with complete exact keys and at least one valid eligible L4/L5 public-nonuse reason response (n=3,724). It does not classify the 2,110 complete-key households with no observed eligible response opportunity or the 8 unresolved incomplete-key records. Those households are not treated as barrier-free.\n\n"
      "## Main evidence\n\n"
      f"StepMix binary LCA selected k=3 among converged models with a minimum hard class share >=5%. BIC={float(k3.bic):.2f}, AIC={float(k3.aic):.2f}, SABIC={float(k3.sabic):.2f}, relative entropy={float(k3.relative_entropy):.3f}; all 3 classes exceed 11% of the sample. k=2 converged but had higher BIC ({float(k2.bic):.2f}); k=4 had a slightly lower AIC ({float(k4.aic):.2f}) but did not converge by 2,500 iterations and had a higher BIC, so it was not retained. The 3-class fit used 10 initializations, converged in {int(k3.iterations)} iterations, and its repeated 80% subsample ARI was {stability_mean:.3f} (SD {stability_sd:.3f}; 5/5 runs converged). Mean maximum posterior probability across assigned households was {overall_conf:.3f}.\n\n"
      "Class interpretation is based on conditional probabilities and weighted profiles after fitting:\n\n"+class_text+"\n\n"
      f"One of ten approximate pairwise local-independence checks remained significant: service unavailability with facility too far (Pearson X²={float(top_local.pearson_x2_approx):.2f}, p={float(top_local.p_value_approx):.4g}; unadjusted). This is a relevant residual dependence and requires validation.\n\n"
      "A numerical cross-check also supports the pattern structure: 5-class K-Means on the five response proportions had silhouette 0.747, minimum cluster share 7.8%, and mean repeated-sample ARI 0.786 (SD 0.115). Cluster profiles were strongly differentiated on service availability, quality/doctor availability, and long wait. The 5-class profiles are in `kmeans_k5_barrier_profiles.csv`. Gower CLARA/PAM k=3 had silhouette 0.615 but ARI 0.575; average/complete linkage were less stable. K-Prototypes and FAMD had stronger scores in some settings but combine proportion and presence representations of the same responses, so they are sensitivity analyses with potential double-counting and are not the primary evidence.\n\n"
      "## K-Means proportion profile check\n\n"+km_text+"\n\n"
      "The five-class K-Means solution is a cross-check, not the preferred model-based class assignment. Its smallest cluster is 7.8% unweighted but 3.3% weighted, illustrating why unweighted and survey-weighted prevalence must both be shown. The 3-class LCA weighted shares are in `lca_class_interpretations.csv`; assignments and posterior probabilities are saved separately under `artifacts/phase2b`.\n\n"
      "## Selection and limits\n\n"
      "Included households had more observed hospitalisation and ailment activity than other rural records; weighted mean household size was 4.55 vs 3.98, monthly consumption Rs. 13,607 vs Rs. 12,438, hospitalisation episodes 0.51 vs 0.05, and ailment spells 1.25 vs 0.18. The analysis is conditioned on care episodes, exact-key completeness, and answerability, so classes do not represent all rural households. The household survey reason codes identify reported non-use reasons, not objective facility access. Direct financial-constraint reports are rare (19 of 3,724; 0.51%); monetary expenditure alone was not treated as affordability hardship. L3 transportation item b4c8 had no valid responses in the rural cohort.\n\n"
      f"Clustering itself was unweighted. StepMix accepts per-household `sample_weight`; the weighted-fit sensitivity retained similar assignments (ARI={float(weight['unweighted_vs_weighted_assignment_ari']):.3f}). This is not full complex-survey estimation and does not account for PSU/strata variance. Other algorithms use survey weights only in descriptive profiles.\n\n"
      "Before Phase 3, validate the 3-class LCA and 5-class proportion patterns on an independent sample or other survey rounds, examine the service-unavailability/facility-too-far residual dependence, and assess survey-design-aware uncertainty. Additional needed data include explicit unmet need among non-seekers, reason-specific multi-select responses, direct affordability hardship, objective travel time/distance and facility/service availability, and repeated observations.\n\n"
      "StepMix method and missing-data reference: [official tutorials](https://stepmix.readthedocs.io/en/latest/tutorials.html), [API](https://stepmix.readthedocs.io/en/latest/api.html), and [Morin et al. (2025), Journal of Statistical Software](https://www.jstatsoft.org/article/view/v113i08). StepMix supports `binary_nan`/`categorical_nan`, but the 2,110 excluded households have structural lack of eligible barrier opportunity; they were not passed as all-missing rows or assigned latent classes.\n")
    (reports/"final_methodology_recommendation.md").write_text(out,encoding="utf-8")

    stability_note=(reports/"stability_analysis.md").read_text(encoding="utf-8")
    stability_note += (f"\n## Final evidence summary\n\nLCA k=3 stability: mean ARI {stability_mean:.3f} (SD {stability_sd:.3f}, 5 repeated 80% samples). Overall mean max posterior: {overall_conf:.3f}. Weighted StepMix assignment sensitivity: ARI {float(weight['unweighted_vs_weighted_assignment_ari']):.3f}. The k=3 class-specific conditional probabilities and weighted shares are in `lca_class_interpretations.csv`. The significant residual pair is service unavailability / facility too far (p={float(top_local.p_value_approx):.4g}, unadjusted).\n")
    (reports/"stability_analysis.md").write_text(stability_note,encoding="utf-8")
    return {"decision":"A","lca_k":3,"lca_stability_ari":stability_mean,"kmeans_k5_stability_ari":float(comp.loc[(comp.model=="kmeans_proportions")&(comp.k==5),"mean_stability_ari"].iloc[0])}

