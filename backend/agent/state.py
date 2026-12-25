"""Typed state shared by LangGraph nodes."""
from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    query: str
    employee_id: str
    allowed: bool
    refusal_reason: str
    route: str
    context: str
    tool_result: dict[str, Any]
    sources: list[dict[str, Any]]
    answer: str
