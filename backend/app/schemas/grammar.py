from typing import Literal

from pydantic import BaseModel, Field


class GrammarUnitSelection(BaseModel):
    unit_numbers: list[int] = Field(
        description="Numbers of the book units that teach the topic directly"
    )


ExerciseType = Literal[
    "multiple_choice",
    "fill_in_blank",
    "sentence_transformation",
    "error_correction",
    "sentence_completion",
]


class GrammarExplanation(BaseModel):
    summary: str = Field(description="A short explanation of the topic")
    rules: list[str] = Field(description="Short, clear rules of the topic")
    examples: list[str] = Field(description="Natural English example sentences")


class GrammarExercise(BaseModel):
    type: ExerciseType
    instruction: str = Field(description="A short English instruction for the student")
    question: str
    options: list[str] = Field(description="Exactly 4 options for multiple_choice, else empty")
    answer: str
    explanation: str = Field(description="Why this is the answer")


class GrammarLesson(BaseModel):
    explanation: GrammarExplanation
    exercises: list[GrammarExercise]


# --- Grading ---


class GrammarAnswers(BaseModel):
    answers: list[str | None] = []


class ExerciseResult(BaseModel):
    index: int
    type: ExerciseType
    question: str
    given_answer: str | None
    correct_answer: str
    is_correct: bool
    explanation: str
    feedback: str | None = None


class GrammarResult(BaseModel):
    score: int
    total: int
    results: list[ExerciseResult]


class AnswerJudgement(BaseModel):
    index: int
    is_correct: bool
    feedback: str = Field(description="One or two short sentences for the student")


class AnswerJudgements(BaseModel):
    judgements: list[AnswerJudgement]


# --- Verification (Phase 4) ---


class ExerciseCheck(BaseModel):
    index: int
    is_correct: bool
    problem: str = Field(description="Empty if the exercise is correct, otherwise one sentence")


class ExerciseChecks(BaseModel):
    checks: list[ExerciseCheck]


class GrammarExercises(BaseModel):
    exercises: list[GrammarExercise]


class RejectedExercise(BaseModel):
    exercise: GrammarExercise
    problem: str
