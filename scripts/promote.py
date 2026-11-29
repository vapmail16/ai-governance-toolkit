"""Governance promotion gate for CI (Chapter 8).

Usage: python scripts/promote.py --model credit_default_classifier --min-score 80 [--version N]
Exits non-zero when the gate blocks, so the deployment steps after it do not run.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from mlflow.tracking import MlflowClient  # noqa: E402

from governance.deployment import build_deployment_risk_engine, promote_model  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--min-score", type=float, default=80)
    parser.add_argument("--version", help="defaults to the latest registered version")
    args = parser.parse_args()
    client = MlflowClient()
    version = args.version or str(max(
        int(v.version) for v in client.search_model_versions(f"name='{args.model}'")))
    ok = promote_model(args.model, version, build_deployment_risk_engine(),
                       args.min_score, client)
    print(f"{'PROMOTED' if ok else 'BLOCKED'} {args.model} v{version}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
