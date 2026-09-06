# Arcwell Architecture

Arcwell is a FastAPI modular monolith with a React client and separate Celery worker processes. It is designed around a single trust boundary: models may generate analysis and typed proposals, while authenticated application services retain authority over business mutations.

## Runtime Components

```mermaid
flowchart TB
    subgraph Client
        REACT[React + TypeScript]
        DP[DataProvider interface]
        REACT --> DP
    end

    subgraph Application
        API[FastAPI routes]
        AUTH[JWT / RBAC dependencies]
        GRAPH[LangGraph account workflow]
        SERVICES[Policy + application services]
        CONNECTORS[Provider protocols / adapters]
        API --> AUTH
        AUTH --> GRAPH
        AUTH --> SERVICES
        GRAPH --> SERVICES
        SERVICES --> CONNECTORS
    end

    subgraph State
        PG[(PostgreSQL)]
        REDIS[(Redis)]
        QDRANT[(Qdrant)]
    end

    subgraph Workers
        CELERY[Celery worker]
        BEAT[Celery beat]
    end

    DP -->|HTTP provider| API
    DP -.->|optional demo provider| MOCK[In-memory fixtures]
    API --> PG
    GRAPH --> PG
    GRAPH --> QDRANT
    CONNECTORS --> PG
    CONNECTORS --> EXT[SuiteCRM / OpenAI]
    API --> REDIS
    CELERY --> REDIS
    BEAT --> REDIS
    CELERY --> PG
    CELERY --> QDRANT
```

The Docker development profile runs PostgreSQL, Redis, Qdrant, migrations, an idempotent seed, FastAPI, Celery worker/beat, and the Nginx-served React build. It selects the local CRM, Qdrant, deterministic embeddings, and deterministic AI provider, so the governed flow can be exercised without external credentials.

## Account Intelligence Sequence

```mermaid
sequenceDiagram
    actor User
    participant API as FastAPI
    participant Graph as LangGraph
    participant DB as PostgreSQL
    participant RAG as VectorStore
    participant AI as AIProvider
    participant Policy as Policy engine

    User->>API: POST /ai/accounts/{id}/analyze
    API->>API: Authenticate + require ai.summary
    API->>Graph: user, tenant, account, request IDs
    Graph->>DB: Load tenant-scoped CRM aggregates
    Graph->>RAG: Search with organization + role
    RAG-->>Graph: Authorized chunks only
    Graph->>AI: CRM context + retrieved evidence + candidate IDs
    AI-->>Graph: AccountAIOutput
    loop Each proposed action
        Graph->>Policy: role, tool, tenant, arguments
        Policy-->>Graph: ALLOW / DENY / REQUIRE_APPROVAL
        Graph->>DB: Proposal + approval if required + audit
    end
    Graph->>DB: Intelligence + AI request + audit
    Graph-->>API: Persisted intelligence
    API-->>User: Summary, recommendation, draft, evidence, IDs
```

The provider must select resource IDs from backend-supplied candidates, but the backend still validates and authorizes every proposal. The graph's `evaluate_policy` stage records a context-safety decision; the authoritative per-tool policy evaluation occurs when `register_tool_proposal` persists each generated action.

## Approval and Execution Lifecycle

```mermaid
stateDiagram-v2
    [*] --> PROPOSED: typed proposal persisted
    PROPOSED --> BLOCKED: policy DENY
    PROPOSED --> AWAITING_APPROVAL: policy REQUIRE_APPROVAL
    AWAITING_APPROVAL --> REJECTED: authorized rejection
    AWAITING_APPROVAL --> EXECUTING: atomic execution claim
    EXECUTING --> EXECUTED: local or external mutation succeeds
    EXECUTING --> SIMULATED: mock connector selected
```

Approval resolution queries by approval ID and organization, locks the row, and changes `execution_status` from `NOT_STARTED` to `EXECUTING` with a conditional update. It then re-evaluates policy and dispatches one of the supported commands through `CRMApplicationService`.

Lead/opportunity writes compare the current provider value with the value observed when the proposal was created. A mismatch returns a conflict rather than overwriting newer CRM state. Successful resolution persists approval state, proposal execution state, audit metadata, and an outbox event in one database transaction.

## Retrieval Architecture

