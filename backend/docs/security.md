# Security model

- Short-lived signed access tokens and rotated, hashed refresh tokens in an HttpOnly cookie.
- Argon2id password hashing in the production image.
- Organization predicates on every tenant-owned query, plus object-level checks.
- Role permissions for Admin, Manager and Sales Representative.
- Deterministic policy decisions precede any AI-suggested write.
- High-impact writes are proposals only until an authorized Manager/Admin approves them.
- Upload extension and size validation, safe filenames, rate limits and retrieval access filters.
- Signed webhook verification, provider/event idempotency, structured errors and correlation IDs.
- Secrets are environment-only and never returned by API responses or logs.

For production, use a managed secret store, TLS at the ingress, private data-service networks, PostgreSQL row-level security as defense in depth, centralized log retention and key rotation.
