import random

from app.schemas.vocabulary import PartOfSpeech, VocabularyItem, VocabularyLesson
from app.services.quiz_builder import BLANK, OPTION_COUNT, blank_out, build_vocabulary_quiz


def make_item(word: str, part_of_speech: PartOfSpeech = "noun") -> VocabularyItem:
    return VocabularyItem(
        word=word,
        part_of_speech=part_of_speech,
        definition=f"definition of {word}",
        turkish_meaning=f"{word}-tr",
        example_sentence=f"An example with {word}.",
        usage_note="note",
        quiz_sentence=f"please bring your {word} tomorrow.",
    )


def make_lesson(count: int = 12) -> VocabularyLesson:
    return VocabularyLesson(items=[make_item(f"word{i}") for i in range(count)])


def build(lesson: VocabularyLesson):
    return build_vocabulary_quiz(lesson, random.Random(42))


def test_matching_pairs_keep_word_and_meaning_together() -> None:
    quiz = build(make_lesson())

    for pair in quiz.matching:
        assert pair.turkish == f"{pair.english}-tr"


def test_multiple_choice_answer_is_the_word_of_the_definition() -> None:
    quiz = build(make_lesson())

    for question in quiz.multiple_choice:
        assert question.prompt == f"definition of {question.answer}"
        assert question.answer in question.options


def test_multiple_choice_options_are_unique() -> None:
    quiz = build(make_lesson())

    for question in quiz.multiple_choice:
        assert len(question.options) == OPTION_COUNT
        assert len(set(question.options)) == OPTION_COUNT


def test_fill_in_blank_hides_the_answer() -> None:
    quiz = build(make_lesson())

    for question in quiz.fill_in_blank:
        assert BLANK in question.sentence
        assert question.answer not in question.sentence


def test_word_inside_another_word_is_not_blanked() -> None:
    assert blank_out("I am booking a hotel.", "book") is None


def test_word_is_blanked_case_insensitively() -> None:
    assert blank_out("Passport control is here.", "passport") == f"{BLANK} control is here."


def test_items_without_the_exact_word_are_skipped() -> None:
    item = make_item("buy", "verb").model_copy(update={"quiz_sentence": "I bought a ticket."})
    lesson = VocabularyLesson(items=[item, *make_lesson(5).items])

    quiz = build(lesson)

    assert "buy" not in [question.answer for question in quiz.fill_in_blank]

def collect_tested_words(lesson: VocabularyLesson) -> list[str]:
    quiz = build(lesson)
    return (
        [pair.english for pair in quiz.matching]
        + [question.answer for question in quiz.multiple_choice]
        + [question.answer for question in quiz.fill_in_blank]
    )


def test_each_word_is_tested_in_only_one_section() -> None:
    words = collect_tested_words(make_lesson(30))

    assert len(words) == len(set(words))


def test_every_word_is_tested() -> None:
    words = collect_tested_words(make_lesson(30))

    assert len(words) == 30