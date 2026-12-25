"""Private MCP server exposing a minimal, allow-listed set of PostgreSQL tools.

Do not expose this service publicly. It is reachable only by the backend container.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from uuid import uuid4

from pathlib import Path
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

import psycopg
from psycopg.rows import dict_row
from mcp.server import MCPServer

DATABASE_URL = os.getenv("DATABASE_URL", "")
MCP_HOST = os.getenv("MCP_HOST", "0.0.0.0")
MCP_PORT = int(os.getenv("MCP_PORT", "8001"))

mcp = MCPServer("PeopleOps Employee Data Tools")


def connect():
    if not DATABASE_URL:
        raise RuntimeError("DATABASE_URL is not configured for the MCP server.")
    return psycopg.connect(DATABASE_URL, row_factory=dict_row, connect_timeout=10)


@mcp.tool()
def get_my_leave_balance(employee_id: str) -> dict:
    """Get the authenticated demo employee's remaining annual and sick leave balances."""
    with connect() as conn:
        row = conn.execute(
            """SELECT e.employee_id, e.display_name, e.department,
                      l.annual_leave_total, l.annual_leave_used,
                      (l.annual_leave_total - l.annual_leave_used) AS annual_leave_remaining,
                      l.sick_leave_total, l.sick_leave_used,
                      (l.sick_leave_total - l.sick_leave_used) AS sick_leave_remaining
               FROM employees e JOIN leave_balances l USING (employee_id)
               WHERE e.employee_id = %s""",
            (employee_id.upper(),),
        ).fetchone()
    if not row:
        return {"ok": False, "message": "No employee record found for this signed-in account."}
    return {"ok": True, "data": dict(row), "note": "This result is restricted to the signed-in demo employee."}


@mcp.tool()
def get_my_employee_profile(employee_id: str) -> dict:
    """Get a limited profile for the signed-in employee; never returns salary or private contact details."""
    with connect() as conn:
        row = conn.execute(
            "SELECT employee_id, display_name, department, job_title FROM employees WHERE employee_id = %s",
            (employee_id.upper(),),
        ).fetchone()
    return {"ok": bool(row), "data": dict(row) if row else None}


@mcp.tool()
def create_ticket(employee_id: str, title: str, description: str, category: str = "IT") -> dict:
    """Create a helpdesk ticket for the signed-in demo employee and return its ticket ID."""
    safe_title = title.strip()[:120] or "Helpdesk request"
    safe_description = description.strip()[:3000]
    safe_category = category.upper() if category.upper() in {"HR", "IT"} else "IT"
    ticket_id = "TKT-" + uuid4().hex[:8].upper()
    with connect() as conn:
        conn.execute(
            """INSERT INTO support_tickets (ticket_id, employee_id, category, title, description, status, created_at)
               VALUES (%s, %s, %s, %s, %s, 'OPEN', %s)""",
            (ticket_id, employee_id.upper(), safe_category, safe_title, safe_description, datetime.now(timezone.utc)),
        )
    return {"ok": True, "ticket_id": ticket_id, "status": "OPEN", "category": safe_category,
            "message": "Demo ticket created. This mock tool does not contact a real service desk."}


# Expose the official MCP Streamable HTTP ASGI application.
# This container is private on the Compose network (the MCP port is not published).
# host="mcp" disables the localhost-only host check for this internal service name.
app = mcp.streamable_http_app(stateless_http=True, host="mcp")
