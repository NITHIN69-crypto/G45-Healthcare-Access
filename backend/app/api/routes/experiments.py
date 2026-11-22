from fastapi import APIRouter,Depends,HTTPException
import sqlite3
from backend.app.database.connection import get_db
from backend.app.database.repositories.research import ResearchRepository
from backend.app.schemas.responses import ExperimentResponse

router=APIRouter(prefix="/experiments",tags=["experiments"])

@router.get("",response_model=list[ExperimentResponse])
def experiments(db:sqlite3.Connection=Depends(get_db)): return ResearchRepository(db).experiments()

@router.get("/{experiment_id}",response_model=ExperimentResponse)
def experiment(experiment_id:int,db:sqlite3.Connection=Depends(get_db)):
    repo=ResearchRepository(db)
    item=repo.experiment(experiment_id)
    if item is None: raise HTTPException(404,"Experiment not found")
    model=repo.reference_model()
    evaluation_information={}
    if model is not None and model.experiment_id==item.id:
        validation=repo.validation_run(model.id)
        evaluation_information={
            "model_version":model.version,
            "model_status":model.status,
            "metrics":[{"metric_name":m.metric_name,"value":m.value,"unit":m.unit,"split_name":m.split_name,"interpretation":m.interpretation} for m in repo.evaluation_metrics(model.id)],
            "validation_status":validation.status if validation else None,
            "holdout_ari_mean":validation.ari_mean if validation else None,
            "holdout_ari_sd":validation.ari_sd if validation else None,
            "external_validation_status":validation.external_validation_status if validation else "outstanding_not_performed",
        }
    dataset=repo.dataset(item.dataset_id)
    return {"id":item.id,"experiment_key":item.experiment_key,"name":item.name,"version":item.version,"algorithm":item.algorithm,"model_version_label":item.model_version_label,"dataset_id":item.dataset_id,"dataset_version":dataset.version if dataset else None,"parameters":item.parameters,"class_count":item.class_count,"status":item.status,"last_run_at":item.last_run_at,"evaluation_information":evaluation_information}
