from pathlib import Path

import pytest
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.session import create_db_engine
from app.schemas.feedback import SentenceFeedback, SentenceIssue
from app.schemas.grammar import ExerciseResult, GrammarResult
from app.schemas.mistakes import NewMistake
from app.schemas.quiz import QuestionResult, QuizResult
from app.schemas.writing import CriterionScore, CriterionScores, WritingReview
from app.services.mistake_recorder import (
    list_mistakes,
    mistakes_from_grammar,
    mistakes_from_quiz,
    mistakes_from_sentence,
    mistakes_from_writing,
    save_mistakes,
)


def _review(issues: list[SentenceIssue]) -> WritingReview:
    score = CriterionScore(score=4, comment="")
    return WritingReview(
        scores=CriterionScores(
            task_achievement=score, grammar=score, vocabulary=score, organization=score
        ),
        grammar_focus_used=True,
        grammar_focus_comment="",
        issues=issues,
        strengths=[],
        next_steps=[],
        improved_text="",
        estimated_level="B1",
    )


def _issue(kind: str) -> SentenceIssue:
    return SentenceIssue(
        type=kind,  # type: ignore[arg-type]
        category="grammar",
        original="don't",
        correction="doesn't",
        explanation="Third person singular.",
    )


def test_only_wrong_quiz_answers_become_mistakes() -> None:
    result = QuizResult(
        score=1,
        total=2,
        results=[
            QuestionResult(
                section="matching",
                question="passport",
                given_answer="bavul",
                correct_answer="pasaport",
                is_correct=False,
            ),
            QuestionResult(
                section="fill_in_blank",
                question="Show your _____.",
                given_answer="ticket",
                correct_answer="ticket",
                is_correct=True,
            ),
        ],
    )

    mistakes = mistakes_from_quiz("travel", result)

    assert [(m.source, m.day, m.question, m.given_answer) for m in mistakes] == [
        ("quiz", 1, "passport", "bavul")
    ]


def test_unanswered_grammar_question_is_saved_with_empty_answer() -> None:
    result = GrammarResult(
        score=0,
        total=1,
        results=[
            ExerciseResult(
                index=0,
                type="fill_in_blank",
                question="I ___ go.",
                given_answer=None,
                correct_answer="will",
                is_correct=False,
                explanation="Prediction.",
                feedback="Use will.",
            )
        ],
    )

    (mistake,) = mistakes_from_grammar("travel", result)

    assert mistake.given_answer == ""
    assert mistake.explanation == "Use will."
    assert mistake.day == 2


def test_sentence_suggestions_are_not_mistakes() -> None:
    feedback = SentenceFeedback(
        issues=[_issue("error"), _issue("suggestion")], corrected_sentence="x"
    )

    mistakes = mistakes_from_sentence("She don't like it.", feedback)

    assert len(mistakes) == 1
    assert mistakes[0].unit_id is None
    assert mistakes[0].question == "She don't like it."


def test_writing_errors_become_mistakes_of_day_5() -> None:
    review = _review([_issue("error"), _issue("suggestion")])

    mistakes = mistakes_from_writing("travel", "My holiday", review)

    assert [(m.source, m.day, m.question) for m in mistakes] == [
        ("writing", 5, "Writing task: My holiday")
    ]


@pytest.fixture
def session(tmp_path: Path) -> Session:
    engine = create_db_engine(tmp_path / "test.db")
    Base.metadata.create_all(engine)
    with Session(engine) as db_session:
        yield db_session
    engine.dispose()


def _mistake(unit_id: str | None = "travel", question: str = "q") -> NewMistake:
    return NewMistake(
        source="quiz",
        unit_id=unit_id,
        day=1,
        question=question,
        given_answer="a",
        correct_answer="b",
    )


def test_same_mistake_is_saved_only_once(session: Session) -> None:
    assert save_mistakes(session, [_mistake(), _mistake()]) == 1
    assert save_mistakes(session, [_mistake()]) == 0
    assert len(list_mistakes(session)) == 1


def test_same_mistake_without_unit_is_not_saved_twice(session: Session) -> None:
    save_mistakes(session, [_mistake(unit_id=None)])

    assert save_mistakes(session, [_mistake(unit_id=None)]) == 0


def test_list_can_be_filtered_by_unit_and_source(session: Session) -> None:
    save_mistakes(session, [_mistake("travel", "q1"), _mistake("shopping", "q2")])

    assert [m.question for m in list_mistakes(session, unit_id="shopping")] == ["q2"]
    assert list_mistakes(session, source="grammar") == []
