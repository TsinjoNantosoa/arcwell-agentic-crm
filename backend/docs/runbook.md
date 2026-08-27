# Operations runbook

## Health and telemetry

Use `/health/live` for process liveness, `/health/ready` for dependency readiness, and `/metrics` for Prometheus. Search logs using `request_id` or `correlation_id`.

## Database

Apply migrations with `alembic upgrade head`. Before rollback, snapshot PostgreSQL; then use `alembic downgrade -1`. Seed or restore the demo with `python -m scripts.seed_demo` or `python -m scripts.reset_demo`.

## Worker incidents

Check Redis connectivity and worker logs. Celery tasks use bounded exponential retry. Automation node attempts and errors remain visible via `/api/v1/automation-runs/{id}`; authorized operators can retry the failed node.

## Provider incidents

Switch the affected provider to `mock` only in a non-production/demo environment. In production, keep controlled writes disabled until credentials and provider health recover. Do not bypass approval or tenant policy.
