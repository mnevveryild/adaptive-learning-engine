from openai import OpenAI

from app.core.exceptions import ConfigError, LLMResponseError
from app.rag.grammar_book import GrammarBook, GrammarUnit
from app.schemas.curriculum import Unit
from app.schemas.grammar import GrammarUnitSelection

PROMPT_VERSION = "unit-matcher-v1"
MAX_UNITS = 3

MATCHER_INSTRUCTIONS = """\
You match a grammar topic to the units of a grammar book.

The user gives you a grammar topic and the list of all units in the book.
Choose the units that teach this topic directly.

Rules:
1. Choose between 1 and {max_units} units.
2. Only choose unit numbers that appear in the list.
3. If no unit in the list teaches the topic, return an empty list.
"""


class GrammarUnitMatcher:
    def __init__(self, client: OpenAI, model: str) -> None:
        self._client = client
        self._model = model

    def match(self, topic: str, units: list[GrammarUnit]) -> list[int]:
        unit_list = "\n".join(f"{unit.number}. {unit.title}" for unit in units)
        response = self._client.responses.parse(
            model=self._model,
            instructions=MATCHER_INSTRUCTIONS.format(max_units=MAX_UNITS),
            input=f"Grammar topic: {topic}\n\nUnits:\n{unit_list}",
            text_format=GrammarUnitSelection,
        )
        if response.output_parsed is None:
            raise LLMResponseError("The model did not return a valid unit selection.")
        valid_numbers = {unit.number for unit in units}
        return clean_unit_numbers(response.output_parsed.unit_numbers, valid_numbers)


def clean_unit_numbers(numbers: list[int], valid_numbers: set[int]) -> list[int]:
    cleaned: list[int] = []
    for number in numbers:
        if number in valid_numbers and number not in cleaned:
            cleaned.append(number)
    return cleaned[:MAX_UNITS]


def resolve_grammar_units(
    unit: Unit, book: GrammarBook, matcher: GrammarUnitMatcher
) -> list[int]:
    if unit.grammar_units:
        missing = [number for number in unit.grammar_units if book.get_unit(number) is None]
        if missing:
            raise ConfigError(
                f"Unit '{unit.id}' refers to grammar units that are not in the book: {missing}"
            )
        return unit.grammar_units
    return matcher.match(unit.grammar_topic, book.units)