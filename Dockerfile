# CloseAgent API container.
# Build:  docker build -t closeagent .
# Run:    docker run -p 8000:8000 -e OPENAI_API_KEY=... \
#           -v "$PWD/data:/app/data" closeagent
# The data volume carries the DuckDB marts and SOP index (generated
# artifacts, not committed). In production this image runs on the
# company platform (Azure Container Apps) with secrets in the vault.
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY src/ src/
COPY evals/ evals/
COPY docs/sops/ docs/sops/

ENV PYTHONPATH=/app/src
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s \
  CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

CMD ["uvicorn", "closeagent.api:app", "--host", "0.0.0.0", "--port", "8000"]
