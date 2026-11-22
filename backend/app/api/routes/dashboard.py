from fastapi import APIRouter,Depends,HTTPException
import sqlite3
from backend.app.database.connection import get_db
from backend.app.database.repositories.research import ResearchRepository
from backend.app.schemas.responses import DashboardResponse

router=APIRouter(prefix="/dashboard",tags=["dashboard"])

@router.get("/summary",response_model=DashboardResponse)
def summary(db:sqlite3.Connection=Depends(get_db)):
    repo=ResearchRepository(db); dataset=repo.dataset_list(); model=repo.reference_model()
    if not dataset or model is None: raise HTTPException(404,"Aggregate research results are not seeded")
    ds=dataset[0]; profiles=repo.cluster_profiles(model.id); validation=repo.validation_run(model.id)
    counts={p.cluster_code:p.sample_household_count for p in profiles}
    weighted={p.cluster_code:repo.cluster_prevalence(p,ds.id).weighted_prevalence for p in profiles if repo.cluster_prevalence(p,ds.id)}
    return {"survey_name":ds.survey_name,"analytical_cohort_size":ds.record_count,"eligible_clustering_population":ds.eligible_count,"provisional_class_count":len(profiles),"unweighted_cluster_counts":counts,"weighted_prevalence":weighted,"model_validation_status":model.status,"external_validation_status":validation.external_validation_status if validation else "outstanding_not_performed","last_experiment_date":max((e.last_run_at for e in repo.experiments() if e.last_run_at),default=None),"interpretation_notice":"Provisional research patterns for the eligible observed-response sample only; not universally validated categories and not applicable to excluded households."}
