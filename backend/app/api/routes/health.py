from fastapi import APIRouter
from backend.app.core.config import settings
from backend.app.database.connection import connect
from backend.app.schemas.responses import HealthResponse

router=APIRouter(tags=["health"])

@router.get("/health",response_model=HealthResponse)
def health():
    connected=False
    try:
        connection=connect()
        try:
            connection.execute("SELECT 1").fetchone()
        finally:
            connection.close()
        connected=True
    except Exception: connected=False
    return HealthResponse(status="ok" if connected else "degraded",database_connected=connected,application_version=settings.app_version)
