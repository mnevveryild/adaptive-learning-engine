from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy.orm import Session

from app.api.deps import (
    get_app_config,
    get_day_content_generator,
    get_db_session,
    get_grammar_grader,
)
from app.core.exceptions import ConfigError, LLMResponseError
from app.schemas.content import ContentResponse
from app.schemas.curriculum import AppConfig, Unit
from app.schemas.grammar import GrammarAnswers, GrammarLesson, GrammarResult
from app.schemas.quiz import QuizAnswers, QuizResult, VocabularyQuiz
from app.services.content_service import find_content, get_or_create_content
from app.services.day_content_generator import DayContentGenerator
from app.services.grammar_grader import GrammarGrader
from app.services.quiz_grader import grade_vocabulary_quiz

router = APIRouter(prefix="/api/v1", tags=["content"])

ConfigDep = Annotated[AppConfig, Depends(get_app_config)]
SessionDep = Annotated[Session, Depends(get_db_session)]
GeneratorDep = Annotated[DayContentGenerator, Depends(get_day_content_generator)]
GraderDep = Annotated[GrammarGrader, Depends(get_grammar_grader)]


def _find_unit(config: AppConfig, unit_id: str) -> Unit:
    unit = next((u for u in config.curriculum.units if u.id == unit_id), None)
    if unit is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unit not found")
    return unit


@router.get("/units/{unit_id}/days/{day}", response_model=ContentResponse)
def get_day_content(
    unit_id: str,
    day: Annotated[int, Path(ge=1, le=6)],
    config: ConfigDep,
    session: SessionDep,
    generator: GeneratorDep,
) -> ContentResponse:
    unit = _find_unit(config, unit_id)

    try:
        content = get_or_create_content(
            session,
            unit_id,
            day,
            config.learner.level,
            version=generator.version_for(day),
            generate_payload=lambda: generator.generate(unit, day, config.learner),
        )
    except LLMResponseError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The AI service could not create this lesson. Please try again.",
        ) from exc
    except ConfigError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(exc)
        ) from exc

    return ContentResponse.model_validate(content)


@router.post("/units/{unit_id}/days/1/quiz/grade", response_model=QuizResult)
def grade_quiz(
    unit_id: str,
    answers: QuizAnswers,
    config: ConfigDep,
    session: SessionDep,
) -> QuizResult:
    content = find_content(session, unit_id, 1, config.learner.level)
    if content is None or "quiz" not in content.payload:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No quiz found for this unit. Open Day 1 first.",
        )

    quiz = VocabularyQuiz.model_validate(content.payload["quiz"])
    return grade_vocabulary_quiz(quiz, answers)

@router.post("/units/{unit_id}/days/2/exercises/grade", response_model=GrammarResult)
def grade_grammar_exercises(
    unit_id: str,
    body: GrammarAnswers,
    config: ConfigDep,
    session: SessionDep,
    grader: GraderDep,
) -> GrammarResult:
    unit = _find_unit(config, unit_id)
    content = find_content(session, unit_id, 2, config.learner.level)
    if content is None or "lesson" not in content.payload:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No grammar lesson found for this unit. Open Day 2 first.",
        )

    lesson = GrammarLesson.model_validate(content.payload["lesson"])
    try:
        return grader.grade(lesson, body.answers, unit.grammar_topic, config.learner)
    except LLMResponseError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The AI service could not check your answers. Please try again.",
        ) from exc
