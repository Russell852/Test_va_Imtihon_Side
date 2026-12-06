from fastapi import APIRouter

from app.db.session import SessionDep
from app.schemas.health import HealthRead
from app.services.health import check_database

router = APIRouter(prefix="/api/v1/health", tags=["health"])


@router.get("", response_model=HealthRead)
def health(session: SessionDep) -> HealthRead:
    check_database(session)
    return HealthRead(status="ok", database="ok")
