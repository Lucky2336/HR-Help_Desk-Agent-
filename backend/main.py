"""FastAPI application for the HR/IT policy agent."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

import jwt
import psycopg
from psycopg.rows import dict_row
from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from backend import config
from backend.agent.graph import ask_agent

app = FastAPI(
    title=config.APP_NAME,
    description="HR/IT policy assistant with RAG, LangGraph, MCP, PostgreSQL and voice-enabled React UI.",
    version="1.0.0",
)
origins = [item.strip() for item in __import__("os").getenv("FRONTEND_ORIGINS", "http://localhost:5173,http://localhost:4173").split(",") if item.strip()]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)

bearer = HTTPBearer(auto_error=False)


class DemoLoginRequest(BaseModel):
    employee_id: str = Field(min_length=4, max_length=12, pattern=r"^E\d{3,6}$")
    access_code: str = Field(min_length=1, max_length=100)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=3000)


def db_connection():
    if not config.DATABASE_URL:
        raise HTTPException(status_code=503, detail="DATABASE_URL is not configured.")
    return psycopg.connect(config.DATABASE_URL, row_factory=dict_row, connect_timeout=10)


def create_access_token(employee_id: str) -> str:
    if len(config.JWT_SECRET) < 32 or "replace_with" in config.JWT_SECRET:
        raise HTTPException(status_code=503, detail="Set JWT_SECRET to a random value of at least 32 characters in .env.")
    now = datetime.now(timezone.utc)
    payload = {
        "sub": employee_id,
        "iat": now,
        "exp": now + timedelta(minutes=config.JWT_EXPIRE_MINUTES),
        "iss": "hr-it-agent-demo",
    }
    return jwt.encode(payload, config.JWT_SECRET, algorithm=config.JWT_ALGORITHM)


async def current_employee(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> str:
    if len(config.JWT_SECRET) < 32 or "replace_with" in config.JWT_SECRET:
        raise HTTPException(status_code=503, detail="JWT_SECRET is not configured securely.")
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sign in to a demo employee account.")
    try:
        claims = jwt.decode(credentials.credentials, config.JWT_SECRET, algorithms=[config.JWT_ALGORITHM], issuer="hr-it-agent-demo")
        employee_id = str(claims.get("sub", "")).upper()
        if not employee_id:
            raise jwt.InvalidTokenError("Missing subject")
        return employee_id
    except jwt.PyJWTError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired or invalid. Please sign in again.")


@app.get("/api/health")
def health():
    return {"ok": True, "service": config.APP_NAME, "environment": config.ENVIRONMENT}


@app.get("/api/demo/employees")
def list_demo_employees():
    """List fictional demo identities only; no private employee fields are returned."""
    try:
        with db_connection() as conn:
            rows = conn.execute(
                "SELECT employee_id, display_name, department, job_title FROM employees ORDER BY employee_id"
            ).fetchall()
        return {"employees": [dict(row) for row in rows]}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Could not load demo employees: {type(exc).__name__}")


@app.post("/api/demo/login")
def demo_login(body: DemoLoginRequest):
    """Demo-only sign-in. Replace with Supabase Auth/SSO before production use."""
    try:
        with db_connection() as conn:
            employee = conn.execute(
                """SELECT employee_id, display_name, department, job_title
                   FROM employees
                   WHERE employee_id = %s AND demo_passcode_hash = crypt(%s, demo_passcode_hash)""",
                (body.employee_id.upper(), body.access_code),
            ).fetchone()
        if not employee:
            raise HTTPException(status_code=401, detail="Invalid employee ID or demo passcode.")
        return {"access_token": create_access_token(employee["employee_id"]), "token_type": "bearer", "employee": dict(employee)}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Sign-in unavailable: {type(exc).__name__}")


@app.get("/api/me")
def me(employee_id: str = Depends(current_employee)):
    try:
        with db_connection() as conn:
            employee = conn.execute(
                "SELECT employee_id, display_name, department, job_title FROM employees WHERE employee_id = %s",
                (employee_id,),
            ).fetchone()
        if not employee:
            raise HTTPException(status_code=404, detail="Employee account no longer exists.")
        return {"employee": dict(employee)}
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=503, detail=f"Could not load profile: {type(exc).__name__}")


@app.post("/api/chat")
async def chat(body: ChatRequest, employee_id: str = Depends(current_employee)):
    try:
        result = await ask_agent(body.message, employee_id)
        return result
    except Exception as exc:
        # Avoid returning provider URLs, SQL, prompts, or secrets to end users.
        raise HTTPException(status_code=502, detail=f"The assistant could not complete this request ({type(exc).__name__}). Check provider and MCP configuration.")
