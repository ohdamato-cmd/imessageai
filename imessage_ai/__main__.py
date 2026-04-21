from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from .config import load_config
from .daemon import run
from .sender import send_imessage


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="imessage-ai",
        description="Chat with a local LLM over iMessage.",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("config.toml"),
        help="Path to config.toml (default: ./config.toml)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Generate replies but do not send them via Messages.app.",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="Run a single poll cycle and exit (useful for testing).",
    )
    parser.add_argument(
        "--send",
        nargs=2,
        metavar=("RECIPIENT", "BODY"),
        help="Send a one-off iMessage and exit. Useful for verifying Automation "
             "permissions are granted.",
    )
    parser.add_argument(
        "-v", "--verbose",
        action="store_true",
        help="Enable debug logging.",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    if args.send:
        recipient, body = args.send
        send_imessage(recipient, body)
        print(f"sent to {recipient}")
        return 0

    if not args.config.exists():
        print(
            f"config file not found at {args.config}. "
            "Copy config.example.toml to config.toml and edit it.",
            file=sys.stderr,
        )
        return 2

    cfg = load_config(args.config)
    if not cfg.allowed_senders:
        print(
            "config has no allowed_senders; refusing to run. "
            "Add at least one phone number or iMessage email to the list.",
            file=sys.stderr,
        )
        return 2

    run(cfg, dry_run=args.dry_run, once=args.once)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
