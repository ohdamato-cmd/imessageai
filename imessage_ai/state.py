from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class State:
    last_rowid: int = 0
    history: dict[str, list[dict]] = field(default_factory=dict)


def load_state(path: Path) -> State:
    if not path.exists():
        return State()
    try:
        data = json.loads(path.read_text())
    except json.JSONDecodeError:
        return State()
    return State(
        last_rowid=int(data.get("last_rowid", 0)),
        history={k: list(v) for k, v in data.get("history", {}).items()},
    )


def save_state(path: Path, state: State) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(
        json.dumps({"last_rowid": state.last_rowid, "history": state.history})
    )
    tmp.replace(path)
