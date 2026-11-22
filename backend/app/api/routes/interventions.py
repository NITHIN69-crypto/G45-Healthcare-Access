from fastapi import APIRouter,Depends,HTTPException
import sqlite3
from backend.app.database.connection import get_db
from backend.app.database.repositories.research import ResearchRepository
from backend.app.schemas.responses import InterventionResponse

router=APIRouter(prefix="/interventions",tags=["interventions"])
def _out(x): return {"id":x.id,"cluster_id":x.cluster_profile_id,"relevant_barrier_profile":x.relevant_barrier_profile,"supporting_indicators":x.supporting_indicators,"suggested_intervention":x.suggested_intervention,"explanation":x.explanation,"limitations":x.limitations,"evidence_type":x.evidence_type}

@router.get("",response_model=list[InterventionResponse])
def interventions(db:sqlite3.Connection=Depends(get_db)): return [_out(x) for x in ResearchRepository(db).interventions()]

@router.get("/{intervention_id}",response_model=InterventionResponse)
def intervention(intervention_id:int,db:sqlite3.Connection=Depends(get_db)):
    item=ResearchRepository(db).intervention(intervention_id)
    if item is None: raise HTTPException(404,"Intervention profile not found")
    return _out(item)
