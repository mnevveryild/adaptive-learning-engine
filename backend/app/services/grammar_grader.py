from openai import OpenAI

from app.core.exceptions import LLMResponseError
from app.schemas.curriculum import FeedbackLanguage, LearnerProfile
from app.schemas.grammar import (
    AnswerJudgement,
    AnswerJudgements,
    ExerciseResult,
    GrammarExercise,
    GrammarLesson,
    GrammarResult,
)
from app.services.vocabulary_generator import normalize_word

PROMPT_VERSION = "grammar-judge-v1"

LANGUAGE_NAMES = {
    FeedbackLanguage.TURKISH: "Turkish",
    FeedbackLanguage.ENGLISH: "English",
}

JUDGE_INSTRUCTIONS = """\
You are a fair English teacher checking a {level} student's answers to grammar exercises.
Grammar topic: {topic}

The user gives you a list of items. For EACH item, decide whether the student's answer
is correct.

Rules:
1. An answer is correct if it does what the instruction asks, is grammatically correct
   and uses the grammar topic correctly.
2. The answer does NOT have to match the reference answer word for word. Other correct
   answers are also correct.
3. Ignore small differences in capital letters and final punctuation.
4. Write "feedback" in {language}, in one or two short sentences. If the answer is
   wrong, explain the mistake. If it is correct, confirm it briefly.
5. Return exactly one judgement for every item, with the same "index".
"""


def normalize_sentence(text: str) -> str:
    text = text.replace("’", "'").lower().strip().rstrip(".!? ")
    return " ".join(text.split())


def check_exactly(exercise: GrammarExercise, given: str | None) -> bool | None:
    """Grades without an LLM. Returns None when only an LLM can decide."""
    if given is None or not given.strip():
        return False
    if exercise.type == "multiple_choice":
        return given.strip() == exercise.answer.strip()
    if exercise.type == "fill_in_blank":
        return normalize_word(given) == normalize_word(exercise.answer)
    if normalize_sentence(given) == normalize_sentence(exercise.answer):
        return True
    return None


class GrammarGrader:
    def __init__(self, client: OpenAI, model: str) -> None:
        self._client = client
        self._model = model

    def grade(
        self,
        lesson: GrammarLesson,
        answers: list[str | None],
        topic: str,
        learner: LearnerProfile,
    ) -> GrammarResult:
        results: list[ExerciseResult] = []
        needs_judge: list[int] = []

        for index, exercise in enumerate(lesson.exercises):
            given = answers[index] if index < len(answers) else None
            verdict = check_exactly(exercise, given)
            if verdict is None:
                needs_judge.append(index)
            results.append(
                ExerciseResult(
                    index=index,
                    type=exercise.type,
                    question=exercise.question,
                    given_answer=given,
                    correct_answer=exercise.answer,
                    is_correct=bool(verdict),
                    explanation=exercise.explanation,
                )
            )

        if needs_judge:
            judgements = self._judge(lesson, answers, needs_judge, topic, learner)
            for index in needs_judge:
                judgement = judgements[index]
                results[index] = results[index].model_copy(
                    update={"is_correct": judgement.is_correct, "feedback": judgement.feedback}
                )

        score = sum(result.is_correct for result in results)
        return GrammarResult(score=score, total=len(results), results=results)

    def _judge(
        self,
        lesson: GrammarLesson,
        answers: list[str | None],
        indexes: list[int],
        topic: str,
        learner: LearnerProfile,
    ) -> dict[int, AnswerJudgement]:
        items = []
        for index in indexes:
            exercise = lesson.exercises[index]
            items.append(
                f"<item index={index}>\n"
                f"Type: {exercise.type}\n"
                f"Instruction: {exercise.instruction}\n"
                f"Exercise: {exercise.question}\n"
                f"Reference answer: {exercise.answer}\n"
                f"Student answer: {answers[index]}\n"
                f"</item>"
            )
        response = self._client.responses.parse(
            model=self._model,
            instructions=JUDGE_INSTRUCTIONS.format(
                level=learner.level.value,
                topic=topic,
                language=LANGUAGE_NAMES[learner.feedback_language],
            ),
            input="\n\n".join(items),
            text_format=AnswerJudgements,
        )
        if response.output_parsed is None:
            raise LLMResponseError("The model did not return valid judgements.")

        judgements = {j.index: j for j in response.output_parsed.judgements if j.index in indexes}
        if len(judgements) != len(indexes):
            raise LLMResponseError("The model did not judge every answer.")
        return judgements
