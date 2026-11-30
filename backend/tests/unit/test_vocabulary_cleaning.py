import pytest

from app.core.exceptions import LLMResponseError
from app.schemas.vocabulary import VocabularyItem, VocabularyLesson
from app.services.vocabulary_generator import clean_vocabulary_lesson, normalize_word


def make_item(word: str) -> VocabularyItem:
    return VocabularyItem(
        word=word,
        part_of_speech="noun",
        definition="test",
        turkish_meaning="test",
        example_sentence="test",
        usage_note="test",
    )


def make_lesson(*words: str) -> VocabularyLesson:
    return VocabularyLesson(items=[make_item(word) for word in words])


def test_duplicate_words_are_removed() -> None:
    lesson = make_lesson("passport", "Passport ", *[f"word{i}" for i in range(9)])

    result = clean_vocabulary_lesson(lesson, word_count=10)

    words = [item.word.strip().lower() for item in result.items]
    assert words.count("passport") == 1


def test_extra_words_are_trimmed() -> None:
    lesson = make_lesson(*[f"word{i}" for i in range(15)])

    result = clean_vocabulary_lesson(lesson, word_count=10)

    assert len(result.items) == 10


def test_too_few_words_raise_an_error() -> None:
    lesson = make_lesson(*[f"word{i}" for i in range(20)])

    with pytest.raises(LLMResponseError, match="at least 24"):
        clean_vocabulary_lesson(lesson, word_count=30)

@pytest.mark.parametrize(
    ("first", "second"),
    [
        ("check-in", "check in"),
        ("Check In", "check in"),
        ("book  a room", "book a room"),
        (" passport ", "passport"),
    ],
)
def test_word_variants_are_normalized_to_the_same_form(first: str, second: str) -> None:
    assert normalize_word(first) == normalize_word(second)


def test_hyphenated_and_spaced_words_are_duplicates() -> None:
    lesson = make_lesson("check-in", "check in", *[f"word{i}" for i in range(9)])

    result = clean_vocabulary_lesson(lesson, word_count=10)

    assert [normalize_word(item.word) for item in result.items].count("check in") == 1
