"""Ethical controls and human oversight (Chapter 5)."""

from .criteria import CRITERIA, EthicalCriterion
from .framework import EthicalValidator
from .metrics import oversight_metrics
from .oversight import Oversight, oversight_mode
from .review import ReviewRecord, assign_reviewer, record_review
from .validators import (
    PROHIBITED,
    VALIDATORS,
    check_confidence,
    check_fairness,
    check_no_prohibited_factors,
)
from .config import load_ethics_config, validator_from_config
from .transparency import build_review_packet

__all__ = [
    "CRITERIA",
    "EthicalCriterion",
    "EthicalValidator",
    "Oversight",
    "PROHIBITED",
    "VALIDATORS",
    "ReviewRecord",
    "assign_reviewer",
    "build_review_packet",
    "check_confidence",
    "check_fairness",
    "check_no_prohibited_factors",
    "load_ethics_config",
    "oversight_metrics",
    "oversight_mode",
    "record_review",
    "validator_from_config",
]
