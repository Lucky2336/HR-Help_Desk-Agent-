"""Small wrapper around Groq Chat Completions."""
from __future__ import annotations

from functools import lru_cache
from groq import Groq

from backend import config


@lru_cache(maxsize=1)
def get_groq_client() -> Groq:
    if not config.GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY is not configured.")
    return Groq(api_key=config.GROQ_API_KEY)


def complete(system_prompt: str, user_prompt: str, *, model: str | None = None, temperature: float = 0.1) -> str:
    response = get_groq_client().chat.completions.create(
        model=model or config.GROQ_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        temperature=temperature,
        max_tokens=900,
    )
    return (response.choices[0].message.content or "").strip()
