"""Phase 4: a LangGraph workflow that generates, verifies and repairs a grammar lesson.

    START -> generate -> verify --(rejected exercises and rounds left)--> repair
                           ^                                                  |
                           |__________________________________________________|
                         verify --(otherwise)--> END
"""

from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from pydantic import BaseModel

from app.core.exceptions import LLMResponseError
from app.schemas.curriculum import LearnerProfile
from app.schemas.grammar import GrammarExercise, GrammarExplanation, GrammarLesson, RejectedExercise
from app.services.exercise_verifier import ExerciseVerifier
from app.services.grammar_generator import MIN_EXERCISES, GrammarLessonGenerator

WORKFLOW_VERSION = "workflow-v1"
MAX_REPAIR_ROUNDS = 2


class LessonState(TypedDict):
    topic: str
    source_text: str
    learner: LearnerProfile
    explanation: GrammarExplanation | None
    pending: list[GrammarExercise]
    accepted: list[GrammarExercise]
    rejected: list[RejectedExercise]
    repair_rounds: int
    rejected_total: int


class LessonResult(BaseModel):
    lesson: GrammarLesson
    repair_rounds: int
    rejected_total: int


class GrammarLessonWorkflow:
    def __init__(self, generator: GrammarLessonGenerator, verifier: ExerciseVerifier) -> None:
        self._generator = generator
        self._verifier = verifier
        self._graph = self._build_graph()

    def _build_graph(self) -> CompiledStateGraph:
        graph = StateGraph(LessonState)
        graph.add_node("generate", self._generate)
        graph.add_node("verify", self._verify)
        graph.add_node("repair", self._repair)
        graph.add_edge(START, "generate")
        graph.add_edge("generate", "verify")
        graph.add_conditional_edges(
            "verify", self._route, {"repair": "repair", "done": END}
        )
        graph.add_edge("repair", "verify")
        return graph.compile()

    def run(self, topic: str, source_text: str, learner: LearnerProfile) -> LessonResult:
        initial: LessonState = {
            "topic": topic,
            "source_text": source_text,
            "learner": learner,
            "explanation": None,
            "pending": [],
            "accepted": [],
            "rejected": [],
            "repair_rounds": 0,
            "rejected_total": 0,
        }
        final = self._graph.invoke(initial)

        if final["explanation"] is None or len(final["accepted"]) < MIN_EXERCISES:
            raise LLMResponseError(
                f"Only {len(final['accepted'])} exercises passed verification "
                f"(at least {MIN_EXERCISES} needed)."
            )
        lesson = GrammarLesson(explanation=final["explanation"], exercises=final["accepted"])
        return LessonResult(
            lesson=lesson,
            repair_rounds=final["repair_rounds"],
            rejected_total=final["rejected_total"],
        )

    # --- Nodes: each one receives the state and returns only the fields it changes ---

    def _generate(self, state: LessonState) -> dict:
        lesson = self._generator.generate(state["topic"], state["source_text"], state["learner"])
        return {"explanation": lesson.explanation, "pending": lesson.exercises}

    def _verify(self, state: LessonState) -> dict:
        accepted, rejected = self._verifier.verify(
            state["pending"], state["topic"], state["learner"].level.value
        )
        return {
            "accepted": state["accepted"] + accepted,
            "rejected": rejected,
            "pending": [],
            "rejected_total": state["rejected_total"] + len(rejected),
        }

    def _repair(self, state: LessonState) -> dict:
        replacements = self._generator.write_replacements(
            state["topic"], state["source_text"], state["learner"], state["rejected"]
        )
        return {
            "pending": replacements,
            "rejected": [],
            "repair_rounds": state["repair_rounds"] + 1,
        }

    # --- Conditional edge: decides where to go after "verify" ---

    @staticmethod
    def _route(state: LessonState) -> str:
        if state["rejected"] and state["repair_rounds"] < MAX_REPAIR_ROUNDS:
            return "repair"
        return "done"
