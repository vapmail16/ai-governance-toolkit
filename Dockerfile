FROM python:3.11-slim
RUN useradd --create-home --uid 1001 service
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY governance/ ./governance/
COPY serve.py .
# Label values come from the registry version at build time
# (scripts/build_args.py), so the image never restates them by hand.
ARG MODEL_ID
ARG MODEL_VERSION
ARG RISK_TIER
ARG OWNER
LABEL governance.model_id="${MODEL_ID}" \
      governance.model_version="${MODEL_VERSION}" \
      governance.risk_tier="${RISK_TIER}" \
      governance.owner="${OWNER}"
USER service
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/health')"
CMD ["uvicorn", "serve:app", "--host", "0.0.0.0", "--port", "8080"]
