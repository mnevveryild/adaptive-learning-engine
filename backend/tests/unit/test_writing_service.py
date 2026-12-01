from app.schemas.feedback import SentenceIssue
from app.schemas.writing import (
    CriterionScore,
    CriterionScores,
    WordLimit,
    WritingPrompt,
    WritingReview,
    WritingTask,
)
from app.services.writing_service import (
    MAX_ISSUES,
    build_evaluation,
    clean_review,
    count_words,
)

TASK = WritingTask(
    prompt=WritingPrompt(title="t", task="t", guiding_questions=[]),
    grammar_focus="will vs going to",
    word_limit=WordLimit(min_words=3, max_words=6),
)


def make_issue(original: str, correction: str) -> SentenceIssue:
    return SentenceIssue(
        type="error",
        category="grammar",
        original=original,
        correction=correction,
        explanation="e",
    )


def make_review(scores: tuple[int, int, int, int], issues: list[SentenceIssue]) -> WritingReview:
    task, grammar, vocabulary, organization = (CriterionScore(score=s, comment="") for s in scores)
    return WritingReview(
        scores=CriterionScores(
            task_achievement=task,
            grammar=grammar,
            vocabulary=vocabulary,
            organization=organization,
        ),
        grammar_focus_used=True,
        grammar_focus_comment="",
        issues=issues,
        strengths=[],
        next_steps=[],
        improved_text="",
        estimated_level="B1",
    )


def test_count_words_handles_contractions_and_punctuation() -> None:
    assert count_words("I'm going to visit my well-known aunt, 2 days later!") == 9


def test_evaluation_calculates_score_and_word_limit_in_code() -> None:
    evaluation = build_evaluation(TASK, "I will go there.", make_review((5, 4, 3, 4), []))

    assert evaluation.overall_score == 80  # (5+4+3+4)/4 * 20
    assert evaluation.word_count == 4
    assert evaluation.within_word_limit is True


def test_too_long_text_is_outside_the_word_limit() -> None:
    text = "one two three four five six seven"

    evaluation = build_evaluation(TASK, text, make_review((3,) * 4, []))

    assert evaluation.within_word_limit is False


def test_issues_that_are_not_in_the_text_are_removed() -> None:
    text = "Tomorrow I go to the beach."
    review = make_review(
        (3,) * 4,
        [
            make_issue("I go", "I'm going"),
            make_issue("we goes", "we go"),  # not in the text
            make_issue("beach", "beach"),  # changes nothing
        ],
    )

    cleaned = clean_review(review, text)

    assert [issue.original for issue in cleaned.issues] == ["I go"]


def test_issue_count_is_limited() -> None:
    text = "word " * 50
    review = make_review((3,) * 4, [make_issue("word", "words")] * (MAX_ISSUES + 5))

    assert len(clean_review(review, text).issues) == MAX_ISSUES
