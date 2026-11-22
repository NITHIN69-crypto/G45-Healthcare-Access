from fastapi import APIRouter,Depends,HTTPException
import sqlite3
from backend.app.database.connection import get_db
from backend.app.database.repositories.research import ResearchRepository
from backend.app.schemas.responses import ClusterDetailResponse,ClusterResponse

router=APIRouter(prefix="/clusters",tags=["clusters"])

def _response(profile,repo,detail=False):
    prevalence=repo.cluster_prevalence(profile)
    data={"id":profile.id,"cluster_code":profile.cluster_code,"label":profile.label,"sample_household_count":profile.sample_household_count,"sample_prevalence":profile.sample_prevalence,"weighted_prevalence":prevalence.weighted_prevalence if prevalence else None,"barrier_response_probabilities":profile.barrier_response_probabilities,"interpretation":profile.interpretation,"limitations":profile.limitations,"model_status":profile.model_version.status}
    if detail: data["feature_summaries"]=profile.feature_summaries
    return data

@router.get("",response_model=list[ClusterResponse])
def clusters(db:sqlite3.Connection=Depends(get_db)):
    repo=ResearchRepository(db); return [_response(p,repo) for p in repo.cluster_profiles()]

@router.get("/{cluster_id}",response_model=ClusterDetailResponse)
def cluster(cluster_id:int,db:sqlite3.Connection=Depends(get_db)):
    repo=ResearchRepository(db); item=repo.cluster_profile(cluster_id)
    if item is None: raise HTTPException(404,"Cluster profile not found")
    return _response(item,repo,True)

@router.get("/{cluster_id}/profile",response_model=ClusterDetailResponse)
def cluster_profile(cluster_id:int,db:sqlite3.Connection=Depends(get_db)): return cluster(cluster_id,db)
