"""Structured prediction logging with trace linkage (Chapter 6)."""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Iterable, Optional, Set


@dataclass
class PredictionLogEntry:
    trace_id: str
    model_id: str
    model_version: str
    prediction: float
    confidence: float
    features: Dict[str, Any]
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class GovernedLogger:
    """Append-only JSONL logger with field redaction for governed predictions."""

    def __init__(
        self,
        path: Path,
        *,
        redact_fields: Optional[Set[str]] = None,
        hash_fields: Optional[Set[str]] = None,
    ) -> None:
        self.path = path
        self.redact_fields = redact_fields or set()
        self.hash_fields = hash_fields or set()

    def write(self, entry: PredictionLogEntry) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(asdict(entry), ensure_ascii=False) + "\n")

    def sanitize_features(self, features: Dict[str, Any]) -> Dict[str, Any]:
        out: Dict[str, Any] = {}
        for key, value in features.items():
            if key in self.redact_fields:
                out[key] = "[REDACTED]"
            elif key in self.hash_fields:
                digest = hashlib.sha256(str(value).encode()).hexdigest()[:12]
                out[key] = f"hash:{digest}"
            else:
                out[key] = value
        return out


def log_prediction(
    logger: GovernedLogger,
    *,
    trace_id: str,
    model_id: str,
    model_version: str,
    features: Dict[str, Any],
    prediction: float,
    confidence: float,
) -> PredictionLogEntry:
    """Record one governed prediction with trace identifier for investigations."""
    entry = PredictionLogEntry(
        trace_id=trace_id,
        model_id=model_id,
        model_version=model_version,
        prediction=float(prediction),
        confidence=float(confidence),
        features=logger.sanitize_features(features),
    )
    logger.write(entry)
    return entry


def read_prediction_logs(path: Path, *, limit: Optional[int] = None) -> list[PredictionLogEntry]:
    if not path.is_file():
        return []
    entries: list[PredictionLogEntry] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        raw = json.loads(line)
        entries.append(PredictionLogEntry(**raw))
        if limit is not None and len(entries) >= limit:
            break
    return entries
