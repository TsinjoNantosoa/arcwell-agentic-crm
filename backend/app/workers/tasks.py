import asyncio
from datetime import UTC, datetime, timedelta

from celery.utils.log import get_task_logger
from sqlalchemy import or_, select

from app.db.session import SessionFactory, engine
from app.models.entities import AutomationNodeRun, AutomationRun, OutboxEvent, WebhookEvent
from app.observability import BACKGROUND_JOBS
from app.rag.pipeline import ingest_knowledge_document_safely
from app.services.automation_engine import process_automation_event, retry_automation_node
from app.services.integration_sync import execute_sync_run
from app.workers.celery_app import celery_app

logger = get_task_logger(__name__)


def run_async(coro) -> None:  # type: ignore[no-untyped-def]
    async def execute_and_release() -> None:
        try:
            await coro
        finally:
            # Every task runs in its own event loop, while pooled connections stay
            # bound to the loop that opened them. Release them before it closes.
            await engine.dispose()

    asyncio.run(execute_and_release())


@celery_app.task(bind=True, autoretry_for=(OSError,), retry_backoff=True, retry_jitter=True, max_retries=4)
def ingest_document(self, document_id: str) -> None:  # type: ignore[no-untyped-def]
    async def execute() -> None:
        async with SessionFactory() as session:
            await ingest_knowledge_document_safely(session, document_id)
    run_async(execute())
    BACKGROUND_JOBS.labels("ingest_document", "success").inc()


@celery_app.task(bind=True, autoretry_for=(OSError,), retry_backoff=True, retry_jitter=True, max_retries=4)
def process_webhook(self, event_id: str) -> None:  # type: ignore[no-untyped-def]
    async def execute() -> None:
        async with SessionFactory() as session:
            item = await session.get(WebhookEvent, event_id)
            if item is None or item.status == "PROCESSED":
                return
            item.attempt_count += 1
            await process_automation_event(session, organization_id=item.organization_id, event_type=item.event_type, external_event_id=item.external_event_id, payload=item.payload, request_id=f"webhook:{item.id}", correlation_id=item.correlation_id)
            item.status = "PROCESSED"
            item.processed_at = datetime.now(UTC)
            await session.commit()
    run_async(execute())
    BACKGROUND_JOBS.labels("process_webhook", "success").inc()


@celery_app.task(bind=True, autoretry_for=(OSError,), retry_backoff=True, retry_jitter=True, max_retries=4)
def retry_failed_node(self, run_id: str, node_id: str) -> None:  # type: ignore[no-untyped-def]
    async def execute() -> None:
        async with SessionFactory() as session:
            run = await session.get(AutomationRun, run_id)
            node = await session.get(AutomationNodeRun, node_id)
            if run is None or node is None:
                return
            await retry_automation_node(session, run, node)
            run.finished_at = datetime.now(UTC)
            await session.commit()
    run_async(execute())
    BACKGROUND_JOBS.labels("retry_failed_node", "success").inc()


@celery_app.task
def process_outbox() -> None:
    async def execute() -> None:
        async with SessionFactory() as session:
            now = datetime.now(UTC)
            events = (await session.scalars(select(OutboxEvent).where(OutboxEvent.status.in_(["PENDING", "RETRY"]), or_(OutboxEvent.next_attempt_at.is_(None), OutboxEvent.next_attempt_at <= now)).with_for_update(skip_locked=True).limit(100))).all()
            for event in events:
                event.attempts += 1
                try:
                    await process_automation_event(session, organization_id=event.organization_id, event_type=event.event_type, external_event_id=event.id, payload=event.payload, request_id=str(event.payload.get("requestId", f"outbox:{event.id}")), correlation_id=str(event.payload.get("correlationId", event.id)))
                    event.status = "PROCESSED"
                    event.processed_at = now
                    event.last_error = None
                    event.next_attempt_at = None
                except Exception as exc:
                    event.last_error = f"{type(exc).__name__}: {exc}"[:1000]
                    if event.attempts >= 4:
                        event.status = "FAILED"
                    else:
                        event.status = "RETRY"
                        event.next_attempt_at = now + timedelta(seconds=2 ** event.attempts)
            await session.commit()
    run_async(execute())


@celery_app.task(bind=True, autoretry_for=(OSError,), retry_backoff=True, retry_jitter=True, max_retries=4)
def run_integration_sync(self, run_id: str) -> None:  # type: ignore[no-untyped-def]
    async def execute() -> None:
        async with SessionFactory() as session:
            await execute_sync_run(session, run_id)
    run_async(execute())
