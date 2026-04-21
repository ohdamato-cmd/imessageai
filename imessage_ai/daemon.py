from __future__ import annotations

import logging
import time
from pathlib import Path

from .config import Config
from .db import fetch_new_messages, latest_rowid
from .llm import LLMError, chat
from .sender import SendError, send_imessage
from .state import State, load_state, save_state

log = logging.getLogger("imessage_ai")


def run(cfg: Config, *, dry_run: bool = False, once: bool = False) -> None:
    state_path = Path(cfg.state_path).expanduser()
    state = load_state(state_path)

    if state.last_rowid == 0:
        # First run: start from the current tip so we don't reply to backlog.
        state.last_rowid = latest_rowid()
        save_state(state_path, state)
        log.info("starting fresh; baseline rowid=%d", state.last_rowid)

    allowed = {s.lower() for s in cfg.allowed_senders}
    log.info("watching for messages from %d allowed sender(s)", len(allowed))

    while True:
        try:
            _tick(cfg, state, state_path, allowed, dry_run=dry_run)
        except Exception:
            log.exception("tick failed; continuing")
        if once:
            return
        time.sleep(cfg.poll_interval)


def _tick(
    cfg: Config,
    state: State,
    state_path: Path,
    allowed: set[str],
    *,
    dry_run: bool,
) -> None:
    messages = fetch_new_messages(state.last_rowid)
    if not messages:
        return

    dirty = False
    for msg in messages:
        # Always advance the cursor, even for ignored messages, so we don't
        # re-scan them on the next tick.
        state.last_rowid = max(state.last_rowid, msg.rowid)
        dirty = True

        sender_key = msg.sender.lower()
        if sender_key not in allowed:
            log.debug("ignoring message from non-allowed sender %s", msg.sender)
            continue
        if msg.is_group and not cfg.reply_to_groups:
            log.debug("ignoring group message from %s", msg.sender)
            continue

        text = msg.text.strip()
        if cfg.trigger_prefix:
            if not text.startswith(cfg.trigger_prefix):
                continue
            text = text[len(cfg.trigger_prefix):].strip()
        if not text:
            continue

        log.info("chat <- %s: %s", msg.sender, text)

        history = state.history.setdefault(sender_key, [])
        history.append({"role": "user", "content": text})
        # Keep the last N turns (user + assistant combined).
        if len(history) > cfg.history_limit:
            del history[: len(history) - cfg.history_limit]

        convo = [{"role": "system", "content": cfg.system_prompt}] + history
        try:
            reply = chat(cfg.ollama_url, cfg.model, convo)
        except LLMError as e:
            log.error("LLM error for %s: %s", msg.sender, e)
            # Drop the unanswered user turn so the next message isn't confused.
            history.pop()
            continue

        history.append({"role": "assistant", "content": reply})
        if len(history) > cfg.history_limit:
            del history[: len(history) - cfg.history_limit]

        log.info("chat -> %s: %s", msg.sender, reply)
        if dry_run:
            continue
        try:
            send_imessage(msg.sender, reply)
        except SendError as e:
            log.error("failed to send to %s: %s", msg.sender, e)

    if dirty:
        save_state(state_path, state)
