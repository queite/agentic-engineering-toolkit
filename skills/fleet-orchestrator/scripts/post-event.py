#!/usr/bin/env python3
"""Queue an event for the orchestrator; it shows up on the next fleet status.

Usage:
    post-event.py <source> "<text>"
"""

import datetime
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "lib"))
from toolkit_config import state_dir  # noqa: E402


def main() -> int:
    if len(sys.argv) != 3 or not sys.argv[2].strip():
        print(__doc__.strip(), file=sys.stderr)
        return 2
    event = {
        "ts": datetime.datetime.now().isoformat(timespec="seconds"),
        "source": sys.argv[1],
        "text": " ".join(sys.argv[2].split()),
    }
    with open(os.path.join(state_dir("fleet"), "events.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(event, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
