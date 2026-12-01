from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_app_config, get_db_session, get_feedback_service
from app.core.exceptions import LLMResponseError
from app.schemas.curriculum import AppConfig
from app.schemas.feedback import SentenceFeedbackRequest, SentenceFeedbackResponse
from app.services.feedback_service import FeedbackService
from app.services.mistake_recorder import mistakes_from_sentence, save_mistakes

router = APIRouter(prefix="/api/v1/feedback", tags=["feedback"])

ConfigDep = Annotated[AppConfig, Depends(get_app_config)]
FeedbackServiceDep = Annotated[FeedbackService, Depends(get_feedback_service)]
SessionDep = Annotated[Session, Depends(get_db_session)]


@router.post("/sentence", response_model=SentenceFeedbackResponse)
def check_sentence(
    body: SentenceFeedbackRequest,
    config: ConfigDep,
    service: FeedbackServiceDep,
    session: SessionDep,
) -> SentenceFeedbackResponse:
    try:
        feedback = service.check_sentence(body.sentence, config.learner)
    except LLMResponseError as exc:
        # 502: Bizim sunucumuz çalışıyor, ama bağlı olduğu başka bir servis
        # (burada OpenAI) geçerli bir cevap vermedi
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The AI service returned an invalid response. Please try again.",
        ) from exc

    save_mistakes(session, mistakes_from_sentence(body.sentence, feedback))

    return SentenceFeedbackResponse(
        has_errors=feedback.has_errors,
        corrected_sentence=feedback.corrected_sentence,
        issues=feedback.issues,
    )
