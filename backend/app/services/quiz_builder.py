import random
import re

from app.schemas.quiz import (
    FillInBlankQuestion,
    MatchingPair,
    MultipleChoiceQuestion,
    VocabularyQuiz,
)
from app.schemas.vocabulary import VocabularyItem, VocabularyLesson

BLANK = "_____"
QUIZ_VERSION = "quiz-v2"
OPTION_COUNT = 4


def build_vocabulary_quiz(lesson: VocabularyLesson, rng: random.Random) -> VocabularyQuiz:
    items = list(lesson.items)
    rng.shuffle(items)
    matching_items = items[0::3]
    choice_items = items[1::3]
    blank_items = items[2::3]
    return VocabularyQuiz(
        matching=[
            MatchingPair(english=item.word, turkish=item.turkish_meaning)
            for item in matching_items
        ],
        multiple_choice=_build_multiple_choice(choice_items, items, rng),
        fill_in_blank=_build_fill_in_blank(blank_items),
    )


def blank_out(sentence: str, word: str) -> str | None:
    pattern = re.compile(rf"\b{re.escape(word)}\b", re.IGNORECASE)
    if pattern.search(sentence) is None:
        return None
    return pattern.sub(BLANK, sentence, count=1)


def _build_multiple_choice(
    items: list[VocabularyItem], all_items: list[VocabularyItem], rng: random.Random
) -> list[MultipleChoiceQuestion]:
    questions = []
    for item in items:
        others = [other for other in all_items if other.word != item.word]
        same_type = [other.word for other in others if other.part_of_speech == item.part_of_speech]
        pool = same_type if len(same_type) >= OPTION_COUNT - 1 else [o.word for o in others]
        if len(pool) < OPTION_COUNT - 1:
            continue
        options = rng.sample(pool, OPTION_COUNT - 1) + [item.word]
        rng.shuffle(options)
        questions.append(
            MultipleChoiceQuestion(prompt=item.definition, options=options, answer=item.word)
        )
    return questions


def _build_fill_in_blank(items: list[VocabularyItem]) -> list[FillInBlankQuestion]:
    questions = []
    for item in items:
        sentence = blank_out(item.quiz_sentence, item.word)
        if sentence is not None:
            questions.append(FillInBlankQuestion(sentence=sentence, answer=item.word))
    return questions
