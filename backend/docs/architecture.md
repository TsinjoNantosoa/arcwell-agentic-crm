# Architecture

The backend is a FastAPI modular monolith. API modules depend on domain services and provider protocols; SQLAlchemy persists PostgreSQL state; Celery workers use Redis; knowledge retrieval can use Qdrant. OpenAI, SuiteCRM, telephony, transcription and email are replaceable adapters selected by environment configuration.

The controlled-action path is: CRM evidence → typed LangGraph context → structured proposal → deterministic policy engine → persisted approval → manager decision → tenant-scoped CRM mutation → immutable-style audit event. `request_id` and `correlation_id` are included across AI, approval, audit, webhook and automation records.

The demo defaults to deterministic providers, making all critical flows reproducible without external credentials. Production provider selection fails early when mandatory configuration is absent.
