import re
from pathlib import Path
from typing import Any, Protocol

from pydantic import BaseModel, ConfigDict
from pypdf import PdfReader

from app.core.exceptions import ConfigError

UNIT_TITLE = re.compile(r"^(\d+)\s+(.+)$")


class GrammarUnit(BaseModel):
    model_config = ConfigDict(frozen=True)

    number: int
    title: str
    page_index: int


class OutlineReader(Protocol):
    outline: list[Any]

    def get_destination_page_number(self, destination: Any) -> int: ...


def read_units(reader: OutlineReader) -> list[GrammarUnit]:
    units = []
    for item in reader.outline:
        if isinstance(item, list):
            continue
        match = UNIT_TITLE.match(item.title)
        if match:
            units.append(
                GrammarUnit(
                    number=int(match.group(1)),
                    title=match.group(2).strip(),
                    page_index=reader.get_destination_page_number(item),
                )
            )
    return units


class GrammarBook:
    def __init__(self, path: Path) -> None:
        if not path.is_file():
            raise ConfigError(f"Grammar book not found: {path}")
        self._reader = PdfReader(path)
        self.units = read_units(self._reader)
        if not self.units:
            raise ConfigError(f"No numbered units found in the outline of {path}")
        self._units_by_number = {unit.number: unit for unit in self.units}

    def get_unit(self, number: int) -> GrammarUnit | None:
        return self._units_by_number.get(number)

    def explanation(self, number: int) -> str:
        unit = self.get_unit(number)
        if unit is None:
            raise ConfigError(f"Grammar unit {number} does not exist in the book.")
        return self._reader.pages[unit.page_index].extract_text() or ""