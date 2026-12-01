from collections.abc import Iterator
from functools import lru_cache

from fastapi import Request
from openai import OpenAI
from sqlalchemy.orm import Session

from app.core.paths import GRAMMAR_BOOK_PATH
from app.core.settings import Settings
from app.rag.grammar_book import GrammarBook
from app.rag.unit_matcher import GrammarUnitMatcher
from app.schemas.curriculum import AppConfig
from app.services.day_content_generator import DayContentGenerator
from app.services.exercise_verifier import ExerciseVerifier
from app.services.feedback_service import FeedbackService
from app.services.grammar_generator import GrammarLessonGenerator
from app.services.grammar_grader import GrammarGrader
from app.services.grammar_workflow import GrammarLessonWorkflow
from app.services.vocabulary_generator import VocabularyGenerator


def get_app_config(request: Request) -> AppConfig:
    return request.app.state.app_config


def get_db_session(request: Request) -> Iterator[Session]:
    with request.app.state.session_factory() as session:
        yield session


# lru_cache: keeps the result in memory, so each object is created only once.
@lru_cache
def get_settings() -> Settings:
    return Settings()


@lru_cache
def get_openai_client() -> OpenAI:
    return OpenAI(api_key=get_settings().openai_api_key.get_secret_value())


@lru_cache
def get_feedback_service() -> FeedbackService:
    return FeedbackService(get_openai_client(), get_settings().openai_model)


@lru_cache
def get_grammar_book() -> GrammarBook | None:
    # The book is optional: without it, Day 2 is generated from the LLM's own knowledge.
    if not GRAMMAR_BOOK_PATH.is_file():
        return None
    return GrammarBook(GRAMMAR_BOOK_PATH)


@lru_cache
def get_day_content_generator() -> DayContentGenerator:
    client = get_openai_client()
    model = get_settings().openai_model
    return DayContentGenerator(
        vocabulary_generator=VocabularyGenerator(client, model),
        grammar_workflow=GrammarLessonWorkflow(
            GrammarLessonGenerator(client, model), ExerciseVerifier(client, model)
        ),
        unit_matcher=GrammarUnitMatcher(client, model),
        grammar_book=get_grammar_book(),
    )


@lru_cache
def get_grammar_grader() -> GrammarGrader:
    return GrammarGrader(get_openai_client(), get_settings().openai_model)
