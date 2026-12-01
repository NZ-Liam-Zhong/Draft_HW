# SPDX-License-Identifier: Apache-2.0
"""Durable human directions for a live twin, kept beside its other readings."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

MAX_TEXT = 2000
STATES = {"working", "done", "blocked"}


class FeedbackLog:
    def __init__(self, run_dir: Path | str) -> None:
        self.path = Path(run_dir) / "feedback.jsonl"
        self.items: dict[int, dict] = {}
        self.serial = 0
        if self.path.exists():
            for line in self.path.read_text().splitlines():
                try:
                    event = json.loads(line)
                    serial = int(event["id"])
                    if event["kind"] == "request":
                        self.items[serial] = dict(event, state="queued", response="")
                        self.serial = max(self.serial, serial)
                    elif event["kind"] == "update" and serial in self.items:
                        self.items[serial].update(state=event["state"], response=event["response"])
                except (ValueError, KeyError, TypeError):
                    continue  # an interrupted final write must not hide earlier requests

    def _append(self, event: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as stream:
            stream.write(json.dumps(event, ensure_ascii=False) + "\n")
            stream.flush()
            os.fsync(stream.fileno())

    def submit(self, text: str, *, source: str = "viewer", scene_id: str = "") -> dict:
        text = text.strip()
        if not text or len(text) > MAX_TEXT:
            raise ValueError(f"direction must have 1 to {MAX_TEXT} characters")
        serial = self.serial + 1
        event = {
            "kind": "request",
            "id": serial,
            "at": time.time(),
            "source": source,
            "scene_id": scene_id,
            "text": text,
        }
        self._append(event)
        self.serial = serial
        item = dict(event, state="queued", response="")
        self.items[serial] = item
        return item.copy()

    def update(self, serial: int, state: str, response: str = "") -> dict:
        if serial not in self.items:
            raise ValueError(f"no direction #{serial}")
        if state not in STATES:
            raise ValueError(f"state must be one of {', '.join(sorted(STATES))}")
        if len(response) > MAX_TEXT:
            raise ValueError(f"response must be at most {MAX_TEXT} characters")
        event = {"kind": "update", "id": serial, "at": time.time(), "state": state, "response": response.strip()}
        self._append(event)
        self.items[serial].update(state=state, response=response.strip())
        return self.items[serial].copy()

    def list(self, after: int = 0) -> list[dict]:
        return [item.copy() for serial, item in sorted(self.items.items()) if serial > after]

    def claim(self, serial: int) -> dict:
        """Called on the page's single simulation thread: only one editor at a time."""
        if serial not in self.items or self.items[serial]["state"] != "queued":
            raise ValueError("direction is no longer queued")
        if any(item["state"] == "working" for item in self.items.values()):
            raise ValueError("another direction is already being worked on")
        return self.update(serial, "working", "The editing agent is working on this scene.")
