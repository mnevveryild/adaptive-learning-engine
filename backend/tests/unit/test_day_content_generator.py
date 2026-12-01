from typing import Any

import pytest

from app.core.exceptions import ConfigError
from app.rag.grammar_book import GrammarUnit
from app.schemas.curriculum import AppConfig, Curriculum, LearnerProfile, ResourceSources, Unit
from app.schemas.grammar import GrammarExplanation, GrammarLesson
from app.schemas.resources import ResourceList
from app.services.day_content_generator import DayContentGenerator
from app.services.grammar_workflow import LessonResult

LEARNER = LearnerProfile(level="B1")
UNIT = Unit(id="travel", title="Travel", grammar_topic="will vs going to")
CONFIG = AppConfig(learner=LEARNER, curriculum=Curriculum(units=[UNIT]))
BOOK_UNITS = [
    GrammarUnit(number=20, title="I'm going to (do)", page_index=51),
    GrammarUnit(number=23, title="I will and I'm going to", page_index=57),
]


class FakeBook:
    units = BOOK_UNITS

    def get_unit(self, number: int) -> GrammarUnit | None:
        return next((unit for unit in BOOK_UNITS if unit.number == number), None)

    def explanation(self, number: int) -> str:
        return f"explanation of unit {number}"


class FakeMatcher:
    def match(self, topic: str, units: list[GrammarUnit]) -> list[int]:
        return [23]


class FakeGrammarWorkflow:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def run(self, topic: str, source_text: str, learner: LearnerProfile) -> LessonResult:
        self.calls.append((topic, source_text))
        explanation = GrammarExplanation(summary="s", rules=[], examples=[])
        lesson = GrammarLesson(explanation=explanation, exercises=[])
        return LessonResult(lesson=lesson, repair_rounds=1, rejected_total=2)


def make_generator(book: Any) -> tuple[DayContentGenerator, FakeGrammarWorkflow]:
    grammar = FakeGrammarWorkflow()
    generator = DayContentGenerator(
        vocabulary_generator=None,  # type: ignore[arg-type]  # not used on day 2
        grammar_workflow=grammar,  # type: ignore[arg-type]
        unit_matcher=FakeMatcher(),  # type: ignore[arg-type]
        grammar_book=book,
        resource_agent=None,
        writing_service=None,  # type: ignore[arg-type]
    )
    return generator, grammar


def test_day_2_uses_the_matched_book_pages_as_source() -> None:
    generator, grammar = make_generator(FakeBook())

    payload = generator.generate(UNIT, 2, CONFIG)

    assert grammar.calls == [("will vs going to", "explanation of unit 23")]
    assert payload["source_units"] == [{"number": 23, "title": "I will and I'm going to"}]
    assert "lesson" in payload
    assert payload["quality"] == {"repair_rounds": 1, "rejected_exercises": 2}


def test_day_2_without_a_book_uses_no_source() -> None:
    generator, grammar = make_generator(None)

    payload = generator.generate(UNIT, 2, CONFIG)

    assert grammar.calls == [("will vs going to", "")]
    assert payload["source_units"] == []


def test_days_have_different_versions() -> None:
    generator, _ = make_generator(None)

    assert generator.version_for(1) != generator.version_for(2)


class FakeResourceAgent:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str, str, list[str]]] = []

    def find(self, skill: str, topic: str, level: str, domains: list[str]) -> ResourceList:
        self.calls.append((skill, topic, level, domains))
        return ResourceList(skill=skill, resources=[], searches=["q"])  # type: ignore[arg-type]


def test_day_3_and_4_search_the_trusted_sites_of_each_skill() -> None:
    agent = FakeResourceAgent()
    generator = DayContentGenerator(None, None, None, None, agent, None)  # type: ignore[arg-type]
    config = CONFIG.model_copy(
        update={"sources": ResourceSources(reading=["read.org"], listening=["listen.org"])}
    )

    reading = generator.generate(UNIT, 3, config)
    generator.generate(UNIT, 4, config)

    assert agent.calls == [
        ("reading", "Travel", "B1", ["read.org"]),
        ("listening", "Travel", "B1", ["listen.org"]),
    ]
    assert reading["skill"] == "reading"


def test_day_3_without_search_key_raises_config_error() -> None:
    generator = DayContentGenerator(None, None, None, None, None, None)  # type: ignore[arg-type]

    with pytest.raises(ConfigError, match="TAVILY_API_KEY"):
        generator.generate(UNIT, 3, CONFIG)


def test_day_6_builds_the_speaking_prompt_without_any_llm() -> None:
    generator, _ = make_generator(None)

    payload = generator.generate(UNIT, 6, CONFIG, vocabulary_words=["passport"])

    assert payload["words"] == ["passport"]
    assert "Travel" in payload["prompt"]
    assert generator.version_for(6).startswith("speaking-prompt")
