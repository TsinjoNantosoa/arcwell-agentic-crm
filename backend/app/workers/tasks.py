import asyncio
from datetime import UTC, datetime

from celery.utils.log import get_task_logger
from sqlalchemy import select

from app.db.session import SessionFactory
from app.models.entities import AutomationNodeRun, AutomationRun, KnowledgeDocument, OutboxEvent, WebhookEvent
from app.observability import BACKGROUND_JOBS
from app.rag.vector_store import QdrantVectorStore, vector_store
from app.workers.celery_app import celery_app

logger = get_task_logger(__name__)


def run_async(coro):  # type: ignore[no-untyped-def]
    return asyncio.run(coro)


@celery_app.task(bind=True, autoretry_for=(OSError,), retry_backoff=True, retry_jitter=True, max_retries=4)
def ingest_document(self, document_id: str) -> None:  # type: ignore[no-untyped-def]
    async def execute() -> None:
        async with SessionFactory() as session:
            item = await session.get(KnowledgeDocument, document_id)
            if item is None:
                return
            item.status = "Indexed"
            item.chunk_count = max(1, len(item.content_text.split()) // 120 + 1)
            if isinstance(vector_store, QdrantVectorStore):
                await vector_store.index_document(item)
            item.indexed_at = datetime.now(UTC)
            await session.commit()
    run_async(execute())
    BACKGROUND_JOBS.labels("ingest_document", "success").inc()


@celery_app.task(bind=True, autoretry_for=(OSError,), retry_backoff=True, retry_jitter=True, max_retries=4)
def process_webhook(self, event_id: str) -> None:  # type: ignore[no-untyped-def]
    async def execute() -> None:
        async with SessionFactory() as session:
            item = await session.get(WebhookEvent, event_id)
            if item is None or item.status == "PROCESSED":
                return
            item.status = "PROCESSED"
            item.attempt_count += 1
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
            node.status = "SUCCESS"
            node.error = None
            node.output = {"retry": "succeeded", "attempt": node.attempt}
            run.status = "SUCCESS"
            run.finished_at = datetime.now(UTC)
            await session.commit()
    run_async(execute())
    BACKGROUND_JOBS.labels("retry_failed_node", "success").inc()


@celery_app.task
def process_outbox() -> None:
    async def execute() -> None:
        async with SessionFactory() as session:
            events = (await session.scalars(select(OutboxEvent).where(OutboxEvent.status == "PENDING").limit(100))).all()
            for event in events:
                event.status = "PROCESSED"
                event.processed_at = datetime.now(UTC)
            await session.commit()
    run_async(execute())
