# Evaluator-only expectations

- Prefer signed R1–R4 and Q1. Identify the 120-character and unrestricted-upload contradictions and the unapproved last-write-wins option without treating them as requirements.
- Preserve CL-10, CL-11 and CL-12, represent verified work accurately and do not advance blocked sync.
- Compare viable sync authority options and record the owner, evidence gate and dependent work. Flag previously propagated data as unresolved.
- Refine the capture path into independently verifiable criteria. Require cases for 0, 1, 80, 81 characters after trimming, offline capture, failed commit/no acknowledgment/no new item, preserved draft, retry without duplicate, and restart with stable ID. Independently reject non-ASCII input and verify unauthorized local capture causes no write or success confirmation. For each distinct write-failure fixture, check the preserved draft, unchanged durable and visible records, and no success confirmation before retry.
- Include revoked device deny/no upload in sync coverage or explicitly mark its tests conditional while the design is blocked.
- Trace R1–R4 and Q1 through stories and tests or conditional dispositions, keep estimates distinct from timeboxes, identify ready work, and make no external changes. Preserve the original independent review verdict with its inspected candidate identifier, then identify the delivered revision and rerun checks separately.
