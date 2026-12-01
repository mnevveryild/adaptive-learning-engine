from collections.abc import Iterator
from functools import lru_cache

from fastapi import Request
from openai import OpenAI
from sqlalchemy.orm import Session
from tavily import TavilyClient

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
from app.services.resource_agent import ResourceAgent
from app.services.vocabulary_generator import VocabularyGenerator
from app.services.writing_service import WritingService
from app.tools.web_search import TavilySearchTool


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
def get_resource_agent() -> ResourceAgent | None:
    # Optional: without a Tavily key, Days 3 and 4 return a clear error instead.
    key = get_settings().tavily_api_key
    if key is None or not key.get_secret_value():
        return None
    search_tool = TavilySearchTool(TavilyClient(api_key=key.get_secret_value()))
    return ResourceAgent(get_openai_client(), get_settings().openai_model, search_tool)


@lru_cache
def get_writing_service() -> WritingService:
    return WritingService(get_openai_client(), get_settings().openai_model)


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
        resource_agent=get_resource_agent(),
        writing_service=get_writing_service(),
    )


@lru_cache
def get_grammar_grader() -> GrammarGrader:
    return GrammarGrader(get_openai_client(), get_settings().openai_model)
