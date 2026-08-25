# Arcwell frontend architecture

## Runtime boundary

Route pages consume feature hooks from `src/hooks/use-data.ts`. Those hooks own TanStack Query keys and call small domain services. Services delegate to the `DataProvider` contract in `src/services/data-provider.ts`.

```text
Page → query hook → domain service → DataProvider
                                  ├─ deterministic mock adapter
                                  └─ HTTP/FastAPI adapter
```

`VITE_USE_MOCK_API=true` selects the in-memory adapter. Setting it to `false` selects the HTTP adapter and `VITE_API_BASE_URL`. Pages and components do not import datasets and do not need to change during backend migration.

Network delay and deterministic failure/retry scenarios live at the provider boundary. Components only render loading, error, empty, success, and mutation states.

## Feature organization

- `features/integrations`: Integration Center, SuiteCRM status, access policy, field mapping and sync health.
- `features/calls`: call list, recording representation, transcript, quality analysis and structured CRM proposals.
- `features/coaching`: team and individual sales coaching.
- `pages/crm-pages.tsx`: preserved CRM list/detail experiences, now fed by query hooks.
- `pages/intelligence-pages.tsx`: assistant, approvals, knowledge, automation traces, audit, monitoring and settings.
- `components/technical-details.tsx`: reusable request/correlation metadata drawer.
- `components/resource-state.tsx`: shared loading, API error/retry and explicit 404 behavior.

## Demo data

`mock-data.ts` contains the original fixtures. `mock-v2.ts` enriches them into a relational snapshot with 50 leads, 30+ contacts, 50 activities, 30 tasks, 16 calls, 8 approvals, 10 documents, 8 automations, 25 runs and 50 audit events. Golden records connect ACME, John Smith, its opportunity, activities, call analysis, approval and request/correlation IDs.

The visible **Demo mode** indicator and simulated-status labels make clear that SuiteCRM, AI, Plivo, Qdrant and infrastructure connections are not real.

## Permissions and personas

Demo personas are switchable from the user menu:

- `ADMIN`: settings, integrations, complete monitoring/audit and team controls.
- `MANAGER`: approvals, coaching, reporting and automation visibility.
- `SALES_REP`: owned CRM records, calls, tasks and AI proposals, without sensitive self-approval.

Frontend RBAC is a UX demonstration only. FastAPI must authorize tenant, actor, resource and tool on every request.

## Main demo flows

1. Open ACME, inspect grounded context, generate summary/recommendation/email and review the explainable score.
2. Open John Smith's call, search the transcript and submit structured CRM proposals for approval.
3. As Manager, inspect tool arguments, evidence and policy checks, then approve and observe the audit mutation.
4. Open New Lead Qualification, inspect webhook/idempotency metadata and retry the deterministic HTTP 429 node.
5. Upload a knowledge document and ask the assistant a policy question to see grounded citations.
