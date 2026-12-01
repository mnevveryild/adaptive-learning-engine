from typing import Any

from app.rag.grammar_book import GrammarUnit
from app.schemas.curriculum import LearnerProfile, Unit
from app.schemas.grammar import GrammarExplanation, GrammarLesson
from app.services.day_content_generator import DayContentGenerator
from app.services.grammar_workflow import LessonResult

LEARNER = LearnerProfile(level="B1")
UNIT = Unit(id="travel", title="Travel", grammar_topic="will vs going to")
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
    )
    return generator, grammar


def test_day_2_uses_the_matched_book_pages_as_source() -> None:
    generator, grammar = make_generator(FakeBook())

    payload = generator.generate(UNIT, 2, LEARNER)

    assert grammar.calls == [("will vs going to", "explanation of unit 23")]
    assert payload["source_units"] == [{"number": 23, "title": "I will and I'm going to"}]
    assert "lesson" in payload
    assert payload["quality"] == {"repair_rounds": 1, "rejected_exercises": 2}


def test_day_2_without_a_book_uses_no_source() -> None:
    generator, grammar = make_generator(None)

    payload = generator.generate(UNIT, 2, LEARNER)

    assert grammar.calls == [("will vs going to", "")]
    assert payload["source_units"] == []


def test_days_have_different_versions() -> None:
    generator, _ = make_generator(None)

    assert generator.version_for(1) != generator.version_for(2)
