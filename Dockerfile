FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    LIB_DB_PATH=/data/db/library.db \
    LIB_BOOKS_DIR=/data/books

WORKDIR /app

# Copy pyproject.toml and create minimal stubs so setuptools can resolve dependencies
# without busting the Docker layer cache when application code changes
COPY pyproject.toml .
RUN mkdir -p lib && touch app.py import_inpx.py lib/__init__.py && \
    pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir . && \
    rm -rf app.py import_inpx.py lib

# Copy actual application code, templates, and local static assets
COPY app.py import_inpx.py ./
COPY lib ./lib
COPY templates ./templates
COPY static ./static

RUN mkdir -p /data /books && \
    useradd -m -u 1000 appuser && \
    chown -R appuser:appuser /app /data

USER appuser

EXPOSE 8000

CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]
