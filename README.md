# Arcwell — Governed Agentic CRM

> A governed AI layer for CRM workflows where agents reason over authorized business context, produce typed action proposals, and execute sensitive changes only after deterministic policy checks and human approval.

![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115%2B-009688?logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/Orchestration-LangGraph-1C3C3C)
![React 19](https://img.shields.io/badge/React-19-61DAFB?logo=react&logoColor=111)
![PostgreSQL 16](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![Docker Compose](https://img.shields.io/badge/Runtime-Docker_Compose-2496ED?logo=docker&logoColor=white)

## Why Arcwell?

An LLM can summarize evidence and recommend a next step; it should not be the authority that decides whether a CRM mutation is permitted. Arcwell separates AI reasoning from business authorization and execution.

The agent proposes a typed action. The backend validates its schema, role, tenant boundary, tool allowlist, and business rules. Sensitive proposals enter a human approval workflow. Only the application service and selected CRM connector can perform an approved mutation, and the decision is recorded with request and correlation metadata.

## At a Glance

| Area | Implementation |
| --- | --- |
| Agent orchestration | LangGraph `StateGraph` for account intelligence |
| API | FastAPI, Pydantic, async SQLAlchemy |
| Retrieval | Tenant- and role-filtered PostgreSQL retrieval or Qdrant vector search |
| AI providers | Deterministic demo provider or OpenAI Responses API |
| Controlled actions | Typed proposals, deterministic policy decisions, human approval |
| CRM | Local PostgreSQL CRM plus a tested SuiteCRM REST V8 adapter |
| Background work | Celery and Redis for ingestion, webhooks, sync, retries, and outbox processing |
| Frontend | React 19, TypeScript, Vite, TanStack Query; HTTP and demo data providers |
| Auditability | Proposals, policy checks, approvals, executions, AI usage, and correlated audit events |
| Operations | JSON logs, Prometheus metrics, readiness/liveness endpoints, GitHub Actions, Docker Compose |

## Problem

CRM teams can use language models to summarize account history, analyze calls, retrieve internal guidance, and recommend follow-up work. The risk appears when model output is treated as authorization: changing lead state, moving an opportunity, or creating downstream work requires deterministic access checks, explicit ownership of execution, and a traceable decision.

Arcwell models AI output as untrusted input to a governed backend workflow.

## Solution

For account intelligence, Arcwell:

1. authenticates the actor and checks the required role permission;
2. loads CRM records using organization-scoped queries;
3. retrieves only knowledge allowed for that organization and role;
4. asks the configured model for a typed analysis and action proposals;
5. persists each proposal and evaluates deterministic policy checks;
6. creates a pending approval for sensitive actions;
7. re-evaluates policy and executes supported actions after an authorized human approves;
8. commits the local CRM change—or records the external connector result—alongside approval state, audit, and outbox records.

## Architecture

```mermaid
flowchart LR
    UI[React CRM UI] --> API[FastAPI API]
    API --> AUTH[JWT authentication<br/>RBAC + tenant scope]
    AUTH --> GRAPH[LangGraph account agent]
    GRAPH --> CRMCTX[Tenant-scoped CRM context]
    GRAPH --> RAG[Authorized retrieval]
    RAG --> PG[(PostgreSQL)]
    RAG --> QD[(Qdrant, optional)]
    CRMCTX --> PG
    GRAPH --> LLM[Mock or OpenAI provider]
    LLM --> PROPOSAL[Typed tool proposal]
    PROPOSAL --> POLICY{Policy engine}
    POLICY -->|Deny| AUDIT[Audit trail]
    POLICY -->|Sensitive| HITL[Human approval]
    HITL -->|Reject| AUDIT
    HITL -->|Approve + re-check| EXEC[CRM application service]
    EXEC --> ADAPTER[Local or SuiteCRM connector]
    EXEC --> AUDIT
    EXEC --> OUTBOX[Transactional outbox]
    OUTBOX --> WORKER[Celery workers]
    WORKER --> REDIS[(Redis)]
```

The backend is a modular monolith: API routes own transport concerns, domain services own policy and application behavior, provider protocols isolate external systems, and PostgreSQL remains the source of truth.

For the component boundaries, data model, and lifecycle details, see [Architecture](docs/architecture.md).

## Governed Agent Flow

```mermaid
flowchart TD
    A[validate] --> B[load_tenant_crm]
    B --> C[retrieve_authorized_rag]
    C --> D[generate_structured_outputs]
    D --> E[evaluate policy per proposal]
    E -->|DENY| F[block + audit]
    E -->|REQUIRE_APPROVAL| G[persist pending approval]
    E -->|ALLOW| H[persist permitted proposal]
    G --> I{Manager or Admin decision}
    I -->|Reject| J[record rejection + audit]
    I -->|Approve| K[re-check policy and claim execution]
    K --> L[controlled CRM mutation]
    L --> M[persist outcome + audit + outbox]
```

The graph node names above mirror the account-intelligence implementation. Deterministic tool policy is applied while the generated actions are registered during `persist_and_audit`; approval executes outside the model through the API and CRM application service.

## Key Engineering Decision: AI Proposes, the System Authorizes

Arcwell never treats natural-language output as permission to mutate business state. OpenAI responses are parsed into Pydantic schemas whose tool names are restricted to a finite set. Every resulting proposal passes through a deterministic policy engine that checks:

- the tool allowlist and explicit forbidden-tool set;
- argument presence and schema validation;
- role permission;
- organization ownership of the resource;
- whether the tool requires human approval.

At approval time, the backend obtains a row lock, atomically claims execution, re-runs policy, and verifies the CRM record has not changed since the proposal was created. This design makes authorization independently testable, prevents duplicate concurrent execution, and preserves the evidence and decision path for review.

See [Engineering Decisions](docs/engineering-decisions.md) for the rationale and trade-offs.

## Agent Orchestration

The LangGraph account workflow owns tenant-scoped CRM loading, authorized retrieval, structured generation, proposal registration, and persistence. Its state carries the organization, actor, account context, retrieved documents, recommendation, draft, proposed actions, policy decisions, errors, and correlation identifiers.

The RAG assistant and call-analysis endpoints use the same provider and governance services but are direct FastAPI workflows rather than additional LangGraph graphs. Call-derived CRM changes are converted into persisted proposals before they can enter approval.

## Retrieval & Context Control

Knowledge uploads support PDF, DOCX, TXT, and Markdown. Files are size- and extension-checked, stored under an organization-specific path, parsed, split into deterministic overlapping chunks, and persisted in PostgreSQL. Ingestion runs through Celery outside test mode.

Two retrieval backends implement the same interface:

- `DatabaseVectorStore` provides tenant/access-filtered lexical ranking;
- `QdrantVectorStore` provides vector indexing and similarity search with organization and access-level filters embedded in every query.

`SALES_REP` retrieval is limited to `Sales` and `Public` documents; managers and administrators can also retrieve `Manager` and `Admin` content. Docker Compose selects Qdrant with deterministic demo embeddings. OpenAI embeddings are available through configuration.

## Human-in-the-Loop & Policy Engine

The policy engine returns `ALLOW`, `DENY`, or `REQUIRE_APPROVAL`. All currently declared CRM mutation tools are classified as sensitive, so valid proposals become `AWAITING_APPROVAL` with a linked approval in `PENDING` / `NOT_STARTED` state.

Managers and administrators can approve or reject; sales representatives can read approvals but cannot resolve them. Approval supports these executable mutations today:

| Approved proposal | Controlled execution |
| --- | --- |
| `update_lead_proposal` | Compare expected status, then update lead status |
| `update_opportunity_proposal` | Compare expected stage, then update opportunity stage |
| `create_task_proposal` | Create a follow-up task through the CRM connector |

Approval finishes as `APPROVED` with `EXECUTED` or `SIMULATED`, depending on the connector. Rejection finishes as `REJECTED`; no tool executes. Email and meeting proposal types are present in the typed policy surface but do not yet have approval executors.

## Authorization & Tenant Isolation

- Access tokens include user, organization, role, expiry, type, and token ID claims.
- Refresh tokens are random, SHA-256 fingerprinted in storage, rotated on use, and transported in an HttpOnly cookie.
- API permissions are enforced through `ADMIN`, `MANAGER`, and `SALES_REP` role maps.
- Tenant-owned reads and writes include organization predicates and object-level checks.
- CRM connectors receive the active organization; RAG filters both organization and document access level.
- Frontend route guards improve UX only. FastAPI remains the authorization boundary.

## Controlled Tool Execution

Tool names are schema-constrained and evaluated against an allowlist. The trusted `CRMApplicationService` maps approved commands to a connector protocol, performs stale-value conflict checks for lead and opportunity updates, and supplies idempotency keys to external writes.

The local connector persists to PostgreSQL. The SuiteCRM connector implements OAuth client credentials, typed DTO mapping, provider-safe error translation, correlation headers, and idempotency headers. No model receives arbitrary SQL, shell, permission, database-export, or unrestricted HTTP capabilities.

## Integrations

| Integration | Purpose | Repository status |
| --- | --- | --- |
| Local CRM | Demo CRM reads and controlled writes | Implemented; Docker default |
| SuiteCRM REST V8 | OAuth reads, writes, task creation, account sync | Implemented adapter and connector tests; credentials required |
| OpenAI | Structured account/call analysis, grounded answers, embeddings | Implemented adapter; mock provider is the default |
| Qdrant | Filtered vector index and retrieval | Implemented; enabled by Docker Compose |
| Twilio / Plivo | Signed webhook verification and event normalization | Implemented inbound adapters; no outbound calling |
| SendGrid | Email delivery provider | Adapter implemented, not connected to approval execution |
| n8n | Generic signed webhook ingestion | Webhook entry point only; no outbound adapter |

Mock providers return explicit `SIMULATED` states. The seeded Integration Center records are demo metadata and are not proof of live provider connections.

## Auditability & Observability

Arcwell persists tool proposals, policy checks, approvals, before/after values, execution results, actor and organization identifiers, AI request metadata, timestamps, request IDs, and correlation IDs. Approval execution also creates an outbox event in the same transaction.

Operational signals include structured JSON logs, request/correlation response headers, Prometheus counters and histograms at `/metrics`, dependency readiness at `/health/ready`, process liveness at `/health/live`, AI token/cost estimates, automation node state, retry attempts, and sync-run counts.

## Security & Reliability

- Argon2id password hashing in the container image, signed short-lived JWTs, and refresh-token revocation
- trusted-host and explicit CORS middleware, safe error envelopes, and common browser security headers
- Redis-backed login/webhook rate limits with fail-closed production behavior when Redis is unavailable
- upload size/type checks, safe filenames, tenant storage paths, and sanitized ingestion failures
- native Twilio/Plivo signatures, HMAC for other accepted webhooks, replay protection, and event idempotency
- SSRF controls for the standalone transcription adapter: HTTPS-only URLs, host allowlist, DNS/private-address checks, no redirects, and content limits
- bounded Celery retries, per-node automation state, row locks, and an outbox retry lifecycle

This is a production-oriented reference implementation, not a claim of compliance certification or a completed production deployment.

## Tech Stack

| Layer | Technologies |
| --- | --- |
| AI / agentic | LangGraph, OpenAI Responses API, Pydantic structured outputs, RAG |
| Backend | Python 3.12, FastAPI, async SQLAlchemy, Alembic, PyJWT, Argon2, HTTPX |
| Data / jobs | PostgreSQL 16, Redis 7, Qdrant, Celery |
| Frontend | React 19, TypeScript, Vite, TanStack Query, React Router, Radix UI, Recharts |
| Operations | Docker Compose, Nginx, structlog, Prometheus, GitHub Actions |
| Testing | pytest, pytest-asyncio, HTTPX, Ruff, mypy, Vitest, Testing Library, ESLint |

## Repository Structure

```text
arcwell-agentic-crm/
├── backend/
│   ├── app/
│   │   ├── ai/             # Providers and LangGraph account workflow
│   │   ├── api/v1/         # Auth, CRM, AI, approval, and platform endpoints
│   │   ├── integrations/   # CRM, email, telephony, and transcription adapters
│   │   ├── rag/            # Parsing, chunking, embeddings, and vector stores
│   │   ├── services/       # Policy, RBAC, proposals, automation, sync, scoring
│   │   └── workers/        # Celery ingestion, webhook, retry, sync, and outbox jobs
│   ├── alembic/            # PostgreSQL schema migrations
│   ├── scripts/            # Idempotent demo seed/reset utilities
│   └── tests/              # API, policy, tenant, RAG, provider, and flow tests
├── front/
│   └── src/                # React routes, features, hooks, providers, and tests
├── docs/                   # Architecture and engineering decisions
├── .github/workflows/      # CI validation
└── docker-compose.yml      # Complete local demo stack
```

## Run Locally

Requirements: Docker Desktop with Docker Compose.

```bash
git clone https://github.com/TsinjoNantosoa/arcwell-agentic-crm.git
cd arcwell-agentic-crm
docker compose up --build
```

The Compose startup chain applies Alembic migrations and seeds the demo before starting the API and UI.

| Service | URL |
| --- | --- |
| React application | http://localhost:5173 |
| FastAPI Swagger UI | http://localhost:8000/docs |
| OpenAPI document | http://localhost:8000/openapi.json |
| Readiness | http://localhost:8000/health/ready |
| Prometheus metrics | http://localhost:8000/metrics |
| Qdrant dashboard | http://localhost:6333/dashboard |

Demo accounts are created by `backend/scripts/seed_demo.py`:

| Role | Email | Password |
| --- | --- | --- |
| Administrator | `admin@arcwell.demo` | `demo123` |
| Manager / approver | `manager@arcwell.demo` | `demo123` |
| Sales representative | `sales@arcwell.demo` | `demo123` |

These credentials and the Compose secrets are intentionally local/demo-only. Replace them before any non-demo deployment.

To use the native development servers, copy the example environment files first:

```bash
cp backend/.env.example backend/.env
cp front/.env.example front/.env
```

## Environment Variables

The complete provider configuration is documented in [`backend/.env.example`](backend/.env.example) and [`front/.env.example`](front/.env.example). The main switches are:

| Variable | Purpose | Demo default |
| --- | --- | --- |
| `DATABASE_URL` | Async PostgreSQL connection | Local PostgreSQL |
| `REDIS_URL` | Rate limiting, Celery broker, and result backend | Local Redis |
| `VECTOR_STORE_PROVIDER` | `database` or `qdrant` retrieval | `qdrant` in Compose |
| `QDRANT_URL` | Qdrant service URL | Compose service |
| `EMBEDDING_PROVIDER` | `mock` or `openai` embeddings | `mock` |
| `AI_PROVIDER` | `mock` or `openai` generation | `mock` |
| `OPENAI_API_KEY` | OpenAI generation/embedding credential | Empty |
| `CRM_PROVIDER` | `local`, `mock`, or `suitecrm` | `local` in Compose |
| `JWT_SECRET_KEY` | Access-token signing key | Demo placeholder |
| `WEBHOOK_SECRET` | HMAC secret for SuiteCRM/n8n webhooks | Demo placeholder |
| `VITE_API_BASE_URL` | Browser API base URL | `http://localhost:8000/api/v1` |
| `VITE_USE_MOCK_API` | Select frontend demo or HTTP provider | `false` in Compose |

SuiteCRM, SendGrid, Twilio, Plivo, and OpenAI settings are optional unless their corresponding provider is selected. Never commit real values to an environment example.

## API Surface

FastAPI exposes the executable contract through Swagger UI. High-level endpoint groups are:

- authentication and session rotation;
- accounts, contacts, leads, opportunities, activities, and tasks;
- account intelligence, grounded assistant, call analysis, and lead scoring;
- tool proposals and approval resolution;
- knowledge upload, ingestion status, and deletion;
- integrations, synchronization, signed webhooks, and automation runs;
- audit, dashboard, search, monitoring, health, and metrics.

## Testing

The backend suite covers API contracts, RBAC and cross-tenant isolation, all policy outcomes, concurrent approval execution, audit creation, agent proposals, RAG lifecycle and access filtering, prompt-injection blocking, webhook signatures/idempotency, automation retry, SuiteCRM mapping/errors, parsers, and provider security.

The frontend suite covers authentication UX, CRM filtering, grounded account views, approval confirmation and permission visibility, knowledge upload, integration screens, call proposals, automation telemetry, and route/error states.

```bash
# Backend
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
python -m pip install -e ".[dev]"
ruff check app tests scripts
mypy app
pytest --cov=app --cov-report=term-missing

# Frontend
cd ../front
npm ci
npm run lint
npm run typecheck
npm test
npm run build

# Infrastructure manifest
cd ..
docker compose config
```

The GitHub Actions workflow runs the same backend lint/type/test/migration checks, frontend lint/build checks, and Compose validation against PostgreSQL 16.

Validation at the audited commit:

| Check | Result |
| --- | --- |
| Backend Ruff | Passed |
| Backend pytest | 99 passed; 71% measured line coverage |
| Backend mypy | Does not currently pass with the latest dependency resolution; 83 typing errors remain, primarily third-party decorator/stub compatibility |
| Frontend ESLint / typecheck / Vitest / build | Passed; 13 tests |
| `docker compose config` | Passed |

Docker Desktop was unavailable during the documentation audit, so the complete container startup was not re-run locally. CI is configured to run mypy, which means its current type-check job requires follow-up rather than being presented here as green.

## Current Scope

| Implemented and exercised | Explicitly limited or configurable |
| --- | --- |
| Governed account and call proposals | One LangGraph workflow; other AI endpoints are direct workflows |
| Tenant-scoped CRM and RAG queries | Application predicates, not PostgreSQL row-level security |
| Manager/Admin approval with atomic local execution | Email and meeting proposal executors are not wired |
| Local CRM and SuiteCRM connector | SuiteCRM requires a real instance and credentials |
| PostgreSQL or Qdrant retrieval | Compose uses deterministic embeddings unless OpenAI is configured |
| Celery ingestion, webhook, sync, retry, and outbox jobs | SendGrid and transcription adapters are not wired into approved actions/call ingestion |
| React HTTP integration plus optional mock mode | Seeded operational volumes and integration health are demo data |

## Engineering Principles

- **AI proposes; the system authorizes.** Model output is structured input, never an authorization decision.
- **Authorization precedes context.** Organization and access-level filters are applied before evidence reaches a model.
- **Mutation has one trusted boundary.** Approved commands execute through application services and typed connectors.
- **Sensitive changes require a person.** Proposal and execution states are separate and concurrency-controlled.
- **Trace the decision, not only the result.** Evidence, checks, actors, before/after values, and correlation IDs are persisted.
- **Demo behavior stays explicit.** Mock providers and seeded integrations report `SIMULATED` rather than pretending to be live.
