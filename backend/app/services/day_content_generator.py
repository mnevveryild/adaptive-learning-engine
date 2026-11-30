from typing import Any

from app.schemas.curriculum import LearnerProfile, Unit
from app.services.vocabulary_generator import VocabularyGenerator


class DayContentGenerator:
    """Decides which generator creates the content of each day."""

    def __init__(self, vocabulary_generator: VocabularyGenerator) -> None:
        self._vocabulary = vocabulary_generator

    def generate(self, unit: Unit, day: int, learner: LearnerProfile) -> dict[str, Any]:
        if day == 1:
            return self._vocabulary.generate(unit, learner).model_dump()
        return {"message": f"Day {day} content is not available yet."}
