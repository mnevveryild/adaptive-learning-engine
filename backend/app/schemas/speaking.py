from pydantic import BaseModel


class SpeakingSession(BaseModel):
    """The Day 6 content: a ready-to-paste prompt for a ChatGPT voice conversation."""

    duration_minutes: int
    topic: str
    grammar_focus: str
    words: list[str]
    prompt: str
