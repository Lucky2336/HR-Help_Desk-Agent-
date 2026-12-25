"""Backend-side MCP v2 client. Only the API backend should call the private MCP service."""
from __future__ import annotations

from mcp import Client
from backend import config


async def call_mcp_tool(name: str, arguments: dict) -> dict:
    async with Client(config.MCP_SERVER_URL) as client:
        result = await client.call_tool(name, arguments)
        if getattr(result, "is_error", False):
            raise RuntimeError(f"MCP tool '{name}' returned an error.")
        structured = getattr(result, "structured_content", None)
        if structured:
            # Some SDK server wrappers return a single {result: ...} envelope.
            if isinstance(structured, dict) and set(structured.keys()) == {"result"}:
                return structured["result"]
            return structured
        text_blocks = [block.text for block in (result.content or []) if hasattr(block, "text")]
        if not text_blocks:
            return {"ok": False, "message": "MCP tool returned no content."}
        import json
        try:
            return json.loads("\n".join(text_blocks))
        except json.JSONDecodeError:
            return {"ok": True, "message": "\n".join(text_blocks)}
