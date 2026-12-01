import random
from typing import Any

from app.core.exceptions import ConfigError
from app.rag.grammar_book import GrammarBook
from app.rag.unit_matcher import PROMPT_VERSION as MATCHER_VERSION
from app.rag.unit_matcher import GrammarUnitMatcher, resolve_grammar_units
from app.schemas.curriculum import AppConfig, LearnerProfile, Unit
from app.services.exercise_verifier import PROMPT_VERSION as VERIFIER_VERSION
from app.services.grammar_generator import PROMPT_VERSION as GRAMMAR_VERSION
from app.services.grammar_workflow import WORKFLOW_VERSION, GrammarLessonWorkflow
from app.services.quiz_builder import QUIZ_VERSION, build_vocabulary_quiz
from app.services.resource_agent import AGENT_VERSION, ResourceAgent
from app.services.speaking_prompt import PROMPT_VERSION as SPEAKING_VERSION
from app.services.speaking_prompt import build_speaking_prompt
from app.services.vocabulary_generator import PROMPT_VERSION as VOCABULARY_VERSION
from app.services.vocabulary_generator import VocabularyGenerator
from app.services.writing_service import PROMPT_VERSION as WRITING_VERSION
from app.services.writing_service import WritingService

PLACEHOLDER_VERSION = "placeholder-v1"
SKILL_BY_DAY = {3: "reading", 4: "listening"}


class DayContentGenerator:
    """Decides which generator creates the content of each day."""

    def __init__(
        self,
        vocabulary_generator: VocabularyGenerator,
        grammar_workflow: GrammarLessonWorkflow,
        unit_matcher: GrammarUnitMatcher,
        grammar_book: GrammarBook | None,
        resource_agent: ResourceAgent | None,
        writing_service: WritingService,
    ) -> None:
        self._vocabulary = vocabulary_generator
        self._grammar = grammar_workflow
        self._matcher = unit_matcher
        self._book = grammar_book
        self._resources = resource_agent
        self._writing = writing_service

    def version_for(self, day: int) -> str:
        if day == 1:
            return f"{VOCABULARY_VERSION}+{QUIZ_VERSION}"
        if day == 2:
            return f"{GRAMMAR_VERSION}+{MATCHER_VERSION}+{VERIFIER_VERSION}+{WORKFLOW_VERSION}"
        if day in SKILL_BY_DAY:
            return AGENT_VERSION
        if day == 5:
            return WRITING_VERSION
        if day == 6:
            return SPEAKING_VERSION
        return PLACEHOLDER_VERSION

    def generate(
        self,
        unit: Unit,
        day: int,
        config: AppConfig,
        vocabulary_words: list[str] | None = None,
    ) -> dict[str, Any]:
        learner = config.learner
        if day == 1:
            lesson = self._vocabulary.generate(unit, learner)
            quiz = build_vocabulary_quiz(lesson, random.Random())
            return {"vocabulary": lesson.model_dump(), "quiz": quiz.model_dump()}
        if day == 2:
            return self._generate_grammar(unit, learner)
        if day in SKILL_BY_DAY:
            return self._find_resources(unit, day, config)
        if day == 5:
            return self._writing.create_task(unit, learner).model_dump()
        if day == 6:
            return build_speaking_prompt(unit, learner, vocabulary_words).model_dump()
        return {"message": f"Day {day} content is not available yet."}

    def _generate_grammar(self, unit: Unit, learner: LearnerProfile) -> dict[str, Any]:
        source_units = []
        source_text = ""
        if self._book is not None:
            numbers = resolve_grammar_units(unit, self._book, self._matcher)
            source_units = [unit_ for unit_ in self._book.units if unit_.number in numbers]
            source_text = "\n\n".join(self._book.explanation(n) for n in numbers)

        result = self._grammar.run(unit.grammar_topic, source_text, learner)
        return {
            "topic": unit.grammar_topic,
            "source_units": [{"number": u.number, "title": u.title} for u in source_units],
            "lesson": result.lesson.model_dump(),
            "quality": {
                "repair_rounds": result.repair_rounds,
                "rejected_exercises": result.rejected_total,
            },
        }

    def _find_resources(self, unit: Unit, day: int, config: AppConfig) -> dict[str, Any]:
        if self._resources is None:
            raise ConfigError("TAVILY_API_KEY is not set in .env. Days 3 and 4 need it.")
        skill = SKILL_BY_DAY[day]
        sources = getattr(config.sources, skill)
        result = self._resources.find(skill, unit.title, config.learner.level.value, sources)
        return result.model_dump()
