import pytest

from app.core.exceptions import LLMResponseError
from app.schemas.curriculum import LearnerProfile
from app.schemas.grammar import (
    GrammarExercise,
    GrammarExplanation,
    GrammarLesson,
    RejectedExercise,
)
from app.services.grammar_generator import MIN_EXERCISES
from app.services.grammar_workflow import MAX_REPAIR_ROUNDS, GrammarLessonWorkflow

LEARNER = LearnerProfile(level="B1")


def make_exercise(question: str) -> GrammarExercise:
    return GrammarExercise(
        type="sentence_completion",
        instruction="Complete.",
        question=question,
        options=[],
        answer="it will rain.",
        explanation="e",
    )


class FakeGenerator:
    def __init__(self, exercise_count: int = 10) -> None:
        self._count = exercise_count
        self.replacement_requests: list[list[RejectedExercise]] = []

    def generate(self, topic: str, source_text: str, learner: LearnerProfile) -> GrammarLesson:
        explanation = GrammarExplanation(summary="s", rules=[], examples=[])
        exercises = [make_exercise(f"original {i}") for i in range(self._count)]
        return GrammarLesson(explanation=explanation, exercises=exercises)

    def write_replacements(
        self,
        topic: str,
        source_text: str,
        learner: LearnerProfile,
        rejected: list[RejectedExercise],
    ) -> list[GrammarExercise]:
        self.replacement_requests.append(rejected)
        round_number = len(self.replacement_requests)
        return [make_exercise(f"replacement {round_number}.{i}") for i in range(len(rejected))]


class FakeVerifier:
    """Rejects every exercise whose question is in `bad_questions`."""

    def __init__(self, bad_questions: set[str] | None = None, reject_all: bool = False) -> None:
        self._bad = bad_questions or set()
        self._reject_all = reject_all

    def verify(
        self, exercises: list[GrammarExercise], topic: str, level: str
    ) -> tuple[list[GrammarExercise], list[RejectedExercise]]:
        accepted, rejected = [], []
        for exercise in exercises:
            if self._reject_all or exercise.question in self._bad:
                rejected.append(RejectedExercise(exercise=exercise, problem="wrong answer"))
            else:
                accepted.append(exercise)
        return accepted, rejected


def run(generator: FakeGenerator, verifier: FakeVerifier):  # noqa: ANN201
    workflow = GrammarLessonWorkflow(generator, verifier)  # type: ignore[arg-type]
    return workflow.run("future", "source", LEARNER)


def test_correct_lesson_needs_no_repair() -> None:
    generator = FakeGenerator()

    result = run(generator, FakeVerifier())

    assert len(result.lesson.exercises) == 10
    assert result.repair_rounds == 0
    assert generator.replacement_requests == []


def test_rejected_exercises_are_replaced() -> None:
    generator = FakeGenerator()

    result = run(generator, FakeVerifier(bad_questions={"original 3"}))

    questions = [exercise.question for exercise in result.lesson.exercises]
    assert "original 3" not in questions
    assert "replacement 1.0" in questions
    assert len(questions) == 10
    assert result.repair_rounds == 1
    assert generator.replacement_requests[0][0].problem == "wrong answer"


def test_repairs_stop_after_the_maximum_number_of_rounds() -> None:
    generator = FakeGenerator()
    always_bad = {"original 0", *(f"replacement {r}.0" for r in range(1, 10))}

    result = run(generator, FakeVerifier(bad_questions=always_bad))

    assert result.repair_rounds == MAX_REPAIR_ROUNDS
    assert len(result.lesson.exercises) == 9
    assert result.rejected_total == MAX_REPAIR_ROUNDS + 1


def test_too_few_verified_exercises_raise_an_error() -> None:
    with pytest.raises(LLMResponseError, match="passed verification"):
        run(FakeGenerator(exercise_count=MIN_EXERCISES), FakeVerifier(reject_all=True))
