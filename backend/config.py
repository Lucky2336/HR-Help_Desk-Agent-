"""Centralized environment configuration. Secrets are never committed."""
from __future__ import annotations

import os
from pathlib import Path
from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[1]
load_dotenv(ROOT_DIR / ".env")

APP_NAME = os.getenv("APP_NAME", "PeopleOps HR & IT Assistant")
ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
API_HOST = os.getenv("API_HOST", "0.0.0.0")
API_PORT = int(os.getenv("API_PORT", "8000"))

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
GROQ_GUARD_MODEL = os.getenv("GROQ_GUARD_MODEL", "openai/gpt-oss-safeguard-20b")

JINA_API_KEY = os.getenv("JINA_API_KEY", "")
JINA_EMBEDDING_MODEL = os.getenv("JINA_EMBEDDING_MODEL", "jina-embeddings-v5-text-small")
JINA_EMBEDDING_URL = "https://api.jina.ai/v1/embeddings"

QDRANT_URL = os.getenv("QDRANT_URL", "")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY", "")
QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "hr_it_policy")
QDRANT_TOP_K = int(os.getenv("QDRANT_TOP_K", "5"))
QDRANT_MIN_SCORE = float(os.getenv("QDRANT_MIN_SCORE", "0.30"))

DATABASE_URL = os.getenv("DATABASE_URL", "")
MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8001/mcp")

JWT_SECRET = os.getenv("JWT_SECRET", "")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "480"))

POLICY_DIR = ROOT_DIR / "policies"


def require_runtime_secrets() -> None:
    missing = []
    for key, value in {
        "GROQ_API_KEY": GROQ_API_KEY,
        "JINA_API_KEY": JINA_API_KEY,
        "QDRANT_URL": QDRANT_URL,
        "QDRANT_API_KEY": QDRANT_API_KEY,
        "DATABASE_URL": DATABASE_URL,
        "JWT_SECRET": JWT_SECRET,
    }.items():
        if not value:
            missing.append(key)
    if missing:
        raise RuntimeError("Missing configuration: " + ", ".join(missing) + ". Copy .env.example to .env and fill these values.")
