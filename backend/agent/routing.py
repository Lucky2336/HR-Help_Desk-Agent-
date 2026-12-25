"""Deterministic route selection for the helpdesk workflow."""
from typing import Literal


def route_query(query: str) -> Literal["leave", "ticket", "policy"]:
    text = query.casefold()
    import re
    is_process_question = bool(re.match(r"\s*(?:how|what|where|when)\b", text))
    explicit_ticket_action = bool(re.search(
        r"\b(create|raise|open|log|submit)\b.{0,35}\b(ticket|issue|request)\b|"
        r"\b(ticket|issue)\b.{0,35}\b(create|raise|open|log)\b",
        text,
    ))
    if explicit_ticket_action and not is_process_question:
        return "ticket"
    if ("leave" in text or "vacation" in text or "sick day" in text) and any(
        word in text for word in ("balance", "remaining", "left", "used", "taken", "how many", "available")
    ):
        return "leave"
    return "policy"