```mermaid
flowchart LR
    UPLOAD[Multipart upload] --> VALIDATE[Extension, filename, size]
    VALIDATE --> STORE[Tenant file path + document row]
    STORE --> JOB[Celery ingestion]
    JOB --> PARSE[PDF / DOCX / TXT / MD parser]
    PARSE --> CHUNK[Deterministic overlapping chunks]
    CHUNK --> PG[(PostgreSQL chunks)]
    CHUNK --> EMBED[Mock or OpenAI embeddings]
    EMBED --> QD[(Qdrant collection)]
    QUERY[User query + role + organization] --> FILTER{Configured VectorStore}
    FILTER -->|database| PG
    FILTER -->|qdrant| QD
    PG --> EVIDENCE[Authorized evidence]
    QD --> EVIDENCE
    EVIDENCE --> MODEL[AI provider]
```

The database implementation filters candidate chunks before lexical ranking. The Qdrant implementation places organization and permitted access levels in the vector query filter. Provider-specific collection names include embedding dimensions, avoiding vector-size collisions when embedding providers change.

## Tenant and Authorization Boundaries

`CurrentUser` is reconstructed from a signed access token and an active database user scoped to the same organization claim. Route-level dependencies enforce named permissions. Tenant-owned SQLAlchemy queries include `organization_id`, CRM connectors receive the active organization, approval lookups combine object ID and organization, and vector retrieval combines organization with role-derived access levels.

The application currently relies on these explicit predicates rather than PostgreSQL row-level security. The frontend permission map is presentational and is not considered a security boundary.

## Data Responsibilities

| Record | Responsibility |
| --- | --- |
| `Account`, `Contact`, `Lead`, `Opportunity`, `Activity`, `Task` | Local CRM aggregates |
| `AccountIntelligence`, `CallAnalysis`, `AIRequest` | Generated output, evidence, model metadata, estimated usage |
| `ToolProposal` | Typed requested action and policy outcome |
| `ApprovalRequest` | Human decision, checks, evidence, and execution state |
| `AuditEvent` | Actor, resource, before/after values, request and correlation trail |
| `KnowledgeDocument`, `KnowledgeChunk` | Ingestion and retrieval lifecycle |
| `AutomationRun`, `AutomationNodeRun` | Per-workflow and per-node execution/retry state |
| `WebhookEvent`, `OutboxEvent` | Idempotent inbound and reliable follow-on event processing |
| `SyncRun`, `ExternalCRMMapping` | Provider synchronization counts, checksums, and ID mapping |

## Automation and Event Processing

Signed webhooks are normalized and deduplicated by provider, organization, and external event ID. Celery dispatches matching tenant automations through an explicit node-handler registry. Implemented handlers cover validation, lead deduplication, enrichment, hybrid scoring, AI classification, task/CRM action, and audit.

Each node stores input, output, status, duration, attempt limit, and error. Retry resumes at the failed node and continues downstream. Celery beat polls the outbox; rows move through `PENDING`, `RETRY`, `PROCESSED`, or `FAILED`, with exponential delay and `skip_locked` row claims.

## Provider Boundaries and Maturity

| Boundary | Implemented behavior | Limitation |
| --- | --- | --- |
| AI | Deterministic provider and OpenAI structured responses | Only account intelligence uses LangGraph |
| Embeddings | Deterministic vectors and OpenAI embeddings | Demo Compose uses deterministic vectors |
| CRM | PostgreSQL, mock, and SuiteCRM REST V8 connectors | No live SuiteCRM is bundled |
| Telephony | Twilio/Plivo webhook verification and normalization | No outbound call control |
| Email | Mock and SendGrid delivery adapters | Not invoked by approval execution |
| Transcription | Mock and SSRF-hardened OpenAI audio adapter | Not invoked by the call-analysis endpoint |
| n8n | HMAC-authenticated generic webhook entry | No outbound client or workflow provisioning |

## Operational Model

FastAPI assigns or accepts request and correlation IDs, returns them in response headers, and binds them into structured logs. Prometheus tracks HTTP requests/errors/duration, AI requests/duration/tokens, controlled tool calls, automation runs, and background jobs. `/health/ready` checks PostgreSQL, Redis, and Qdrant when configured; `/health/live` reports process liveness.

Deployment concerns such as TLS termination, managed secrets, database backups, PostgreSQL row-level security, and centralized log/metric retention remain environment responsibilities rather than capabilities claimed by this repository.

