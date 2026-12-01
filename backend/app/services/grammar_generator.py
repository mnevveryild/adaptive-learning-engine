import re

from openai import OpenAI

from app.core.exceptions import LLMResponseError
from app.schemas.curriculum import FeedbackLanguage, LearnerProfile
from app.schemas.grammar import GrammarExercise, GrammarExercises, GrammarLesson, RejectedExercise
from app.services.quiz_builder import BLANK
from app.services.vocabulary_generator import contains_non_latin_letters, normalize_word

PROMPT_VERSION = "grammar-v1"
EXERCISES_PER_TYPE = 2
MIN_EXERCISES = 6

LANGUAGE_NAMES = {
    FeedbackLanguage.TURKISH: "Turkish",
    FeedbackLanguage.ENGLISH: "English",
}

GRAMMAR_INSTRUCTIONS = """\
You are an experienced English teacher preparing a grammar lesson.

Student level: {level} (CEFR)
Grammar topic: {topic}

Write:
1. "explanation": a short explanation of the topic for this student.
   - Write "summary" and "rules" in {language}, in simple words.
   - Write 3 to 5 natural English sentences in "examples".
2. "exercises": exactly {per_type} exercises of EACH of these types:
   multiple_choice, fill_in_blank, sentence_transformation, error_correction,
   sentence_completion.

Exercise rules:
- Every exercise must practise the grammar topic.
- Write original sentences. Never copy sentences from the source text.
- multiple_choice: "question" contains "{blank}". "options" has exactly 4 different
  options. "answer" is exactly one of the options.
- fill_in_blank: "question" contains "{blank}" exactly once. "options" is empty.
  "answer" is only the missing word or words.
- sentence_transformation: "question" gives a sentence and says how to change it.
  "answer" is the full new sentence.
- error_correction: "question" is a sentence with exactly ONE grammar mistake.
  "answer" is the full corrected sentence.
- sentence_completion: "question" is the beginning of a sentence.
  "answer" is one natural way to complete it.
- Write "explanation" in {language}: why the answer is correct.
"""

SOURCE_TEMPLATE = """\
Use these pages from the student's grammar book as your main source. Follow their
explanations and terminology. The text was extracted from a PDF and may contain
broken words (for example "off ered" instead of "offered"); never copy these errors.

<source>
{source}
</source>

Create the lesson."""

NO_SOURCE_INPUT = (
    "There is no source text for this topic. Use your own knowledge. Create the lesson."
)

REPLACEMENT_TEMPLATE = """\
Some exercises you wrote were rejected by a reviewer. Write ONE new exercise for each
rejected exercise below: same type, a different sentence, and avoid the problem.

{rejected}

{source_part}"""

BLANK_PATTERN = re.compile(r"_{3,}")


class GrammarLessonGenerator:
    def __init__(self, client: OpenAI, model: str) -> None:
        self._client = client
        self._model = model

    def _instructions(self, topic: str, learner: LearnerProfile) -> str:
        return GRAMMAR_INSTRUCTIONS.format(
            level=learner.level.value,
            topic=topic,
            language=LANGUAGE_NAMES[learner.feedback_language],
            per_type=EXERCISES_PER_TYPE,
            blank=BLANK,
        )

    def generate(self, topic: str, source_text: str, learner: LearnerProfile) -> GrammarLesson:
        instructions = self._instructions(topic, learner)
        user_input = SOURCE_TEMPLATE.format(source=source_text) if source_text else NO_SOURCE_INPUT
        response = self._client.responses.parse(
            model=self._model,
            instructions=instructions,
            input=user_input,
            text_format=GrammarLesson,
        )
        if response.output_parsed is None:
            raise LLMResponseError("The model did not return a valid grammar lesson.")
        return clean_grammar_lesson(response.output_parsed)

    def write_replacements(
        self,
        topic: str,
        source_text: str,
        learner: LearnerProfile,
        rejected: list[RejectedExercise],
    ) -> list[GrammarExercise]:
        rejected_text = "\n\n".join(
            f"<rejected type={item.exercise.type}>\n"
            f"Question: {item.exercise.question}\n"
            f"Answer: {item.exercise.answer}\n"
            f"Problem: {item.problem}\n"
            f"</rejected>"
            for item in rejected
        )
        source_part = SOURCE_TEMPLATE.format(source=source_text) if source_text else NO_SOURCE_INPUT
        response = self._client.responses.parse(
            model=self._model,
            instructions=self._instructions(topic, learner),
            input=REPLACEMENT_TEMPLATE.format(rejected=rejected_text, source_part=source_part),
            text_format=GrammarExercises,
        )
        if response.output_parsed is None:
            raise LLMResponseError("The model did not return valid replacement exercises.")
        exercises = [_normalize_blanks(exercise) for exercise in response.output_parsed.exercises]
        return [exercise for exercise in exercises if is_valid_exercise(exercise)]


def clean_grammar_lesson(lesson: GrammarLesson) -> GrammarLesson:
    exercises = [_normalize_blanks(exercise) for exercise in lesson.exercises]
    valid = [exercise for exercise in exercises if is_valid_exercise(exercise)]
    if len(valid) < MIN_EXERCISES:
        raise LLMResponseError(
            f"Expected at least {MIN_EXERCISES} valid exercises, got {len(valid)}."
        )
    return lesson.model_copy(update={"exercises": valid})


def _normalize_blanks(exercise: GrammarExercise) -> GrammarExercise:
    return exercise.model_copy(update={"question": BLANK_PATTERN.sub(BLANK, exercise.question)})


def is_valid_exercise(exercise: GrammarExercise) -> bool:
    texts = [exercise.question, exercise.answer, exercise.explanation, *exercise.options]
    if any(contains_non_latin_letters(text) for text in texts) or not exercise.answer.strip():
        return False
    if exercise.type == "multiple_choice":
        return (
            exercise.question.count(BLANK) == 1
            and len(exercise.options) == 4
            and len(set(exercise.options)) == 4
            and exercise.answer in exercise.options
        )
    if exercise.type == "fill_in_blank":
        return exercise.question.count(BLANK) == 1
    if exercise.type == "error_correction":
        return normalize_word(exercise.question) != normalize_word(exercise.answer)
    return True