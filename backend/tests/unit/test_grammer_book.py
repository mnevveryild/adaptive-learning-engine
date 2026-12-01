from dataclasses import dataclass
from typing import Any

from app.rag.grammar_book import read_units


@dataclass
class FakeOutlineItem:
    title: str
    page_index: int


class FakeReader:
    def __init__(self, outline: list[Any]) -> None:
        self.outline = outline

    def get_destination_page_number(self, destination: FakeOutlineItem) -> int:
        return destination.page_index


def test_numbered_units_are_read_with_their_pages() -> None:
    reader = FakeReader(
        [
            FakeOutlineItem("Contents", 4),
            FakeOutlineItem("20 I'm going to (do)", 51),
            FakeOutlineItem("23 I will and I'm going to", 57),
            FakeOutlineItem("Appendix 3 The future", 306),
        ]
    )

    units = read_units(reader)

    assert [(u.number, u.title, u.page_index) for u in units] == [
        (20, "I'm going to (do)", 51),
        (23, "I will and I'm going to", 57),
    ]


def test_nested_outline_entries_are_skipped() -> None:
    reader = FakeReader([FakeOutlineItem("1 Present continuous", 13), [FakeOutlineItem("A", 13)]])

    units = read_units(reader)

    assert [u.number for u in units] == [1]