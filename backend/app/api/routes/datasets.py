from fastapi import APIRouter,Depends,HTTPException
import sqlite3
from backend.app.database.connection import get_db
from backend.app.database.repositories.research import ResearchRepository
from backend.app.schemas.responses import DatasetDetailResponse,DatasetResponse,QualityResponse

router=APIRouter(prefix="/datasets",tags=["datasets"])

@router.get("",response_model=list[DatasetResponse])
def datasets(db:sqlite3.Connection=Depends(get_db)): return ResearchRepository(db).dataset_list()

@router.get("/{dataset_id}",response_model=DatasetDetailResponse)
def dataset(dataset_id:int,db:sqlite3.Connection=Depends(get_db)):
    item=ResearchRepository(db).dataset(dataset_id)
    if item is None: raise HTTPException(404,"Dataset not found")
    return item

@router.get("/{dataset_id}/quality",response_model=QualityResponse)
def dataset_quality(dataset_id:int,db:sqlite3.Connection=Depends(get_db)):
    item=ResearchRepository(db).dataset(dataset_id)
    if item is None: raise HTTPException(404,"Dataset not found")
    return QualityResponse(dataset_id=item.id,status=item.status,summary=item.quality_summary)
