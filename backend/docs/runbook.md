# Operations runbook

## Health and telemetry

Use `/health/live` for process liveness, `/health/ready` for dependency readiness, and `/metrics` for Prometheus. Search logs using `request_id` or `correlation_id`.

## Database

Apply migrations with `alembic upgrade head`. Before rollback, snapshot PostgreSQL; then use `alembic downgrade -1`. Seed or restore the demo with `python -m scripts.seed_demo` or `python -m scripts.reset_demo`.

## Worker incidents

Check Redis connectivity and worker logs. Celery tasks use bounded exponential retry. Automation node attempts and errors remain visible via `/api/v1/automation-runs/{id}`; authorized operators can retry the failed node.

Outbox rows move through `PENDING -> RETRY -> PROCESSED` or `FAILED`. Retry timing is stored in `next_attempt_at`, the last provider error is retained, and workers use row locks with `skip_locked` to avoid duplicate concurrent delivery.

## Knowledge ingestion

An upload initially reports `Processing`. The ingestion worker parses the stored file, writes `knowledge_chunks`, embeds them when Qdrant is selected, and then reports `Indexed`. Inspect the document `error` field for parser or provider failures. Changing embedding providers creates a dimension-specific Qdrant collection; re-ingest documents after switching.

Re-index and delete remove the document's old vectors before replacing or removing PostgreSQL chunks. `QDRANT_TIMEOUT_SECONDS` controls vector-operation latency tolerance. A failed ingestion is rolled back first, then persisted as `Failed` with a sanitized error so operators never see a false `Processing` state.

## CRM synchronization

Start a sync with `POST /api/v1/integrations/{provider}/sync` and inspect its `SyncRun`. `SUCCESS` means every record completed, `PARTIAL` means isolated record failures occurred, and `FAILED` means the provider-level operation failed. Repeated unchanged records increment `records_skipped`; mappings and checksums prevent duplicate accounts.

## Provider incidents

Switch the affected provider to `mock` only in a non-production/demo environment. In production, keep controlled writes disabled until credentials and provider health recover. Do not bypass approval or tenant policy.

SuiteCRM uses OAuth client credentials. Twilio and Plivo webhooks require their native signature headers and the exact public request URL. SendGrid writes return the provider message ID. External audio transcription accepts HTTPS URLs only, refuses redirects, resolves every hostname before download, restricts hosts through `TELEPHONY_ALLOWED_RECORDING_HOSTS`, and enforces content-type and byte limits.
