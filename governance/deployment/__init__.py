"""Governed deployment (Chapter 8, Enterprise AI Deployment Strategies)."""

from .ab_test import build_ab_scenario, run_governed_ab_test
from .integration import FEATURE_CONTRACT, check_contract, governed_response
from .readiness import build_readiness_engine, obligations_met, readiness_score
from .registry import (
    build_deployment_risk_engine,
    extract_governance_metadata,
    promote_model,
    register_governed_model,
    rollback,
)
from .signoff import REQUIRED_SIGNOFFS, deployment_signoff

__all__ = [
    "FEATURE_CONTRACT", "REQUIRED_SIGNOFFS", "build_ab_scenario",
    "build_deployment_risk_engine", "build_readiness_engine", "check_contract",
    "deployment_signoff", "extract_governance_metadata", "governed_response",
    "obligations_met", "promote_model", "readiness_score",
    "register_governed_model", "rollback", "run_governed_ab_test",
]
