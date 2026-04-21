from __future__ import annotations

import tomllib
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Config:
    allowed_senders: list[str] = field(default_factory=list)
    ollama_url: str = "http://localhost:11434"
    model: str = "llama3.2"
    system_prompt: str = (
        "You are a helpful assistant chatting over iMessage. "
        "Keep replies short and conversational."
    )
    poll_interval: float = 2.0
    history_limit: int = 20
    trigger_prefix: str = ""
    state_path: str = "~/.local/state/imessage-ai/state.json"
    reply_to_groups: bool = False


def load_config(path: Path) -> Config:
    with path.open("rb") as f:
        data = tomllib.load(f)
    allowed = [s.lower() for s in data.get("allowed_senders", [])]
    return Config(
        allowed_senders=allowed,
        ollama_url=data.get("ollama_url", Config.ollama_url),
        model=data.get("model", Config.model),
        system_prompt=data.get("system_prompt", Config.system_prompt),
        poll_interval=float(data.get("poll_interval", Config.poll_interval)),
        history_limit=int(data.get("history_limit", Config.history_limit)),
        trigger_prefix=data.get("trigger_prefix", ""),
        state_path=data.get("state_path", Config.state_path),
        reply_to_groups=bool(data.get("reply_to_groups", False)),
    )
