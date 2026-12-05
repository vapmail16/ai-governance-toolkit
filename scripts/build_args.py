"""Read image labels from the registry version (Chapter 8, build_args.py).

Usage:
    docker build $(python scripts/build_args.py credit_default_classifier) \\
        -t credit-model:governed .
"""

import sys

REQUIRED = {"RISK_TIER": "governance.risk_tier",
            "OWNER": "governance.owner"}


def build_args(client, name, alias="production"):
    """Return docker --build-arg flags for the version behind an alias."""
    mv = client.get_model_version_by_alias(name, alias)
    missing = [tag for tag in REQUIRED.values() if tag not in mv.tags]
    if missing:
        raise SystemExit(f"refusing to build: {name} v{mv.version} "
                         f"has no {', '.join(missing)}")
    values = {"MODEL_ID": name, "MODEL_VERSION": mv.version}
    values.update({arg: mv.tags[tag] for arg, tag in REQUIRED.items()})
    return [f"--build-arg {k}={v}" for k, v in values.items()]


if __name__ == "__main__":
    from mlflow import MlflowClient
    print(" ".join(build_args(MlflowClient(), sys.argv[1])))
