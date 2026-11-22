from fastapi import APIRouter,Depends,HTTPException
import sqlite3
from backend.app.database.connection import get_db
from backend.app.database.repositories.research import ResearchRepository
from backend.app.schemas.responses import DistrictResponse

router=APIRouter(prefix="/districts",tags=["districts"])
def _out(x): return {"district_code":x.district_code,"sample_household_count":x.sample_household_count,"class_counts":x.class_counts,"weighted_class_prevalence":x.weighted_class_prevalence,"available_metrics":x.available_metrics,"unavailable_metrics":x.unavailable_metrics,"limitations":x.limitations}

@router.get("",response_model=list[DistrictResponse])
def districts(db:sqlite3.Connection=Depends(get_db)): return [_out(x) for x in ResearchRepository(db).districts()]

@router.get("/{district_id}",response_model=DistrictResponse)
def district(district_id:str,db:sqlite3.Connection=Depends(get_db)):
    item=ResearchRepository(db).district(district_id)
    if item is None: raise HTTPException(404,"District summary not available")
    return _out(item)

@router.get("/{district_id}/summary",response_model=DistrictResponse)
def district_summary(district_id:str,db:sqlite3.Connection=Depends(get_db)): return district(district_id,db)
