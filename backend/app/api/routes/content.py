from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy.orm import Session

from app.api.deps import (
    get_app_config,
    get_day_content_generator,
    get_db_session,
    get_grammar_grader,
    get_writing_service,
)
from app.core.exceptions import ConfigError, LLMResponseError, SearchError
from app.schemas.content import ContentResponse
from app.schemas.curriculum import AppConfig, Unit
from app.schemas.grammar import GrammarAnswers, GrammarLesson, GrammarResult
from app.schemas.quiz import QuizAnswers, QuizResult, VocabularyQuiz
from app.schemas.writing import WritingEvaluation, WritingSubmission, WritingTask
from app.services.content_service import find_content, get_or_create_content
from app.services.day_content_generator import DayContentGenerator
from app.services.grammar_grader import GrammarGrader
from app.services.mistake_recorder import (
    mistakes_from_grammar,
    mistakes_from_quiz,
    mistakes_from_writing,
    save_mistakes,
)
from app.services.quiz_grader import grade_vocabulary_quiz
from app.services.writing_service import WritingService

router = APIRouter(prefix="/api/v1", tags=["content"])

ConfigDep = Annotated[AppConfig, Depends(get_app_config)]
SessionDep = Annotated[Session, Depends(get_db_session)]
GeneratorDep = Annotated[DayContentGenerator, Depends(get_day_content_generator)]
GraderDep = Annotated[GrammarGrader, Depends(get_grammar_grader)]
WritingDep = Annotated[WritingService, Depends(get_writing_service)]


def _find_unit(config: AppConfig, unit_id: str) -> Unit:
    unit = next((u for u in config.curriculum.units if u.id == unit_id), None)
    if unit is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Unit not found")
    return unit


def _day1_words(session: Session, unit_id: str, level: str) -> list[str]:
    """Words of the Day 1 lesson, read from the cache only (never triggers generation)."""
    content = find_content(session, unit_id, 1, level)
    if content is None:
        return []
    items = content.payload.get("vocabulary", {}).get("items", [])
    return [item["word"] for item in items if "word" in item]


@router.get("/units/{unit_id}/days/{day}", response_model=ContentResponse)
def get_day_content(
    unit_id: str,
    day: Annotated[int, Path(ge=1, le=6)],
    config: ConfigDep,
    session: SessionDep,
    generator: GeneratorDep,
) -> ContentResponse:
    unit = _find_unit(config, unit_id)
    # Day 6 uses the Day 1 words when they exist; other days need no extra input.
    extra: dict[str, list[str]] = {}
    if day == 6:
        extra["vocabulary_words"] = _day1_words(session, unit_id, config.learner.level)

    try:
        content = get_or_create_content(
            session,
            unit_id,
            day,
            config.learner.level,
            version=generator.version_for(day),
            generate_payload=lambda: generator.generate(unit, day, config, **extra),
        )
    except LLMResponseError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The AI service could not create this lesson. Please try again.",
        ) from exc
    except SearchError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The web search service is not available. Please try again.",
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
    result = grade_vocabulary_quiz(quiz, answers)
    save_mistakes(session, mistakes_from_quiz(unit_id, result))
    return result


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
        result = grader.grade(lesson, body.answers, unit.grammar_topic, config.learner)
    except LLMResponseError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The AI service could not check your answers. Please try again.",
        ) from exc

    save_mistakes(session, mistakes_from_grammar(unit_id, result))
    return result


@router.post("/units/{unit_id}/days/5/evaluate", response_model=WritingEvaluation)
def evaluate_writing(
    unit_id: str,
    body: WritingSubmission,
    config: ConfigDep,
    session: SessionDep,
    writing: WritingDep,
) -> WritingEvaluation:
    _find_unit(config, unit_id)
    content = find_content(session, unit_id, 5, config.learner.level)
    if content is None or "prompt" not in content.payload:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No writing task found for this unit. Open Day 5 first.",
        )

    task = WritingTask.model_validate(content.payload)
    try:
        evaluation = writing.evaluate(task, body.text, config.learner)
    except LLMResponseError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="The AI service could not evaluate your text. Please try again.",
        ) from exc

    save_mistakes(
        session, mistakes_from_writing(unit_id, task.prompt.title, evaluation.review)
    )
    return evaluation
