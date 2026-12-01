"""Prints the Day 2 LangGraph workflow as a Mermaid diagram.

Paste the output into https://mermaid.live to see it as a picture.
"""

from app.services.grammar_workflow import GrammarLessonWorkflow

workflow = GrammarLessonWorkflow(generator=None, verifier=None)  # type: ignore[arg-type]
print(workflow._graph.get_graph().draw_mermaid())
