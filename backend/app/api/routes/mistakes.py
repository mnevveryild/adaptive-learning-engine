from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_db_session
from app.schemas.mistakes import MistakeResponse, MistakeSource
from app.services.mistake_recorder import list_mistakes

router = APIRouter(prefix="/api/v1/mistakes", tags=["mistakes"])

SessionDep = Annotated[Session, Depends(get_db_session)]


@router.get("", response_model=list[MistakeResponse])
def get_mistakes(
    session: SessionDep, unit_id: str | None = None, source: MistakeSource | None = None
) -> list[MistakeResponse]:
    return [MistakeResponse.model_validate(m) for m in list_mistakes(session, unit_id, source)]
