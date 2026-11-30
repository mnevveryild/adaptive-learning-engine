from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy.orm import Session

from app.api.deps import get_app_config, get_day_content_generator, get_db_session
from app.core.exceptions import LLMResponseError
from app.schemas.content import ContentResponse
from app.schemas.curriculum import AppConfig
from app.services.content_service import get_or_create_content
from app.services.day_content_generator import DayContentGenerator

router = APIRouter(prefix="/api/v1", tags=["content"])

ConfigDep = Annotated[AppConfig, Depends(get_app_config)]
SessionDep = Annotated[Session, Depends(get_db_session)]
GeneratorDep = Annotated[DayContentGenerator, Depends(get_day_content_generator)]


@router.get("/units/{unit_id}/days/{day}", response_model=ContentResponse)
def get_day_content(
    unit_id: str,
    day: Annotated[int, Path(ge=1, le=6)],
    config: ConfigDep,
    session: SessionDep,
    generator: GeneratorDep,
) -> ContentResponse:
    unit = next((u for u in config.curriculum.units if u.id == unit_id), None)
    if unit is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unit not found")

    try:
        content = get_or_create_content(
            session,
            unit_id,
            day,
            config.learner.level,
            generate_payload=lambda: generator.generate(unit, day, config.learner),
        )
    except LLMResponseError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The AI service could not create this lesson. Please try again.",
        ) from exc

    return ContentResponse.model_validate(content)
