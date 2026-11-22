from fastapi import APIRouter,Depends,HTTPException
import sqlite3
from backend.app.database.connection import get_db
from backend.app.database.repositories.research import ResearchRepository
from backend.app.schemas.responses import EvaluationResponse,ModelSelectionResponse,StabilityResponse

router=APIRouter(prefix="/evaluation",tags=["evaluation"])

def _model(repo):
    model=repo.reference_model()
    if model is None: raise HTTPException(404,"Reference model metadata not seeded")
    return model

@router.get("",response_model=EvaluationResponse)
def evaluation(db:sqlite3.Connection=Depends(get_db)):
    repo=ResearchRepository(db); model=_model(repo); validation=repo.validation_run(model.id); metrics=repo.evaluation_metrics(model.id); details=validation.details if validation else {}
    local=details.get("local_dependence",{})
    return {"model_version":model.version,"model_status":model.status,"metrics":metrics,"local_dependence":[local] if local else [],"convergence":details.get("convergence",{"reference_model_converged":True,"alternative_models_hit_iteration_limit":True}),"external_validation_status":validation.external_validation_status if validation else "outstanding_not_performed"}

@router.get("/stability",response_model=StabilityResponse)
def stability(db:sqlite3.Connection=Depends(get_db)):
    repo=ResearchRepository(db); model=_model(repo); val=repo.validation_run(model.id)
    if val is None: raise HTTPException(404,"Validation results not seeded")
    return {"model_version":model.version,"method":val.method,"repeats":val.repeat_count,"ari_mean":val.ari_mean,"ari_sd":val.ari_sd,"mean_max_posterior":val.mean_max_posterior,"split_metrics":val.details.get("split_metrics",[]),"limitations":["ARI compares labels with the Phase 2B reference, not external ground truth.","Two repeated fits reached the 2,500 iteration ceiling.","Maximum posterior is certainty, not measured correctness."]}

@router.get("/model-selection",response_model=ModelSelectionResponse)
def model_selection(db:sqlite3.Connection=Depends(get_db)):
    repo=ResearchRepository(db); model=_model(repo); val=repo.validation_run(model.id); candidates=val.details.get("model_selection_candidates",[]) if val else []
    return {"selected_reference_classes":3,"criterion_context":"Unweighted likelihood criteria fitted on the first PSU-held-out discovery split. Not selected by BIC alone.","candidates":candidates,"interpretation":"k=3 is provisional: lowest discovery BIC, nontrivial classes and stable separate initializations; k=4/5 hit the iteration limit. Repeated holdouts froze k=3."}

@router.get("/validation")
def validation(db:sqlite3.Connection=Depends(get_db)):
    repo=ResearchRepository(db); model=_model(repo); item=repo.validation_run(model.id)
    if item is None: raise HTTPException(404,"Validation results not seeded")
    return {"model_version":model.version,"status":item.status,"method":item.method,"repeat_count":item.repeat_count,"ari_mean":item.ari_mean,"ari_sd":item.ari_sd,"mean_max_posterior":item.mean_max_posterior,"external_validation_status":item.external_validation_status,"details":item.details}
