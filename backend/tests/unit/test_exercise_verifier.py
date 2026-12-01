from app.schemas.grammar import ExerciseCheck, ExerciseChecks, GrammarExercise
from app.services.exercise_verifier import split_by_checks


def make_exercise(question: str) -> GrammarExercise:
    return GrammarExercise(
        type="fill_in_blank",
        instruction="Complete.",
        question=question,
        options=[],
        answer="will",
        explanation="e",
    )


EXERCISES = [make_exercise("a _____"), make_exercise("b _____"), make_exercise("c _____")]


def test_exercises_are_split_by_the_checks() -> None:
    checks = ExerciseChecks(
        checks=[
            ExerciseCheck(index=0, is_correct=True, problem=""),
            ExerciseCheck(index=1, is_correct=False, problem="Two options are correct."),
            ExerciseCheck(index=2, is_correct=True, problem=""),
        ]
    )

    accepted, rejected = split_by_checks(EXERCISES, checks)

    assert [e.question for e in accepted] == ["a _____", "c _____"]
    assert rejected[0].problem == "Two options are correct."


def test_unchecked_exercises_are_rejected() -> None:
    checks = ExerciseChecks(checks=[ExerciseCheck(index=0, is_correct=True, problem="")])

    accepted, rejected = split_by_checks(EXERCISES, checks)

    assert len(accepted) == 1
    assert len(rejected) == 2


def test_checks_for_unknown_indexes_are_ignored() -> None:
    checks = ExerciseChecks(
        checks=[ExerciseCheck(index=i, is_correct=True, problem="") for i in (0, 1, 2, 99)]
    )

    accepted, rejected = split_by_checks(EXERCISES, checks)

    assert len(accepted) == 3
    assert rejected == []
