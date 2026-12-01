import pytest

from app.core.exceptions import ConfigError
from app.rag.grammar_book import GrammarUnit
from app.rag.unit_matcher import MAX_UNITS, clean_unit_numbers, resolve_grammar_units
from app.schemas.curriculum import Unit

BOOK_UNITS = [
    GrammarUnit(number=5, title="Past simple (I did)", page_index=21),
    GrammarUnit(number=20, title="I'm going to (do)", page_index=51),
    GrammarUnit(number=23, title="I will and I'm going to", page_index=57),
]


class FakeBook:
    units = BOOK_UNITS

    def get_unit(self, number: int) -> GrammarUnit | None:
        return next((unit for unit in BOOK_UNITS if unit.number == number), None)


class FakeMatcher:
    def __init__(self) -> None:
        self.calls: list[str] = []

    def match(self, topic: str, units: list[GrammarUnit]) -> list[int]:
        self.calls.append(topic)
        return [23]


def make_unit(grammar_units: list[int]) -> Unit:
    return Unit(
        id="travel",
        title="Travel",
        grammar_topic="will vs going to",
        grammar_units=grammar_units,
    )


def test_unknown_and_duplicate_numbers_are_removed() -> None:
    assert clean_unit_numbers([20, 999, 20, 23], {5, 20, 23}) == [20, 23]


def test_number_of_units_is_limited() -> None:
    numbers = list(range(1, 10))

    assert len(clean_unit_numbers(numbers, set(numbers))) == MAX_UNITS


def test_manual_units_are_used_without_calling_the_llm() -> None:
    matcher = FakeMatcher()

    result = resolve_grammar_units(make_unit([20]), FakeBook(), matcher)

    assert result == [20]
    assert matcher.calls == []


def test_llm_matches_units_when_none_are_given() -> None:
    matcher = FakeMatcher()

    result = resolve_grammar_units(make_unit([]), FakeBook(), matcher)

    assert result == [23]
    assert matcher.calls == ["will vs going to"]


def test_manual_unit_that_is_not_in_the_book_raises_an_error() -> None:
    with pytest.raises(ConfigError, match=r"\[999\]"):
        resolve_grammar_units(make_unit([20, 999]), FakeBook(), FakeMatcher())