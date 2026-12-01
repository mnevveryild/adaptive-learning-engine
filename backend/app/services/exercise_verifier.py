from openai import OpenAI

from app.core.exceptions import LLMResponseError
from app.schemas.grammar import ExerciseChecks, GrammarExercise, RejectedExercise

PROMPT_VERSION = "verifier-v1"

VERIFIER_INSTRUCTIONS = """\
You are a strict English grammar expert. Another teacher wrote these exercises for a
{level} student about the grammar topic "{topic}". Check every exercise carefully.

An exercise is correct only if ALL of these are true:
1. The given answer is grammatically correct.
2. It is the ONLY correct answer. For multiple_choice, no other option is also correct.
   For fill_in_blank, the blank has one clear answer.
3. For error_correction, the question has exactly one mistake and the answer fixes it.
4. The exercise practises the grammar topic.

If an exercise is not correct, set "is_correct" to false and describe the problem in
one English sentence. Return exactly one check for every exercise, with the same "index".
"""


class ExerciseVerifier:
    def __init__(self, client: OpenAI, model: str) -> None:
        self._client = client
        self._model = model

    def verify(
        self, exercises: list[GrammarExercise], topic: str, level: str
    ) -> tuple[list[GrammarExercise], list[RejectedExercise]]:
        """Splits the exercises into (accepted, rejected)."""
        if not exercises:
            return [], []

        items = [
            f"<exercise index={index}>\n"
            f"Type: {exercise.type}\n"
            f"Question: {exercise.question}\n"
            f"Options: {exercise.options}\n"
            f"Answer: {exercise.answer}\n"
            f"</exercise>"
            for index, exercise in enumerate(exercises)
        ]
        response = self._client.responses.parse(
            model=self._model,
            instructions=VERIFIER_INSTRUCTIONS.format(level=level, topic=topic),
            input="\n\n".join(items),
            text_format=ExerciseChecks,
        )
        if response.output_parsed is None:
            raise LLMResponseError("The model did not return valid exercise checks.")
        return split_by_checks(exercises, response.output_parsed)


def split_by_checks(
    exercises: list[GrammarExercise], checks: ExerciseChecks
) -> tuple[list[GrammarExercise], list[RejectedExercise]]:
    by_index = {check.index: check for check in checks.checks}
    accepted: list[GrammarExercise] = []
    rejected: list[RejectedExercise] = []
    for index, exercise in enumerate(exercises):
        check = by_index.get(index)
        if check is None:
            # Not checked = not trusted.
            rejected.append(RejectedExercise(exercise=exercise, problem="It was not verified."))
        elif check.is_correct:
            accepted.append(exercise)
        else:
            rejected.append(RejectedExercise(exercise=exercise, problem=check.problem))
    return accepted, rejected
