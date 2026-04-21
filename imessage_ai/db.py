from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

DB_PATH = Path.home() / "Library" / "Messages" / "chat.db"


@dataclass
class IncomingMessage:
    rowid: int
    sender: str
    text: str
    is_group: bool


def _connect() -> sqlite3.Connection:
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"{DB_PATH} not found. This tool must run on the Mac that "
            "receives the iMessages."
        )
    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True, timeout=5.0)
    conn.row_factory = sqlite3.Row
    return conn


def latest_rowid() -> int:
    with _connect() as conn:
        row = conn.execute("SELECT COALESCE(MAX(ROWID), 0) FROM message").fetchone()
        return int(row[0])


def fetch_new_messages(last_rowid: int) -> list[IncomingMessage]:
    """Return new inbound (not from_me) messages with ROWID > last_rowid."""
    query = """
        SELECT
            m.ROWID                AS rowid,
            m.text                 AS text,
            m.attributedBody       AS attributed_body,
            h.id                   AS sender,
            (SELECT COUNT(*) FROM chat_handle_join chj
               WHERE chj.chat_id = cmj.chat_id) AS handle_count
        FROM message m
        JOIN handle h ON m.handle_id = h.ROWID
        JOIN chat_message_join cmj ON cmj.message_id = m.ROWID
        WHERE m.ROWID > ?
          AND m.is_from_me = 0
        ORDER BY m.ROWID ASC
    """
    out: list[IncomingMessage] = []
    with _connect() as conn:
        for row in conn.execute(query, (last_rowid,)):
            text = row["text"]
            if not text and row["attributed_body"]:
                text = _decode_attributed_body(row["attributed_body"])
            if not text:
                continue
            out.append(
                IncomingMessage(
                    rowid=int(row["rowid"]),
                    sender=str(row["sender"]),
                    text=text,
                    is_group=int(row["handle_count"] or 1) > 1,
                )
            )
    return out


def _decode_attributed_body(blob: bytes) -> str | None:
    """Best-effort extraction of the text from an NSAttributedString blob.

    Messages.app on Ventura+ stores message text as an NSKeyedArchiver
    typedstream in the attributedBody column instead of (or in addition to)
    the text column. A full typedstream decoder is overkill; we scan for the
    NSString marker and read the following length-prefixed UTF-8 string.
    """
    marker = b"NSString"
    i = blob.find(marker)
    if i < 0:
        return None
    # Scan forward for the 0x01 0x2b length-prefix preamble that precedes the
    # UTF-8 payload. Short strings (<128 bytes) use a single length byte;
    # longer strings use 0x81 + 2-byte little-endian length.
    j = i + len(marker)
    end = len(blob)
    while j < end - 3:
        if blob[j] == 0x01 and blob[j + 1] == 0x2B:
            lb = blob[j + 2]
            if lb < 0x80:
                start = j + 3
                chunk = blob[start : start + lb]
                try:
                    return chunk.decode("utf-8")
                except UnicodeDecodeError:
                    return None
            if lb == 0x81 and j + 4 < end:
                length = int.from_bytes(blob[j + 3 : j + 5], "little")
                start = j + 5
                chunk = blob[start : start + length]
                try:
                    return chunk.decode("utf-8")
                except UnicodeDecodeError:
                    return None
            return None
        j += 1
    return None
