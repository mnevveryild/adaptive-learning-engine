import unicodedata
from collections.abc import Iterator

from openai import OpenAI

from app.core.exceptions import LLMResponseError
from app.schemas.curriculum import FeedbackLanguage, LearnerProfile, Unit
from app.schemas.vocabulary import VocabularyItem, VocabularyLesson, WordChoice, WordSelection

PROMPT_VERSION = "vocabulary-v3"
BATCH_SIZE = 10
MIN_COVERAGE = 0.8

LANGUAGE_NAMES = {
    FeedbackLanguage.TURKISH: "Turkish",
    FeedbackLanguage.ENGLISH: "English",
}

SELECTION_INSTRUCTIONS = """\
You are an experienced English teacher planning a vocabulary lesson.

Student level: {level} (CEFR)
Unit topic: {unit_title}

Choose exactly {word_count} English words or short phrases for this unit.

Rules:
1. Choose words that are useful in real situations related to the unit topic.
2. Choose words that fit a {level} student: not too easy and not too difficult. \
Avoid very basic words that a {level} student already knows.
3. Every word must be different. Do not include two forms of the same word.
4. Give each word in its base form.
5. Cover different situations within the topic, not just one.
"""

ENRICHMENT_INSTRUCTIONS = """\
You are an experienced English teacher writing vocabulary cards.

Student level: {level} (CEFR)
Unit topic: {unit_title}

The user gives you a list of words. Write one card for EACH word, in the same order.
Do not add, remove or change any word.

Rules:
1. Write "definition" in simple English that a {level} student can understand.
2. Write "turkish_meaning" in Turkish. It must match the meaning used in the example.
3. "example_sentence" must use the word naturally and must be about the unit topic.
4. Write "usage_note" in {language}: one sentence about when or where the word is \
typically used.
5. Write "quiz_sentence": a NEW sentence about the unit topic, different from the \
example, that contains the word EXACTLY as given (same spelling, no other form).
"""


class VocabularyGenerator:
    def __init__(self, client: OpenAI, model: str) -> None:
        self._client = client
        self._model = model

    def generate(self, unit: Unit, learner: LearnerProfile) -> VocabularyLesson:
        words = self._select_words(unit, learner)
        items: list[VocabularyItem] = []
        for batch in _batches(words, BATCH_SIZE):
            items.extend(self._write_cards(batch, unit, learner))
        return clean_vocabulary_lesson(VocabularyLesson(items=items), learner.words_per_unit)

    def _select_words(self, unit: Unit, learner: LearnerProfile) -> list[WordChoice]:
        response = self._client.responses.parse(
            model=self._model,
            instructions=SELECTION_INSTRUCTIONS.format(
                level=learner.level.value,
                unit_title=unit.title,
                word_count=learner.words_per_unit,
            ),
            input="Choose the words.",
            text_format=WordSelection,
        )
        if response.output_parsed is None:
            raise LLMResponseError("The model did not return a valid word selection.")
        return remove_duplicate_words(response.output_parsed.words)[: learner.words_per_unit]

    def _write_cards(
        self, words: list[WordChoice], unit: Unit, learner: LearnerProfile
    ) -> list[VocabularyItem]:
        response = self._client.responses.parse(
            model=self._model,
            instructions=ENRICHMENT_INSTRUCTIONS.format(
                level=learner.level.value,
                unit_title=unit.title,
                language=LANGUAGE_NAMES[learner.feedback_language],
            ),
            input="\n".join(f"{w.word} ({w.part_of_speech})" for w in words),
            text_format=VocabularyLesson,
        )
        if response.output_parsed is None:
            raise LLMResponseError("The model did not return valid vocabulary cards.")
        requested = {normalize_word(w.word) for w in words}
        return [
            item for item in response.output_parsed.items if normalize_word(item.word) in requested
        ]


def normalize_word(word: str) -> str:
    return " ".join(word.lower().replace("-", " ").split())


def _batches(words: list[WordChoice], size: int) -> Iterator[list[WordChoice]]:
    for start in range(0, len(words), size):
        yield words[start : start + size]


def remove_duplicate_words(words: list[WordChoice]) -> list[WordChoice]:
    seen: set[str] = set()
    unique = []
    for word in words:
        if normalize_word(word.word) not in seen:
            seen.add(normalize_word(word.word))
            unique.append(word)
    return unique

def contains_non_latin_letters(text: str) -> bool:
    return any(
        char.isalpha() and not unicodedata.name(char, "").startswith("LATIN") for char in text
    )


def _is_clean(item: VocabularyItem) -> bool:
    fields = [
        item.word,
        item.definition,
        item.turkish_meaning,
        item.example_sentence,
        item.usage_note,
        item.quiz_sentence,
    ]
    return not any(contains_non_latin_letters(field) for field in fields)

def clean_vocabulary_lesson(lesson: VocabularyLesson, word_count: int) -> VocabularyLesson:
    seen: set[str] = set()
    unique_items = []
    for item in lesson.items:
        if not _is_clean(item):
            continue
        if normalize_word(item.word) not in seen:
            seen.add(normalize_word(item.word))
            unique_items.append(item)

    minimum = int(word_count * MIN_COVERAGE)
    if len(unique_items) < minimum:
        raise LLMResponseError(
            f"Expected at least {minimum} unique words, got {len(unique_items)}."
        )
    return VocabularyLesson(items=unique_items[:word_count])
