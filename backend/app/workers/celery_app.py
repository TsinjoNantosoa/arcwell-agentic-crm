from celery import Celery

from app.core.config import get_settings

settings = get_settings()
celery_app = Celery("arcwell", broker=settings.redis_url, backend=settings.redis_url, include=["app.workers.tasks"])
celery_app.conf.update(task_serializer="json", result_serializer="json", accept_content=["json"], timezone="UTC", task_acks_late=True, worker_prefetch_multiplier=1, task_routes={"app.workers.tasks.ingest_document": {"queue": "knowledge"}, "app.workers.tasks.process_webhook": {"queue": "events"}})
if settings.app_env == "test":
    celery_app.conf.update(task_always_eager=True, task_eager_propagates=True)
celery_app.conf.beat_schedule = {"process-outbox": {"task": "app.workers.tasks.process_outbox", "schedule": 10.0}}
