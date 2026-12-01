from typing import Literal

from pydantic import BaseModel


class MatchingPair(BaseModel):
    english: str
    turkish: str


class MultipleChoiceQuestion(BaseModel):
    prompt: str
    options: list[str]
    answer: str


class FillInBlankQuestion(BaseModel):
    sentence: str
    answer: str


class VocabularyQuiz(BaseModel):
    matching: list[MatchingPair]
    multiple_choice: list[MultipleChoiceQuestion]
    fill_in_blank: list[FillInBlankQuestion]


class QuizAnswers(BaseModel):
    matching: dict[str, str] = {}
    multiple_choice: list[str | None] = []
    fill_in_blank: list[str | None] = []


QuizSection = Literal["matching", "multiple_choice", "fill_in_blank"]


class QuestionResult(BaseModel):
    section: QuizSection
    question: str
    given_answer: str | None
    correct_answer: str
    is_correct: bool


class QuizResult(BaseModel):
    score: int
    total: int
    results: list[QuestionResult]