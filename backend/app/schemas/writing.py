from pydantic import BaseModel, ConfigDict, Field

from app.schemas.curriculum import CEFRLevel
from app.schemas.feedback import SentenceIssue


class WritingPrompt(BaseModel):
    """What the LLM writes for Day 5."""

    title: str
    task: str = Field(description="What the student should write, in 2-3 simple sentences")
    guiding_questions: list[str] = Field(description="3-5 questions that give the student ideas")


class WordLimit(BaseModel):
    min_words: int
    max_words: int


class WritingTask(BaseModel):
    """The Day 5 content: the prompt plus the rules that code decides."""

    prompt: WritingPrompt
    grammar_focus: str
    word_limit: WordLimit


class WritingSubmission(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    text: str = Field(min_length=20, max_length=4000)


class CriterionScore(BaseModel):
    score: int = Field(ge=1, le=5, description="1 = very weak, 5 = excellent for the level")
    comment: str


class CriterionScores(BaseModel):
    # Fixed fields: the model cannot forget or invent a criterion.
    task_achievement: CriterionScore
    grammar: CriterionScore
    vocabulary: CriterionScore
    organization: CriterionScore


class WritingReview(BaseModel):
    """What the LLM returns. Nothing here can be calculated by code."""

    scores: CriterionScores
    grammar_focus_used: bool = Field(description="Did the student use the grammar focus?")
    grammar_focus_comment: str
    issues: list[SentenceIssue]
    strengths: list[str]
    next_steps: list[str]
    improved_text: str = Field(description="The student's text with every error fixed")
    estimated_level: CEFRLevel


class WritingEvaluation(BaseModel):
    """What the API returns: the review plus the facts that code calculated."""

    word_count: int
    word_limit: WordLimit
    within_word_limit: bool
    overall_score: int = Field(description="0-100, the average of the four criteria")
    review: WritingReview
