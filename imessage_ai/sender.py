from __future__ import annotations

import subprocess

_SCRIPT = r"""
on run argv
    set targetBuddy to item 1 of argv
    set targetMessage to item 2 of argv
    tell application "Messages"
        try
            set targetService to 1st service whose service type = iMessage
            set theBuddy to buddy targetBuddy of targetService
            send targetMessage to theBuddy
            return "ok"
        on error errMsg
            try
                send targetMessage to buddy targetBuddy
                return "ok"
            on error errMsg2
                error "iMessage send failed: " & errMsg2
            end try
        end try
    end tell
end run
"""


class SendError(RuntimeError):
    pass


def send_imessage(to: str, body: str) -> None:
    """Send `body` to `to` via Messages.app using AppleScript."""
    if not to or not body:
        raise SendError("recipient and body are both required")
    proc = subprocess.run(
        ["osascript", "-", to, body],
        input=_SCRIPT,
        text=True,
        capture_output=True,
        timeout=30,
    )
    if proc.returncode != 0:
        raise SendError(proc.stderr.strip() or "osascript failed")
