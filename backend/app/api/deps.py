from collections.abc import Iterator
from functools import lru_cache

from fastapi import Request
from openai import OpenAI
from sqlalchemy.orm import Session

from app.core.settings import Settings
from app.schemas.curriculum import AppConfig
from app.services.day_content_generator import DayContentGenerator
from app.services.feedback_service import FeedbackService
from app.services.vocabulary_generator import VocabularyGenerator


def get_app_config(request: Request) -> AppConfig:
    return request.app.state.app_config


def get_db_session(request: Request) -> Iterator[Session]:
    with request.app.state.session_factory() as session:
        yield session


# lru cache fonksiyonun sonucunu hafızada tutar
@lru_cache
def get_settings() -> Settings:
    return Settings()


@lru_cache
def get_feedback_service() -> FeedbackService:
    settings = get_settings()
    client = OpenAI(api_key=settings.openai_api_key.get_secret_value())
    return FeedbackService(client, settings.openai_model)


@lru_cache
def get_openai_client() -> OpenAI:
    return OpenAI(api_key=get_settings().openai_api_key.get_secret_value())


@lru_cache
def get_feedback_service() -> FeedbackService:
    return FeedbackService(get_openai_client(), get_settings().openai_model)


@lru_cache
def get_day_content_generator() -> DayContentGenerator:
    vocabulary_generator = VocabularyGenerator(get_openai_client(), get_settings().openai_model)
    return DayContentGenerator(vocabulary_generator)
