FROM python:3.12-slim AS builder
WORKDIR /build
COPY pyproject.toml .
COPY app ./app
RUN --mount=type=cache,target=/root/.cache/pip pip install --prefix=/install .

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PATH=/home/arcwell/.local/bin:$PATH
RUN useradd --create-home --uid 10001 arcwell
WORKDIR /app
COPY --from=builder /install /usr/local
COPY --chown=arcwell:arcwell . .
RUN mkdir -p storage/documents && chown -R arcwell:arcwell storage
USER arcwell
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
