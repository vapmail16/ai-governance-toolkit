"""
AI Governance Toolkit - Core Package

This package provides the foundational governance infrastructure for AI systems,
including metadata schemas, registries, risk engines, and compliance tools.
"""

from .schema import ApprovalStatus, GovernanceMetadata, RiskTier
from .fairness import run_disparate_impact_analysis, run_fairness_analysis
from .fairness_gate import evaluate_fairness_gate
from .explainability import explain_prediction, generate_adverse_action_notice
from .platforms import (
    configure_watsonx_fairness_monitor,
    run_clarify_pre_training_bias,
    retrieve_azure_rai_scorecard,
)
from .risk_engine import CheckResult, RiskCheck, RiskScoringEngine
from .default_checks import build_default_engine
from .ci_gate import evaluate_gate
from .gate_policy import GateLimits, load_gate_policy, resolve_gate_limits
from .risk_reporting import render_html_report, render_markdown_report
from .adapters.resolver import resolve_metadata
from .compliance import (
    ComplianceMapper,
    ComplianceMonitor,
    EUAIActRiskTier,
    assemble_documentation,
    generate_audit_report,
    system_context_from_metadata,
)
from .ethics import (
    EthicalValidator,
    Oversight,
    oversight_metrics,
    oversight_mode,
)
from .workflow import ReviewStore, build_graph, run_decision_once
from .observability import (
    GovernanceMetrics,
    InferenceTraceContext,
    build_metrics_snapshot,
    evaluate_alert_rules,
    load_alert_rules,
    traced_prediction,
)
from .agents import (
    AutonomyLevel,
    LLMBackend,
    MultiAgentGovernor,
    build_governed_graph,
    run_governed_agent,
    validate_run,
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
    "RiskCheck",
    "CheckResult",
    "RiskScoringEngine",
    "build_default_engine",
    "evaluate_gate",
    "GateLimits",
    "load_gate_policy",
    "resolve_gate_limits",
    "render_markdown_report",
    "render_html_report",
    "resolve_metadata",
    "ComplianceMapper",
    "ComplianceMonitor",
    "EUAIActRiskTier",
    "assemble_documentation",
    "generate_audit_report",
    "system_context_from_metadata",
    "EthicalValidator",
    "Oversight",
    "oversight_mode",
    "oversight_metrics",
    "ReviewStore",
    "build_graph",
    "run_decision_once",
    "GovernanceMetrics",
    "InferenceTraceContext",
    "build_metrics_snapshot",
    "evaluate_alert_rules",
    "load_alert_rules",
    "traced_prediction",
    "AutonomyLevel",
    "LLMBackend",
    "MultiAgentGovernor",
    "build_governed_graph",
    "run_governed_agent",
    "validate_run",
]
