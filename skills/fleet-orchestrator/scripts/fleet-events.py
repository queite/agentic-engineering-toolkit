#!/usr/bin/env python3
"""Fleet events since the last status, on demand.

Runs the radar in delta mode (which also drains the event queue written by
post-event.py) and prints the result. It never opens a session or sends a message:
it is what the orchestrator runs when the user asks for a status.

Usage:
    fleet-events.py
"""

import importlib.util
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("fleet_radar", os.path.join(HERE, "fleet-radar.py"))
radar = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(radar)


def main() -> int:
    events = [line.replace("\n", " ") for line in radar.compute_delta()]
    if not events:
        print("Nothing new since the last status.")
        return 0
    print(f"{len(events)} event(s) since the last status:")
    for e in events:
        print(f" {e}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
