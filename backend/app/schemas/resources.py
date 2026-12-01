from typing import Literal

from pydantic import BaseModel, Field

Skill = Literal["reading", "listening"]


class SearchResult(BaseModel):
    url: str
    title: str
    snippet: str


class ResourcePick(BaseModel):
    url: str
    reason: str = Field(description="Why this page fits the topic and the level, in one sentence.")


class AgentStep(BaseModel):
    """One ReAct step: the model thinks, then either searches again or finishes."""

    thought: str
    action: Literal["search", "finish"]
    query: str = Field(description="The next search query. Empty when action is finish.")
    picks: list[ResourcePick] = Field(description="The chosen pages. Empty when action is search.")


class Resource(BaseModel):
    url: str
    title: str
    reason: str


class ResourceList(BaseModel):
    skill: Skill
    resources: list[Resource]
    searches: list[str]
