"""Load ethical validation thresholds from YAML (Chapter 5)."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

import yaml

from .framework import EthicalValidator


def load_ethics_config(path: Optional[Path] = None) -> Dict[str, Any]:
    """Load ethics policy YAML; returns defaults when file is missing."""
    defaults: Dict[str, Any] = {
        "review_threshold": 80,
        "fairness_tolerance": 0.1,
        "confidence_floor": 0.70,
        "reviewer_roster": {
            "credit_scoring": "risk@bank.com",
            "default": "governance@bank.com",
        },
    }
    if path is None:
        path = Path("config/ethics.yaml")
    if not path.is_file():
        return defaults
    raw = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    merged = {**defaults, **raw}
    if "reviewer_roster" in raw:
        merged["reviewer_roster"] = {**defaults["reviewer_roster"], **raw["reviewer_roster"]}
    return merged


def validator_from_config(path: Optional[Path] = None) -> EthicalValidator:
    cfg = load_ethics_config(path)
    return EthicalValidator(
        review_threshold=int(cfg["review_threshold"]),
        fairness_tolerance=float(cfg["fairness_tolerance"]),
        confidence_floor=float(cfg["confidence_floor"]),
    )
