from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_day_content_generator, get_grammar_grader, get_writing_service
from app.core.exceptions import LLMResponseError
from app.schemas.curriculum import AppConfig, Unit
from app.schemas.writing import (
    CriterionScore,
    CriterionScores,
    WritingEvaluation,
    WritingReview,
    WritingTask,
)
from app.services.grammar_grader import GrammarGrader
from app.services.writing_service import build_evaluation

URL = "/api/v1/units/travel/days/1"


class FakeDayContentGenerator:
    """Stands in for the real generator: no LLM call, records every call."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, int, str]] = []
        self.error: Exception | None = None
        self.version = "v1"
        self.payload: dict[str, Any] = {"items": [{"word": "passport"}]}
        self.vocabulary_words: list[str] | None = None

    def version_for(self, day: int) -> str:
        return self.version

    def generate(
        self,
        unit: Unit,
        day: int,
        config: AppConfig,
        vocabulary_words: list[str] | None = None,
    ) -> dict[str, Any]:
        self.vocabulary_words = vocabulary_words
        self.calls.append((unit.id, day, config.learner.level))
        if self.error is not None:
            raise self.error
        return self.payload


@pytest.fixture
def fake_generator(client: TestClient) -> FakeDayContentGenerator:
    generator = FakeDayContentGenerator()
    client.app.dependency_overrides[get_day_content_generator] = lambda: generator
    return generator


def test_day_content_is_generated_once(
    client: TestClient, fake_generator: FakeDayContentGenerator
) -> None:
    first = client.get(URL)
    second = client.get(URL)

    assert first.status_code == 200
    assert second.json() == first.json()
    assert len(fake_generator.calls) == 1


def test_generator_receives_unit_day_and_level(
    client: TestClient, fake_generator: FakeDayContentGenerator
) -> None:
    client.get(URL)

    assert fake_generator.calls == [("travel", 1, "B1")]


def test_invalid_day_returns_422(
    client: TestClient, fake_generator: FakeDayContentGenerator
) -> None:
    response = client.get("/api/v1/units/travel/days/7")

    assert response.status_code == 422
    assert fake_generator.calls == []


def test_unknown_unit_returns_404(
    client: TestClient, fake_generator: FakeDayContentGenerator
) -> None:
    response = client.get("/api/v1/units/does-not-exist/days/1")

    assert response.status_code == 404
    assert fake_generator.calls == []


def test_failed_generation_returns_502_and_saves_nothing(
    client: TestClient, fake_generator: FakeDayContentGenerator
) -> None:
    fake_generator.error = LLMResponseError("broken output")
    failed = client.get(URL)

    fake_generator.error = None
    retried = client.get(URL)

    assert failed.status_code == 502
    assert retried.status_code == 200
    assert len(fake_generator.calls) == 2


def test_content_is_regenerated_when_version_changes(
    client: TestClient, fake_generator: FakeDayContentGenerator
) -> None:
    client.get(URL)

    fake_generator.version = "v2"
    client.get(URL)
    client.get(URL)

    assert len(fake_generator.calls) == 2


def test_old_content_is_served_when_regeneration_fails(
    client: TestClient, fake_generator: FakeDayContentGenerator
) -> None:
    first = client.get(URL)

    fake_generator.version = "v2"
    fake_generator.error = LLMResponseError("broken output")
    second = client.get(URL)

    assert second.status_code == 200
    assert second.json() == first.json()
    assert len(fake_generator.calls) == 2



QUIZ_PAYLOAD = {
    "quiz": {
        "matching": [{"english": "passport", "turkish": "pasaport"}],
        "multiple_choice": [],
        "fill_in_blank": [{"sentence": "Show your _____.", "answer": "boarding pass"}],
    }
}
GRADE_URL = "/api/v1/units/travel/days/1/quiz/grade"


def test_quiz_is_graded_against_the_saved_lesson(
    client: TestClient, fake_generator: FakeDayContentGenerator
) -> None:
    fake_generator.payload = QUIZ_PAYLOAD
    client.get(URL)

    response = client.post(
        GRADE_URL,
        json={"matching": {"passport": "pasaport"}, "fill_in_blank": ["boarding-pass"]},
    )

    assert response.status_code == 200
    assert (response.json()["score"], response.json()["total"]) == (2, 2)


def test_grading_without_a_lesson_returns_404(
    client: TestClient, fake_generator: FakeDayContentGenerator
) -> None:
    response = client.post(GRADE_URL, json={})

    assert response.status_code == 404
    assert fake_generator.calls == []

GRAMMAR_PAYLOAD = {
    "topic": "will vs going to",
    "source_units": [],
    "lesson": {
        "explanation": {"summary": "s", "rules": [], "examples": []},
        "exercises": [
            {
                "type": "multiple_choice",
                "instruction": "Choose.",
                "question": "It _____ rain.",
                "options": ["is going to", "will", "goes", "go"],
                "answer": "is going to",
                "explanation": "e",
            },
            {
                "type": "fill_in_blank",
                "instruction": "Complete.",
                "question": "I _____ visit her.",
                "options": [],
                "answer": "am going to",
                "explanation": "e",
            },
        ],
    },
}
DAY_2_URL = "/api/v1/units/travel/days/2"
GRAMMAR_GRADE_URL = "/api/v1/units/travel/days/2/exercises/grade"


@pytest.fixture
def offline_grader(client: TestClient) -> None:
    # Closed questions never call the LLM, so the grader needs no real OpenAI client.
    # Overriding it also keeps the tests independent of the .env file.
    grader = GrammarGrader(None, "test")  # type: ignore[arg-type]
    client.app.dependency_overrides[get_grammar_grader] = lambda: grader


@pytest.mark.usefixtures("offline_grader")
def test_grammar_exercises_are_graded_against_the_saved_lesson(
    client: TestClient, fake_generator: FakeDayContentGenerator
) -> None:
    fake_generator.payload = GRAMMAR_PAYLOAD
    client.get(DAY_2_URL)

    response = client.post(GRAMMAR_GRADE_URL, json={"answers": ["is going to", "will"]})

    assert response.status_code == 200
    assert (response.json()["score"], response.json()["total"]) == (1, 2)
    assert response.json()["results"][1]["correct_answer"] == "am going to"


@pytest.mark.usefixtures("offline_grader")
def test_grading_grammar_without_a_lesson_returns_404(
    client: TestClient, fake_generator: FakeDayContentGenerator
) -> None:
    response = client.post(GRAMMAR_GRADE_URL, json={"answers": []})

    assert response.status_code == 404
    assert fake_generator.calls == []


class FakeWritingService:
    def __init__(self) -> None:
        self.texts: list[str] = []

    def evaluate(self, task: WritingTask, text: str, learner: object) -> WritingEvaluation:
        self.texts.append(text)
        return build_evaluation(task, text, EMPTY_REVIEW)


EMPTY_REVIEW = WritingReview(
    scores=CriterionScores(
        task_achievement=CriterionScore(score=4, comment=""),
        grammar=CriterionScore(score=4, comment=""),
        vocabulary=CriterionScore(score=4, comment=""),
        organization=CriterionScore(score=4, comment=""),
    ),
    grammar_focus_used=True,
    grammar_focus_comment="",
    issues=[],
    strengths=[],
    next_steps=[],
    improved_text="",
    estimated_level="B1",
)

WRITING_TASK = {
    "prompt": {"title": "My holiday", "task": "Write about it.", "guiding_questions": []},
    "grammar_focus": "will vs going to",
    "word_limit": {"min_words": 5, "max_words": 50},
}
WRITING_URL = "/api/v1/units/travel/days/5/evaluate"
TEXT = "Next summer I am going to visit Izmir with my family."


@pytest.fixture
def fake_writing(client: TestClient) -> FakeWritingService:
    service = FakeWritingService()
    client.app.dependency_overrides[get_writing_service] = lambda: service
    return service


def test_writing_is_evaluated_after_day_5_is_opened(
    client: TestClient, fake_generator: FakeDayContentGenerator, fake_writing: FakeWritingService
) -> None:
    fake_generator.payload = WRITING_TASK
    client.get("/api/v1/units/travel/days/5")

    response = client.post(WRITING_URL, json={"text": TEXT})

    assert response.status_code == 200
    assert response.json()["word_count"] == 11
    assert response.json()["overall_score"] == 80
    assert fake_writing.texts == [TEXT]


def test_writing_before_day_5_returns_404(
    client: TestClient, fake_writing: FakeWritingService
) -> None:
    response = client.post(WRITING_URL, json={"text": TEXT})

    assert response.status_code == 404


def test_too_short_writing_returns_422(
    client: TestClient, fake_writing: FakeWritingService
) -> None:
    response = client.post(WRITING_URL, json={"text": "Too short."})

    assert response.status_code == 422


def test_day_6_receives_the_saved_day_1_words(
    client: TestClient, fake_generator: FakeDayContentGenerator
) -> None:
    fake_generator.payload = {"vocabulary": {"items": [{"word": "passport"}, {"word": "luggage"}]}}
    client.get(URL)

    response = client.get("/api/v1/units/travel/days/6")

    assert response.status_code == 200
    assert fake_generator.vocabulary_words == ["passport", "luggage"]


def test_day_6_works_without_day_1_and_never_generates_it(
    client: TestClient, fake_generator: FakeDayContentGenerator
) -> None:
    response = client.get("/api/v1/units/travel/days/6")

    assert response.status_code == 200
    assert fake_generator.vocabulary_words == []
    assert fake_generator.calls == [("travel", 6, "B1")]
