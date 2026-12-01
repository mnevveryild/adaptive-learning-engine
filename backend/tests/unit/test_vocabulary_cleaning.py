import pytest

from app.core.exceptions import LLMResponseError
from app.schemas.vocabulary import VocabularyItem, VocabularyLesson
from app.services.vocabulary_generator import (
    clean_vocabulary_lesson,
    contains_non_latin_letters,
    normalize_word,
)


def make_item(word: str) -> VocabularyItem:
    return VocabularyItem(
        word=word,
        part_of_speech="noun",
        definition="test",
        turkish_meaning="test",
        example_sentence="test",
        usage_note="test",
        quiz_sentence="test",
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

@pytest.mark.parametrize(
    "text",
    [
        "The boat trip was cancelled \u05d1\u05d2\u05dc\u05dc the storm.",
        "Our \u044d\u043a\u0441\u043a\u0443\u0440\u0441\u0438\u044f was cancelled.",
    ],
)
def test_non_latin_letters_are_detected(text: str) -> None:
    assert contains_non_latin_letters(text)


@pytest.mark.parametrize(
    "text",
    [
        "We stayed at a beach resort.",
        "I\u2019m going to the caf\u00e9.",
        "Seyahat \u00f6ncesinde \u0131s\u0131nmak i\u00e7in kullan\u0131l\u0131r.",
    ],
)
def test_english_and_turkish_text_is_accepted(text: str) -> None:
    assert not contains_non_latin_letters(text)


def test_item_with_foreign_script_is_removed() -> None:
    broken = make_item("cancelled").model_copy(
        update={"example_sentence": "The trip was cancelled \u05d1\u05d2\u05dc\u05dc the storm."}
    )
    lesson = VocabularyLesson(items=[broken, *make_lesson(*[f"word{i}" for i in range(10)]).items])

    result = clean_vocabulary_lesson(lesson, word_count=10)

    assert "cancelled" not in [item.word for item in result.items]