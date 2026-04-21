from __future__ import annotations

import json
import urllib.error
import urllib.request


class LLMError(RuntimeError):
    pass


def chat(base_url: str, model: str, messages: list[dict], timeout: float = 180.0) -> str:
    """Call the Ollama /api/chat endpoint and return the assistant content."""
    url = f"{base_url.rstrip('/')}/api/chat"
    payload = json.dumps(
        {"model": model, "messages": messages, "stream": False}
    ).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read()
    except urllib.error.URLError as e:
        raise LLMError(f"cannot reach Ollama at {url}: {e}") from e

    try:
        data = json.loads(body)
    except json.JSONDecodeError as e:
        raise LLMError(f"invalid JSON from Ollama: {e}") from e

    message = data.get("message") or {}
    content = message.get("content")
    if not isinstance(content, str) or not content.strip():
        raise LLMError(f"empty reply from model: {data!r}")
    return content.strip()
