FROM python:3.12.11-slim-bookworm AS builder
WORKDIR /build
COPY requirements.txt .
RUN python -m venv /opt/venv && /opt/venv/bin/pip install --no-cache-dir -r requirements.txt

FROM python:3.12.11-slim-bookworm AS base
ENV PATH="/opt/venv/bin:$PATH" PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY --from=builder /opt/venv /opt/venv
RUN useradd --uid 10001 --create-home booking

FROM base AS calendar
COPY stub_calendar/ stub_calendar/
USER booking
CMD ["python", "-m", "uvicorn", "stub_calendar.main:app", "--host", "0.0.0.0", "--port", "9000"]

FROM base AS source
COPY app/ app/
COPY migrations/ migrations/
COPY alembic.ini entrypoint.sh ./
ENTRYPOINT ["sh", "/app/entrypoint.sh"]

FROM source AS tests
COPY requirements-starter.txt pytest.ini ./
RUN pip install --no-cache-dir -r requirements-starter.txt
COPY tests/ tests/
USER booking
CMD ["python", "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests"]

FROM source AS api
USER booking
CMD ["sh", "-ec", "python -m alembic upgrade head && exec python -m uvicorn app.main:app --host 0.0.0.0 --port 8000"]
