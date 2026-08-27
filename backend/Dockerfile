FROM python:3.12-slim AS builder
WORKDIR /build
COPY pyproject.toml .
COPY app ./app
RUN pip install --no-cache-dir --prefix=/install .

FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PATH=/home/arcwell/.local/bin:$PATH
RUN useradd --create-home --uid 10001 arcwell
WORKDIR /app
COPY --from=builder /install /usr/local
COPY --chown=arcwell:arcwell . .
USER arcwell
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
