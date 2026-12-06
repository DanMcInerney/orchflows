# Acceptance criteria method

Build a scenario inventory before writing criteria. For each story take the supported actors, permissions, inputs, outputs, and preconditions directly from the evidence baseline. Map the state before and after each action, which component owns the transition, what observers can see, and side effects that are allowed or forbidden. Identify invariants that must hold across all transitions. List external boundaries and where partial failure can occur.

## Generate scenarios

| Family | Derive applicable cases |
| --- | --- |
| Normal and alternate flows | Each supported transition and materially different actor, mode or state. |
| Inputs and boundaries | Missing, empty, malformed, duplicate and unsupported values; equivalence classes; immediately below, at and above each defined limit. Use exact examples for selected classes. |
| Authorization and isolation | No permission, wrong owner or scope, revoked access, and data crossing a trust boundary. Assert forbidden changes and transmissions when applicable. |
| Failure and recovery | Dependency unavailable, timeout, interrupted write, partial success, retry, rollback, restart, recovery and preserved prior state. Check the moment visible acknowledgment becomes valid. |
| Ordering and duplication | Repeat, replay, stale revision, out-of-order events, races, eventual convergence, and idempotency across retries. |
| Environment and lifecycle | Offline and reconnect, target/device differences, migration, old data, time zone/DST, accessibility, and explicit performance or resource budgets when applicable. |

Select tests systematically using equivalence partitions and boundary values for input, state-transition coverage for lifecycle, decision tables for interacting rules, and targeted combinations for high-risk interactions. Add property-based test intent for invariants spanning many inputs or sequences where warranted. Do not multiply cases that take the same path and protect the same behavior without a stated reason. Record why any material family does not apply. If an important outcome is unspecified, record a decision or spike with conditional criteria; do not invent expected behavior.

## Write atomic, observable criteria

Use one ID per independently falsifiable behavior, such as `ST-12.AC-03`. State the evidence anchor and risk, then Given (exact fixture and starting state), When (one trigger), and Then (observable result, expected state and any forbidden effects). Include relevant timing, ordering, tolerance, and target only if supported by an approved requirement or marked as proposed. Express expected failures concretely. Avoid “works”, “handles errors” and “fast” without observable meaning.

For each materially distinct failure fixture, assert the full required postcondition before any retry or recovery step. Include the retained draft or prior state, durable and visible record counts, and absence of success notification or other forbidden effects when required. Reuse the same assertions across fixtures where the invariant is shared. A check after retry cannot substitute for a check at the failed boundary.

For each AC specify test ID, level (unit, property, contract, integration, end-to-end, or manual), fixture, setup, fault to inject where applicable, and what will be asserted. Choose the lowest test level that can establish the behavior and add higher-level checks for real boundaries the lower level cannot exercise. Keep planned and executed results distinct. Provide a matrix with columns for source requirement or risk, transition or case, story, AC, test and disposition. Every in-scope requirement and material edge has a test intent, an explicit exclusion rationale, or a pending decision with an owner. Traceability demonstrates coverage of the identified model and risks, not proof that every possible defect or combination is covered.
