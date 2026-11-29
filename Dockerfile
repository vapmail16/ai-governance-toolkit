FROM python:3.11-slim
RUN useradd --create-home --uid 1001 service
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY governance/ ./governance/
COPY serve.py .
LABEL governance.model_id="credit_default_classifier" \
      governance.risk_tier="high" \
      governance.owner="risk.analytics@bank.example"
USER service
EXPOSE 8080
HEALTHCHECK --interval=30s --timeout=3s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8080/health')"
CMD ["uvicorn", "serve:app", "--host", "0.0.0.0", "--port", "8080"]
