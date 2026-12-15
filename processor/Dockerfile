# Backend image. Build context: processor/ (see the root Makefile: make build).
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

# source, routing/recipient JSON, email template and boundary GeoJSON
COPY src ./src

RUN useradd --system --no-create-home app
USER app

# Container defaults; runtime environment variables override them.
# SMTP settings have no image defaults: SMTP_MODE=smtp needs SMTP_HOST.
ENV APP_HOST=0.0.0.0 \
    APP_PORT=8000

EXPOSE 8000

CMD ["python", "-m", "src"]
