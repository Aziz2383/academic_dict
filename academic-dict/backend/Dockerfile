# Development image. A separate hardened production image comes before deployment.
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

COPY --from=ghcr.io/astral-sh/uv:0.11.32 /uv /usr/local/bin/uv

# Corporate root certificate (PEM, *.crt) from backend/certs/ is trusted here.
# TLS verification is never disabled.
COPY certs/ /usr/local/share/ca-certificates/extra/
RUN update-ca-certificates
ENV UV_SYSTEM_CERTS=1 \
    SSL_CERT_FILE=/etc/ssl/certs/ca-certificates.crt \
    REQUESTS_CA_BUNDLE=/etc/ssl/certs/ca-certificates.crt
WORKDIR /app
COPY pyproject.toml uv.lock ./
# --frozen: install exactly what uv.lock pins, fail if the lock is out of date.
RUN uv sync --frozen --no-install-project

RUN useradd --create-home appuser
USER appuser

COPY --chown=appuser . .

EXPOSE 8000
