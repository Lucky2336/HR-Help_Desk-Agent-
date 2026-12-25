"""LangGraph orchestration for the HR/IT helpdesk agent."""
from __future__ import annotations

import asyncio
from typing import Literal

from langgraph.graph import END, START, StateGraph

from backend.agent.mcp_client import call_mcp_tool
from backend.agent.routing import route_query
from backend.agent.state import AgentState
from backend.rag.retrieval import retrieve_policy
from backend.security.guardrails import guard_input, guard_output, redact_pii
from backend.services.groq_client import complete

REFUSAL = "I can help with company HR policies and IT support. I can't answer that request with the information or permissions available."


def input_guard_node(state: AgentState) -> AgentState:
    result = guard_input(state["query"], state["employee_id"])
    return {"allowed": result.allowed, "refusal_reason": result.reason, "route": route_query(state["query"])}


def choose_after_guard(state: AgentState) -> str:
    return "continue" if state.get("allowed") else "refuse"


def route_node(state: AgentState) -> AgentState:
    return {"route": route_query(state["query"])}


def choose_route(state: AgentState) -> str:
    return {"leave": "employee_data", "ticket": "ticket", "policy": "policy_search"}[state["route"]]


async def employee_data_node(state: AgentState) -> AgentState:
    result = await call_mcp_tool("get_my_leave_balance", {"employee_id": state["employee_id"]})
    return {"tool_result": result, "sources": [{"id": 1, "citation": "Live employee leave balance via MCP/PostgreSQL", "source": "employee_database"}]}


async def ticket_node(state: AgentState) -> AgentState:
    query = state["query"].strip()
    title = query[:100]
    category = "HR" if any(term in query.casefold() for term in ("payroll", "reimbursement", "leave", "hr")) else "IT"
    result = await call_mcp_tool("create_ticket", {
        "employee_id": state["employee_id"],
        "title": title,
        "description": query,
        "category": category,
    })
    return {"tool_result": result, "sources": [{"id": 1, "citation": "Mock helpdesk ticket tool via MCP/PostgreSQL", "source": "support_tickets"}]}


async def policy_search_node(state: AgentState) -> AgentState:
    context, sources = await asyncio.to_thread(retrieve_policy, state["query"])
    return {"context": context, "sources": sources}


async def generate_node(state: AgentState) -> AgentState:
    route = state.get("route", "policy")
    if route == "policy" and not state.get("context"):
        return {"answer": "I couldn't find a relevant HR or IT policy passage for that question. Please contact HR/IT for clarification."}

    if route == "leave":
        # Use deterministic formatting for database facts: the LLM must not calculate
        # or invent an employee's leave balance.
        result = state.get("tool_result", {})
        if not result.get("ok"):
            return {"answer": result.get("message", "I couldn't retrieve the leave balance for this demo account.")}
        data = result.get("data", {})
        annual = data.get("annual_leave_remaining")
        sick = data.get("sick_leave_remaining")
        if annual is None or sick is None:
            return {"answer": "The employee database returned an incomplete leave record. Please contact HR."}
        return {
            "answer": (
                f"For your signed-in demo account ({data.get('employee_id', 'your account')}), "
                f"you have **{annual} annual leave days** and **{sick} sick leave days** remaining. "
                "These are demo database balances; this does not approve a leave request."
            )
        }
    elif route == "ticket":
        # Never ask an LLM to repeat or invent ticket IDs/statuses.
        result = state.get("tool_result", {})
        if not result.get("ok"):
            return {"answer": result.get("message", "I couldn't create the demo ticket. Please try again.")}
        return {
            "answer": (
                f"Your demo {result.get('category', 'IT')} helpdesk ticket **{result.get('ticket_id', 'created')}** "
                f"has been created with status **{result.get('status', 'OPEN')}**. "
                "This is a mock ticket stored in the demo PostgreSQL database; it is not sent to a live service desk."
            )
        }
    else:
        system = (
            "You are a company HR/IT policy assistant. Answer only using the retrieved source passages. "
            "If the sources do not contain the answer, say so. Never invent policy details or approve leave, WFH, "
            "reimbursements, exceptions, or access. Cite source labels exactly in square brackets, e.g. [HR Handbook — Leave Policy]."
        )
        evidence = state.get("context", "")

    prompt = f"USER QUESTION:\n{state['query']}\n\nAUTHORITATIVE EVIDENCE:\n{evidence}\n\nWrite a concise, helpful answer."
    answer = await asyncio.to_thread(complete, system, prompt, temperature=0.1)
    answer = answer or "I couldn't generate a reliable answer from the available information."
    if route == "policy":
        citations = [item.get("citation", "") for item in state.get("sources", []) if item.get("citation")]
        if citations:
            citation_line = "Sources: " + "; ".join(f"[{citation}]" for citation in citations)
            # The retrieved source list, not model-generated source names, is authoritative.
            if citation_line not in answer:
                answer = f"{answer.rstrip()}\n\n{citation_line}"
    return {"answer": answer}


def refusal_node(state: AgentState) -> AgentState:
    return {"answer": state.get("refusal_reason") or REFUSAL, "sources": []}


def output_guard_node(state: AgentState) -> AgentState:
    answer = redact_pii(state.get("answer", REFUSAL))
    result = guard_output(answer)
    if not result.allowed:
        answer = REFUSAL
    return {"answer": answer}


def build_graph():
    workflow = StateGraph(AgentState)
    workflow.add_node("input_guard", input_guard_node)
    workflow.add_node("router", route_node)
    workflow.add_node("employee_data", employee_data_node)
    workflow.add_node("ticket", ticket_node)
    workflow.add_node("policy_search", policy_search_node)
    workflow.add_node("generate", generate_node)
    workflow.add_node("refuse", refusal_node)
    workflow.add_node("output_guard", output_guard_node)

    workflow.add_edge(START, "input_guard")
    workflow.add_conditional_edges("input_guard", choose_after_guard, {"continue": "router", "refuse": "refuse"})
    workflow.add_conditional_edges("router", choose_route, {
        "employee_data": "employee_data", "ticket": "ticket", "policy_search": "policy_search"
    })
    workflow.add_edge("employee_data", "generate")
    workflow.add_edge("ticket", "generate")
    workflow.add_edge("policy_search", "generate")
    workflow.add_edge("generate", "output_guard")
    workflow.add_edge("refuse", "output_guard")
    workflow.add_edge("output_guard", END)
    return workflow.compile()


_graph = None


def get_graph():
    global _graph
    if _graph is None:
        _graph = build_graph()
    return _graph


async def ask_agent(query: str, employee_id: str) -> dict:
    result = await get_graph().ainvoke({"query": query, "employee_id": employee_id, "sources": []})
    return {"answer": result.get("answer", REFUSAL), "sources": result.get("sources", []), "route": result.get("route", "refused")}
