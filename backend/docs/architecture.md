# Architecture

The backend is a FastAPI modular monolith. API modules depend on domain services and provider protocols; SQLAlchemy persists PostgreSQL state; Celery workers use Redis; knowledge retrieval can use Qdrant. OpenAI, SuiteCRM, telephony, transcription and email are replaceable adapters selected by environment configuration.

The controlled-action path is: tenant-scoped CRM evidence -> authorized RAG retrieval -> typed LangGraph generation -> persisted `ToolProposal` -> deterministic policy engine -> human approval when required -> `CRMApplicationService` -> selected CRM connector -> audit and outbox. `request_id` and `correlation_id` are propagated through AI requests, proposals, approvals, audits, webhooks and every automation node.

Knowledge ingestion parses PDF with PyMuPDF, DOCX with python-docx, and UTF-8 text/Markdown. Deterministic overlapping chunks are persisted in PostgreSQL and optionally embedded into a provider-specific Qdrant collection. Every search applies organization and role access filters before evidence reaches the model.

The account-intelligence LangGraph owns CRM loading, retrieval, structured generation, policy evaluation, persistence and audit. Call analyses are append-only/versioned and retain provider, model and prompt version.

`local` is the default CRM provider. Mock providers return an explicit `SIMULATED` state and are intended only for demos/tests. OpenAI embeddings/generation/transcription, SuiteCRM OAuth, Twilio/Plivo signature verification and SendGrid are real adapters enabled only through configuration; startup validation rejects missing required credentials.
