"""Governed inference service for the credit model (Chapter 8).

Start with:  uvicorn serve:app --host 0.0.0.0 --port 8080
Environment: MLFLOW_TRACKING_URI, MODEL_NAME (default credit_default_classifier).
"""

import os
from typing import List

import mlflow
from fastapi import FastAPI
from mlflow.tracking import MlflowClient
from pydantic import BaseModel

app = FastAPI(title="Governed Credit Model")
MODEL = None
GOVERNANCE: dict = {}


class Prediction(BaseModel):
    features: List[float]


def load_governed_model(client, name):
    """Load the production model and its governance record, or fail closed."""
    version = client.get_model_version_by_alias(name, "production")
    tags = version.tags
    if tags.get("governance.owner", "unassigned") == "unassigned":
        raise RuntimeError("refusing to serve: model has no accountable owner")
    return version, {k: v for k, v in tags.items()
                     if k.startswith("governance.")}


@app.on_event("startup")
def _load() -> None:
    global MODEL, GOVERNANCE, MODEL_VERSION
    name = os.environ.get("MODEL_NAME", "credit_default_classifier")
    version, GOVERNANCE = load_governed_model(MlflowClient(), name)
    MODEL_VERSION = f"{name}:v{version.version}"
    MODEL = mlflow.sklearn.load_model(f"models:/{name}@production")


@app.get("/health")
def health():
    return {"status": "ok", "risk_tier": GOVERNANCE.get("governance.risk_tier")}


@app.post("/predict")
def predict(req: Prediction):
    score = float(MODEL.predict_proba([req.features])[0].max())
    return {"prediction": int(MODEL.predict([req.features])[0]),
            "confidence": score,
            "model_version": MODEL_VERSION,
            "model_owner": GOVERNANCE.get("governance.owner"),
            "risk_tier": GOVERNANCE.get("governance.risk_tier")}
