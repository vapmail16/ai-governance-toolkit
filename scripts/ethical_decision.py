#!/usr/bin/env python3
"""Run Chapter 5 ethical validation and optional HITL workflow."""

from __future__ import annotations

import argparse
import json
import sys
import uuid
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from governance.ethics import (  # noqa: E402
    EthicalValidator,
    assign_reviewer,
    load_ethics_config,
    oversight_mode,
    record_review,
    validator_from_config,
)
from governance.compliance.requirements import EUAIActRiskTier  # noqa: E402
from governance.workflow.graph import build_graph  # noqa: E402
from governance.workflow.review_store import ReviewStore  # noqa: E402


def _load_decision(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def main() -> int:
    parser = argparse.ArgumentParser(description="Ethical decision assessment (Chapter 5)")
    parser.add_argument("--decision-json", required=True, help="Decision payload JSON file")
    parser.add_argument(
        "--ethics-config",
        default="config/ethics.yaml",
        help="Ethics thresholds and reviewer roster YAML",
    )
    parser.add_argument("--risk-tier", default="limited", help="EU AI Act tier for oversight mode")
    parser.add_argument("--evaluate-only", action="store_true", help="Skip LangGraph workflow")
    parser.add_argument(
        "--resume",
        choices=["approve", "override", "reject"],
        help="Resume interrupted HITL workflow with reviewer action",
    )
    parser.add_argument("--thread-id", default=None, help="LangGraph thread id (default: random)")
    parser.add_argument("--review-store", default="data/ch05_reviews.jsonl")
    parser.add_argument("--record-review", action="store_true", help="Append review to JSONL store")
    parser.add_argument("--reviewer", default=None)
    parser.add_argument("--rationale", default="")
    parser.add_argument("--output-json", default="ethical_decision_result.json")
    args = parser.parse_args()

    decision = _load_decision(Path(args.decision_json))
    cfg_path = Path(args.ethics_config)
    ethics_cfg = load_ethics_config(cfg_path)
    validator = validator_from_config(cfg_path)
    evaluation = validator.evaluate(decision)
    oversight = oversight_mode(EUAIActRiskTier(args.risk_tier.lower()), evaluation["verdict"])
    roster = ethics_cfg.get("reviewer_roster", {})
    reviewer = args.reviewer or assign_reviewer(decision, roster)

    result = {
        "evaluation": evaluation,
        "oversight_mode": oversight.value,
        "assigned_reviewer": reviewer,
    }

    if args.evaluate_only:
        Path(args.output_json).write_text(json.dumps(result, indent=2), encoding="utf-8")
        print(json.dumps(result, indent=2))
        return 0

    from langgraph.types import Command

    graph = build_graph()
    thread_id = args.thread_id or str(uuid.uuid4())
    run_cfg = {"configurable": {"thread_id": thread_id}}

    if args.resume:
        final = graph.invoke(Command(resume=args.resume), run_cfg)
    else:
        final = graph.invoke({"request": decision}, run_cfg)

    result["thread_id"] = thread_id
    if isinstance(final, dict):
        result["workflow"] = final
    else:
        snap = graph.get_state(run_cfg)
        result["workflow"] = {"interrupted": True, "next": snap.next, "values": snap.values}

    if args.resume and args.record_review:
        rec = record_review(
            request_id=decision.get("request_id", thread_id),
            score=int(evaluation["score"]),
            verdict=evaluation["verdict"],
            reviewer=reviewer,
            action=args.resume,
            rationale=args.rationale or f"Resumed workflow with {args.resume}",
        )
        ReviewStore(Path(args.review_store)).append(rec)
        result["review_record"] = rec.__dict__

    Path(args.output_json).write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
    print(json.dumps(result, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
