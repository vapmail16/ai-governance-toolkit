"""
AI Governance Toolkit - Core Package

This package provides the foundational governance infrastructure for AI systems,
including metadata schemas, registries, risk engines, and compliance tools.
"""

from .schema import GovernanceMetadata, RiskTier, ApprovalStatus
from .fairness import run_fairness_analysis, run_disparate_impact_analysis
from .fairness_gate import evaluate_fairness_gate
from .explainability import explain_prediction, generate_adverse_action_notice
from .platforms import (
    configure_watsonx_fairness_monitor,
    run_clarify_pre_training_bias,
    retrieve_azure_rai_scorecard,
)

__version__ = "0.1.0"

__all__ = [
    "GovernanceMetadata",
    "RiskTier",
    "ApprovalStatus",
    "run_fairness_analysis",
    "run_disparate_impact_analysis",
    "evaluate_fairness_gate",
    "explain_prediction",
    "generate_adverse_action_notice",
    "configure_watsonx_fairness_monitor",
    "run_clarify_pre_training_bias",
    "retrieve_azure_rai_scorecard",
]
