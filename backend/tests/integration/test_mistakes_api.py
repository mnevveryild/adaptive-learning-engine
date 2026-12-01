from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_day_content_generator, get_feedback_service
from app.schemas.feedback import SentenceFeedback, SentenceIssue

QUIZ_PAYLOAD = {
    "quiz": {
        "matching": [{"english": "passport", "turkish": "pasaport"}],
        "multiple_choice": [],
        "fill_in_blank": [{"sentence": "Show your _____.", "answer": "boarding pass"}],
    }
}
WRONG_ANSWERS = {"matching": {"passport": "bavul"}, "fill_in_blank": ["boarding pass"]}


class FakeGenerator:
    def version_for(self, day: int) -> str:
        return "v1"

    def generate(self, unit: Any, day: int, config: Any, **kwargs: Any) -> dict[str, Any]:
        return QUIZ_PAYLOAD


class FakeFeedbackService:
    def check_sentence(self, sentence: str, learner: Any) -> SentenceFeedback:
        issue = SentenceIssue(
            type="error",
            category="grammar",
            original="don't",
            correction="doesn't",
            explanation="Third person singular.",
        )
        return SentenceFeedback(issues=[issue], corrected_sentence="She doesn't like coffee.")


@pytest.fixture(autouse=True)
def fakes(client: TestClient) -> None:
    client.app.dependency_overrides[get_day_content_generator] = lambda: FakeGenerator()
    client.app.dependency_overrides[get_feedback_service] = lambda: FakeFeedbackService()


def test_notebook_starts_empty(client: TestClient) -> None:
    assert client.get("/api/v1/mistakes").json() == []


def test_wrong_quiz_answers_are_saved_and_listed(client: TestClient) -> None:
    client.get("/api/v1/units/travel/days/1")
    client.post("/api/v1/units/travel/days/1/quiz/grade", json=WRONG_ANSWERS)

    mistakes = client.get("/api/v1/mistakes").json()

    assert len(mistakes) == 1
    assert mistakes[0]["source"] == "quiz"
    assert mistakes[0]["unit_id"] == "travel"
    assert mistakes[0]["given_answer"] == "bavul"
    assert mistakes[0]["correct_answer"] == "pasaport"


def test_grading_the_same_quiz_twice_saves_the_mistake_once(client: TestClient) -> None:
    client.get("/api/v1/units/travel/days/1")
    for _ in range(2):
        client.post("/api/v1/units/travel/days/1/quiz/grade", json=WRONG_ANSWERS)

    assert len(client.get("/api/v1/mistakes").json()) == 1


def test_sentence_errors_are_saved_without_a_unit(client: TestClient) -> None:
    client.post("/api/v1/feedback/sentence", json={"sentence": "She don't like coffee."})

    (mistake,) = client.get("/api/v1/mistakes").json()

    assert mistake["source"] == "sentence"
    assert mistake["unit_id"] is None
    assert mistake["correct_answer"] == "doesn't"


def test_list_can_be_filtered(client: TestClient) -> None:
    client.get("/api/v1/units/travel/days/1")
    client.post("/api/v1/units/travel/days/1/quiz/grade", json=WRONG_ANSWERS)
    client.post("/api/v1/feedback/sentence", json={"sentence": "She don't like coffee."})

    assert len(client.get("/api/v1/mistakes").json()) == 2
    assert len(client.get("/api/v1/mistakes", params={"source": "quiz"}).json()) == 1
    assert len(client.get("/api/v1/mistakes", params={"unit_id": "travel"}).json()) == 1


def test_unknown_source_filter_returns_422(client: TestClient) -> None:
    assert client.get("/api/v1/mistakes", params={"source": "nope"}).status_code == 422
