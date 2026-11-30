from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_day_content_generator
from app.core.exceptions import LLMResponseError
from app.schemas.curriculum import LearnerProfile, Unit

URL = "/api/v1/units/travel/days/1"


class FakeDayContentGenerator:
    """Stands in for the real generator: no LLM call, records every call."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, int, str]] = []
        self.error: Exception | None = None

    def generate(self, unit: Unit, day: int, learner: LearnerProfile) -> dict[str, Any]:
        self.calls.append((unit.id, day, learner.level))
        if self.error is not None:
            raise self.error
        return {"items": [{"word": "passport"}]}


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
