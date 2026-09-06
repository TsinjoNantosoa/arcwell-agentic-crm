# Engineering Decisions

## Treat model output as a proposal

Language-model reasoning is probabilistic; business authorization must be deterministic. Arcwell parses supported OpenAI responses into Pydantic models and persists requested mutations as `ToolProposal` records. The proposal is evidence for a decision, not permission to execute.

Consequences:

- tool names and confidence ranges are schema-constrained;
- policy behavior can be tested without a model;
- unsupported and forbidden capabilities never reach the connector boundary;
- proposals remain reviewable even when denied or rejected.

## Keep policy outside the prompt

Prompt instructions help shape useful output but cannot enforce authorization. `evaluate_policy` owns the allowlist, forbidden tools, role-to-permission mapping, tenant equality, argument validity, and sensitivity classification in ordinary Python code.

The policy is evaluated when a proposal is registered and again immediately before an approved action executes. This second check prevents a previously acceptable proposal from bypassing current actor or tenant rules.

## Separate approval from execution

Approval records preserve current/proposed values, evidence, policy checks, risk, actor, timestamps, and execution state. Approval uses a tenant-scoped row lock plus a conditional transition from `NOT_STARTED` to `EXECUTING`, so concurrent requests cannot execute the same action twice.

Only `CRMApplicationService` performs the mutation. It checks stale lead/opportunity values and delegates through a typed CRM connector, keeping provider payloads out of policy and agent code.

## Filter knowledge before generation

The model should never be asked to ignore evidence it was not allowed to see. Both retrieval implementations require an organization ID and role. PostgreSQL filters chunks before ranking; Qdrant applies organization and access-level conditions inside the vector query.

This is application-enforced isolation. PostgreSQL row-level security would be an additional production defense, not an implemented claim.

## Preserve a correlated decision trail

Request and correlation IDs cross API, AI request, proposal, approval, audit, webhook, automation-node, sync, and outbox records. This makes a workflow traceable across synchronous requests and worker boundaries without implying that model reasoning itself is deterministic.

Prometheus exposes aggregate runtime signals; PostgreSQL records the domain-level explanation and outcome.

## Isolate external providers behind protocols

AI, embeddings, CRM, email, telephony, transcription, and vector search use replaceable provider interfaces or connector boundaries. The default demo path is deterministic and explicitly marked as simulated. Real provider adapters are enabled through environment settings and validate required credentials where configured.

This separation also makes implementation maturity visible: an adapter may exist without being connected to an end-to-end execution path. Arcwell currently wires SuiteCRM and Qdrant into those paths; SendGrid and transcription remain standalone adapters.

## Use a modular monolith

The API, agent workflow, policy, application services, persistence, and workers share one Python codebase and schema. This keeps transaction boundaries—especially approval, mutation, audit, and outbox—simple enough to reason about while still separating provider and domain concerns.

Celery processes operationally expensive or asynchronous work, but it does not turn each concern into an independently deployed service. That trade-off is appropriate for the current reference implementation and avoids claiming distributed-system complexity the repository does not need.
