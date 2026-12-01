from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict

MistakeSource = Literal["quiz", "grammar", "sentence", "writing"]


class NewMistake(BaseModel):
    source: MistakeSource
    unit_id: str | None
    day: int | None
    question: str
    given_answer: str
    correct_answer: str
    explanation: str | None = None


class MistakeResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source: MistakeSource
    unit_id: str | None
    day: int | None
    question: str
    given_answer: str
    correct_answer: str
    explanation: str | None
    created_at: datetime
