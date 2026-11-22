from pathlib import Path
from fastapi import APIRouter,Depends,HTTPException
import sqlite3
from backend.app.core.config import settings
from backend.app.core.security import require_api_key
from backend.app.database.connection import get_db
from backend.app.database.repositories.research import ResearchRepository
from backend.app.schemas.responses import ReportDetailResponse,ReportResponse

router=APIRouter(prefix="/reports",tags=["reports"],dependencies=[Depends(require_api_key)])

@router.get("",response_model=list[ReportResponse])
def reports(db:sqlite3.Connection=Depends(get_db)): return ResearchRepository(db).reports()

@router.get("/{report_id}",response_model=ReportDetailResponse)
def report(report_id:int,db:sqlite3.Connection=Depends(get_db),actor:str=Depends(require_api_key)):
    item=ResearchRepository(db).report(report_id)
    if item is None: raise HTTPException(404,"Report not found")
    relative=Path(item.artifact_relative_path)
    if relative.is_absolute() or ".." in relative.parts or relative.suffix.lower() not in {".md",".txt"}:
        raise HTTPException(403,"Report path is not allowed")
    report_root=settings.report_root.resolve(); target=(report_root.parent/relative).resolve()
    if not target.is_relative_to(report_root) or not target.is_file(): raise HTTPException(404,"Report artifact unavailable")
    content=target.read_text(encoding="utf-8")
    import json
    db.execute("INSERT INTO audit_events(actor,action,resource_type,resource_id,outcome,details) VALUES(?,?,?,?,?,?)",
                (actor,"read_report","report",str(item.id),"success",json.dumps({"report_key":item.report_key})))
    return {"id":item.id,"report_key":item.report_key,"title":item.title,"phase":item.phase,"content_type":item.content_type,"description":item.description,"content":content}
