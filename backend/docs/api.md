# API contract

The API prefix is `/api/v1`. Success payloads use frontend-compatible camelCase objects or arrays. Errors use `{ "error": { "code", "message", "details", "requestId", "correlationId" } }`.

Major resources include auth, accounts, contacts, leads, opportunities, activities, tasks, AI account intelligence, assistant/RAG, lead scoring, approvals, calls/coaching, knowledge, integrations, automations/runs, audit, dashboard, search and signed n8n webhooks. The authoritative executable contract is the OpenAPI document at `/openapi.json` and Swagger UI at `/docs`.
