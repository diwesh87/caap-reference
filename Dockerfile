FROM python:3.11-slim

WORKDIR /app

# Install the package via its poetry-core build backend — no Poetry CLI
# needed at build time, just what's declared in [build-system].
COPY pyproject.toml README.md ./
COPY caap ./caap
RUN pip install --no-cache-dir .

COPY data ./data

RUN mkdir -p /app/data
VOLUME ["/app/data"]

EXPOSE 8000

CMD ["uvicorn", "caap.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
