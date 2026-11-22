from fastapi import APIRouter,Depends,HTTPException
import sqlite3
from backend.app.database.connection import get_db
from backend.app.database.repositories.research import ResearchRepository
from backend.app.schemas.responses import PipelineRunResponse

router=APIRouter(prefix="/pipeline/runs",tags=["pipeline"])

@router.get("",response_model=list[PipelineRunResponse])
def pipeline_runs(db:sqlite3.Connection=Depends(get_db)): return ResearchRepository(db).pipeline_runs()

@router.get("/{run_id}",response_model=PipelineRunResponse)
def pipeline_run(run_id:int,db:sqlite3.Connection=Depends(get_db)):
    item=ResearchRepository(db).pipeline_run(run_id)
    if item is None: raise HTTPException(404,"Pipeline run not found")
    return item
