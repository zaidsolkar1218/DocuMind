FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
ARG INSTALL_AI_DEPS=false
COPY requirements-runtime.txt requirements-runtime.txt
COPY requirements-ai.txt requirements-ai.txt
RUN pip install --upgrade pip && pip install -r requirements-runtime.txt
# Optional ML dependencies are separated because PyTorch can take many minutes
# and pulls a large package tree. Set INSTALL_AI_DEPS=true for full AI runtime.
RUN if [ "$INSTALL_AI_DEPS" = "true" ]; then \
      pip install --index-url https://download.pytorch.org/whl/cpu torch && \
      pip install -r requirements-ai.txt; \
    fi
COPY app app
COPY migrations migrations
COPY alembic.ini alembic.ini
RUN mkdir -p /app/storage /app/.chroma
EXPOSE 8000
CMD ["sh", "-c", "alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port 8000"]
