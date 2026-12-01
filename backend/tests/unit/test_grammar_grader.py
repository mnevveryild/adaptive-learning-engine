from types import SimpleNamespace
from typing import Any

import pytest

from app.core.exceptions import LLMResponseError
from app.schemas.curriculum import LearnerProfile
from app.schemas.grammar import (
    AnswerJudgement,
    AnswerJudgements,
    ExerciseType,
    GrammarExercise,
    GrammarExplanation,
    GrammarLesson,
)
from app.services.grammar_grader import GrammarGrader, check_exactly

LEARNER = LearnerProfile(level="B1")


class FakeOpenAI:
    """Mimics client.responses.parse(...) and records every call."""

    def __init__(self, judgements: list[AnswerJudgement] | None = None) -> None:
        self.calls: list[dict[str, Any]] = []
        self._judgements = judgements or []
        self.responses = self

    def parse(self, **kwargs: Any) -> SimpleNamespace:
        self.calls.append(kwargs)
        return SimpleNamespace(output_parsed=AnswerJudgements(judgements=self._judgements))


def make_exercise(
    exercise_type: ExerciseType, answer: str, options: list[str] | None = None
) -> GrammarExercise:
    return GrammarExercise(
        type=exercise_type,
        instruction="test",
        question="test _____",
        options=options or [],
        answer=answer,
        explanation="test",
    )


def make_lesson(*exercises: GrammarExercise) -> GrammarLesson:
    explanation = GrammarExplanation(summary="test", rules=["test"], examples=["test"])
    return GrammarLesson(explanation=explanation, exercises=list(exercises))


@pytest.mark.parametrize(
    ("exercise", "given", "expected"),
    [
        (make_exercise("multiple_choice", "will", ["will", "go"]), "will", True),
        (make_exercise("multiple_choice", "will", ["will", "go"]), "go", False),
        (make_exercise("fill_in_blank", "am going"), "  Am Going ", True),
        (make_exercise("error_correction", "She doesn't like it."), "she doesn't like it", True),
        (make_exercise("error_correction", "She doesn't like it."), "She does not like it.", None),
        (make_exercise("sentence_completion", "it will rain."), None, False),
        (make_exercise("sentence_completion", "it will rain."), "   ", False),
    ],
)
def test_check_exactly(exercise: GrammarExercise, given: str | None, expected: bool | None) -> None:
    assert check_exactly(exercise, given) is expected


def test_closed_questions_are_graded_without_the_llm() -> None:
    client = FakeOpenAI()
    lesson = make_lesson(
        make_exercise("multiple_choice", "will", ["will", "go", "goes", "went"]),
        make_exercise("fill_in_blank", "am going"),
    )

    result = GrammarGrader(client, "test").grade(lesson, ["will", "am going"], "future", LEARNER)

    assert (result.score, result.total) == (2, 2)
    assert client.calls == []


def test_different_open_answer_is_judged_by_the_llm() -> None:
    judgement = AnswerJudgement(index=0, is_correct=True, feedback="Dogru.")
    client = FakeOpenAI([judgement])
    lesson = make_lesson(make_exercise("sentence_completion", "it will rain."))

    result = GrammarGrader(client, "test").grade(lesson, ["I will stay home"], "future", LEARNER)

    assert result.results[0].is_correct
    assert result.results[0].feedback == "Dogru."
    assert len(client.calls) == 1


def test_only_undecided_answers_are_sent_to_the_llm() -> None:
    judgement = AnswerJudgement(index=1, is_correct=False, feedback="Yanlis.")
    client = FakeOpenAI([judgement])
    lesson = make_lesson(
        make_exercise("multiple_choice", "will", ["will", "go", "goes", "went"]),
        make_exercise("error_correction", "She doesn't like it."),
        make_exercise("sentence_completion", "it will rain."),
    )

    GrammarGrader(client, "test").grade(lesson, ["will", "She not like it.", None], "x", LEARNER)

    sent = client.calls[0]["input"]
    assert "<item index=1>" in sent
    assert "<item index=0>" not in sent
    assert "<item index=2>" not in sent


def test_missing_judgement_raises_an_error() -> None:
    client = FakeOpenAI([])
    lesson = make_lesson(make_exercise("sentence_completion", "it will rain."))

    with pytest.raises(LLMResponseError, match="every answer"):
        GrammarGrader(client, "test").grade(lesson, ["I will stay home"], "future", LEARNER)
