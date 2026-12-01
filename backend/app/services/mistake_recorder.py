from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Mistake
from app.schemas.feedback import SentenceFeedback
from app.schemas.grammar import GrammarResult
from app.schemas.mistakes import NewMistake
from app.schemas.quiz import QuizResult
from app.schemas.writing import WritingReview

# Pure functions first: each one turns a graded result into mistakes. No database, no LLM.


def mistakes_from_quiz(unit_id: str, result: QuizResult) -> list[NewMistake]:
    return [
        NewMistake(
            source="quiz",
            unit_id=unit_id,
            day=1,
            question=item.question,
            given_answer=item.given_answer or "",
            correct_answer=item.correct_answer,
        )
        for item in result.results
        if not item.is_correct
    ]


def mistakes_from_grammar(unit_id: str, result: GrammarResult) -> list[NewMistake]:
    return [
        NewMistake(
            source="grammar",
            unit_id=unit_id,
            day=2,
            question=item.question,
            given_answer=item.given_answer or "",
            correct_answer=item.correct_answer,
            explanation=item.feedback or item.explanation,
        )
        for item in result.results
        if not item.is_correct
    ]


def mistakes_from_sentence(sentence: str, feedback: SentenceFeedback) -> list[NewMistake]:
    # Only real errors: a "suggestion" is correct English, so it is not a mistake.
    return [
        NewMistake(
            source="sentence",
            unit_id=None,
            day=None,
            question=sentence,
            given_answer=issue.original,
            correct_answer=issue.correction,
            explanation=issue.explanation,
        )
        for issue in feedback.issues
        if issue.type == "error"
    ]


def mistakes_from_writing(unit_id: str, task_title: str, review: WritingReview) -> list[NewMistake]:
    return [
        NewMistake(
            source="writing",
            unit_id=unit_id,
            day=5,
            question=f"Writing task: {task_title}",
            given_answer=issue.original,
            correct_answer=issue.correction,
            explanation=issue.explanation,
        )
        for issue in review.issues
        if issue.type == "error"
    ]


def save_mistakes(session: Session, mistakes: list[NewMistake]) -> int:
    """Saves the mistakes that are not in the notebook yet. Returns how many were added."""
    added = 0
    for mistake in mistakes:
        if _already_saved(session, mistake):
            continue
        session.add(Mistake(**mistake.model_dump()))
        session.flush()  # so the next duplicate in this same list is found
        added += 1
    session.commit()
    return added


def list_mistakes(
    session: Session, unit_id: str | None = None, source: str | None = None
) -> list[Mistake]:
    query = select(Mistake).order_by(Mistake.created_at.desc(), Mistake.id.desc())
    if unit_id is not None:
        query = query.where(Mistake.unit_id == unit_id)
    if source is not None:
        query = query.where(Mistake.source == source)
    return list(session.scalars(query))


def _already_saved(session: Session, mistake: NewMistake) -> bool:
    query = select(Mistake.id).where(
        Mistake.source == mistake.source,
        Mistake.question == mistake.question,
        Mistake.given_answer == mistake.given_answer,
        Mistake.correct_answer == mistake.correct_answer,
    )
    if mistake.unit_id is None:
        query = query.where(Mistake.unit_id.is_(None))
    else:
        query = query.where(Mistake.unit_id == mistake.unit_id)
    return session.scalars(query).first() is not None
