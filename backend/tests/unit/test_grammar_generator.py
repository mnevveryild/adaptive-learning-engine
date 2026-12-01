import pytest

from app.core.exceptions import LLMResponseError
from app.schemas.grammar import ExerciseType, GrammarExercise, GrammarExplanation, GrammarLesson
from app.services.grammar_generator import MIN_EXERCISES, clean_grammar_lesson, is_valid_exercise
from app.services.quiz_builder import BLANK


def make_exercise(
    exercise_type: ExerciseType = "fill_in_blank",
    question: str = f"I {BLANK} to the cinema tomorrow.",
    answer: str = "am going",
    options: list[str] | None = None,
) -> GrammarExercise:
    return GrammarExercise(
        type=exercise_type,
        instruction="test",
        question=question,
        options=options or [],
        answer=answer,
        explanation="test",
    )


def make_lesson(exercises: list[GrammarExercise]) -> GrammarLesson:
    explanation = GrammarExplanation(summary="test", rules=["test"], examples=["test"])
    return GrammarLesson(explanation=explanation, exercises=exercises)


def test_valid_multiple_choice_is_kept() -> None:
    exercise = make_exercise(
        "multiple_choice", f"It {BLANK} rain.", "is going to", ["is going to", "will", "goes", "go"]
    )

    assert is_valid_exercise(exercise)


@pytest.mark.parametrize(
    "options",
    [
        ["will", "goes", "go", "went"],
        ["is going to", "will", "will", "go"],
        ["is going to", "will", "go"],
    ],
)
def test_broken_multiple_choice_is_rejected(options: list[str]) -> None:
    exercise = make_exercise("multiple_choice", f"It {BLANK} rain.", "is going to", options)

    assert not is_valid_exercise(exercise)


def test_fill_in_blank_without_a_blank_is_rejected() -> None:
    assert not is_valid_exercise(make_exercise(question="I am going to the cinema."))


def test_error_correction_that_changes_nothing_is_rejected() -> None:
    sentence = "I am going to visit my aunt."
    exercise = make_exercise("error_correction", sentence, sentence)

    assert not is_valid_exercise(exercise)


def test_short_blanks_are_normalized() -> None:
    lesson = make_lesson([make_exercise(question="I ___ to the cinema.")] * MIN_EXERCISES)

    result = clean_grammar_lesson(lesson)

    assert result.exercises[0].question == f"I {BLANK} to the cinema."


def test_too_few_valid_exercises_raise_an_error() -> None:
    lesson = make_lesson([make_exercise(question="No blank here.")] * 10)

    with pytest.raises(LLMResponseError, match="at least"):
        clean_grammar_lesson(lesson)