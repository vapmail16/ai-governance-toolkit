"""Persist human review records for audit and metrics (Chapter 5)."""

from __future__ import annotations

import json
from dataclasses import asdict
from pathlib import Path
from typing import List

from governance.ethics.review import ReviewRecord


class ReviewStore:
    """Append-only JSONL store for ReviewRecord entries."""

    def __init__(self, path: Path) -> None:
        self.path = path

    def append(self, record: ReviewRecord) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(asdict(record), ensure_ascii=False) + "\n")

    def list_records(self) -> List[ReviewRecord]:
        if not self.path.is_file():
            return []
        records: List[ReviewRecord] = []
        for line in self.path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            raw = json.loads(line)
            records.append(ReviewRecord(**raw))
        return records
