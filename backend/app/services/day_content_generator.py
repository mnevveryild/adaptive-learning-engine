import random
from typing import Any

from app.schemas.curriculum import LearnerProfile, Unit
from app.services.quiz_builder import QUIZ_VERSION, build_vocabulary_quiz
from app.services.vocabulary_generator import PROMPT_VERSION as VOCABULARY_VERSION
from app.services.vocabulary_generator import VocabularyGenerator

PLACEHOLDER_VERSION = "placeholder-v1"


class DayContentGenerator:
    """Decides which generator creates the content of each day."""

    def __init__(self, vocabulary_generator: VocabularyGenerator) -> None:
        self._vocabulary = vocabulary_generator

    def version_for(self, day: int) -> str:
        if day == 1:
            return f"{VOCABULARY_VERSION}+{QUIZ_VERSION}"
        return PLACEHOLDER_VERSION

    def generate(self, unit: Unit, day: int, learner: LearnerProfile) -> dict[str, Any]:
        if day == 1:
            lesson = self._vocabulary.generate(unit, learner)
            quiz = build_vocabulary_quiz(lesson, random.Random())
            return {"vocabulary": lesson.model_dump(), "quiz": quiz.model_dump()}
        return {"message": f"Day {day} content is not available yet."}