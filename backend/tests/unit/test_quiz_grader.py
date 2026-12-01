from app.schemas.quiz import (
    FillInBlankQuestion,
    MatchingPair,
    MultipleChoiceQuestion,
    QuizAnswers,
    VocabularyQuiz,
)
from app.services.quiz_grader import grade_vocabulary_quiz

QUIZ = VocabularyQuiz(
    matching=[MatchingPair(english="passport", turkish="pasaport")],
    multiple_choice=[
        MultipleChoiceQuestion(
            prompt="bags you take on a trip",
            options=["luggage", "visa", "ticket", "map"],
            answer="luggage",
        )
    ],
    fill_in_blank=[
        FillInBlankQuestion(sentence="You can _____ online.", answer="check in"),
    ],
)


def test_all_correct_answers_get_full_score() -> None:
    answers = QuizAnswers(
        matching={"passport": "pasaport"},
        multiple_choice=["luggage"],
        fill_in_blank=["check in"],
    )

    result = grade_vocabulary_quiz(QUIZ, answers)

    assert (result.score, result.total) == (3, 3)


def test_wrong_answers_show_the_correct_answer() -> None:
    answers = QuizAnswers(
        matching={"passport": "vize"},
        multiple_choice=["visa"],
        fill_in_blank=["book"],
    )

    result = grade_vocabulary_quiz(QUIZ, answers)

    assert result.score == 0
    assert [r.correct_answer for r in result.results] == ["pasaport", "luggage", "check in"]


def test_missing_answers_count_as_wrong() -> None:
    result = grade_vocabulary_quiz(QUIZ, QuizAnswers())

    assert result.score == 0
    assert result.total == 3


def test_fill_in_blank_ignores_case_spaces_and_hyphens() -> None:
    answers = QuizAnswers(fill_in_blank=["  Check-In "])

    result = grade_vocabulary_quiz(QUIZ, answers)

    assert result.results[-1].is_correct