# Backend integration readiness

The frontend contract is isolated behind `DataProvider`. The HTTP adapter already maps the core reads and mutations; the backend can implement these endpoints without redesigning route components.

## Expected FastAPI surface

| Domain         | Expected endpoints                                                                                                                                                       |
| -------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| Authentication | `POST /auth/login`, `POST /auth/refresh`, `POST /auth/logout`, `GET /me`                                                                                                 |
| CRM            | `GET /leads`, `GET /leads/{id}`, `GET /accounts`, `GET /accounts/{id}`, `GET /activities`, `GET /opportunities`, `GET /tasks`                                            |
| Integration    | `GET /integrations`, `GET /integrations/{id}`, `GET /integrations/crm/mapping`, `POST /integrations/{id}/sync`                                                           |
| AI             | `GET /ai/accounts/{id}/context`, `POST /ai/accounts/{id}/summary`, `POST /ai/accounts/{id}/recommend-action`, `POST /ai/accounts/{id}/draft-email`, `POST /ai/assistant` |
| Calls/coaching | `GET /calls`, `GET /calls/{id}`, `POST /calls/{id}/proposals`, `GET /coaching`                                                                                           |
| Approval       | `GET /approvals`, `POST /approvals/{id}/approve`, `POST /approvals/{id}/reject`                                                                                          |
| Knowledge      | `GET /knowledge`, `POST /knowledge`, `GET /knowledge/{id}/status`                                                                                                        |
| Automation     | `GET /automations`, `GET /automations/{id}`, `GET /automation-runs`, `GET /automation-runs/{id}`, `POST /automation-runs/{id}/retry`                                     |
| Operations     | `GET /audit`, `GET /monitoring`, `GET /dashboard/summary`, `GET /search?q=`                                                                                              |

## Contract expectations

- List endpoints return stable IDs and normalized domain objects matching `src/types/index.ts`.
- Errors use a consistent JSON envelope with code, user-safe message, request ID and optional field errors.
- AI/tool responses include `requestId`, `correlationId`, model metadata, confidence, citations and structured-output validation status.
- Mutating tool calls are proposals. The server validates schema, tenant/resource access, RBAC and policy before persisting an approval.
- Approval execution, CRM mutation and audit creation must be atomic or expose an explicit compensating state.
- Webhooks require signature verification, external event IDs and idempotency keys. Retry state and dead-letter outcomes remain queryable.
- Document uploads use multipart data; ingestion is asynchronous and exposes processing/indexed/failed states.
- Pagination, filtering and sorting should use URL parameters. Dates should be ISO-8601 UTC and money should include currency.

## Security and operational ownership

Tokens should use short-lived access credentials and secure refresh handling. Secrets, provider keys and OAuth client credentials never enter the browser. FastAPI owns authorization, rate limiting, audit integrity, prompt/tool policy, structured output validation and PII controls. Workers own AI, RAG and webhook jobs; PostgreSQL/Redis/vector storage remain backend concerns.

Before switching `VITE_USE_MOCK_API` off, add contract tests against an OpenAPI-generated staging client, 401 refresh behavior, pagination and real error-envelope fixtures.
