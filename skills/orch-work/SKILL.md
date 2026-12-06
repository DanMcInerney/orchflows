---
name: orch-work
description: Delegate a requested result to a fresh native child agent with relevant guidance. Use when a workflow names it or the user selects it; ordinary requests use orch-dynamic-workflow. Top-level coordinators only.
disable-model-invocation: false
---

The coordinator applies [execution](../../docs/architecture.md#execution) and resolves [guidance](../../docs/architecture.md#guidance-selection) and scoped [model/effort](../../docs/architecture.md#model-and-effort). Launch a [fresh native](../../docs/hosts.md#delegation) maker honoring those settings, with the intended result, acceptance criteria, relevant inputs, workspace/output location, guidance closure, bounds and allowed effects. The maker applies common criteria and Make instructions, works without launching or tasking agents, and returns a [result bundle](../../docs/architecture.md#handoffs): result/artifacts, changed paths, stable state, completed checks with evidence references, gaps and further-work requests. [Isolate](../../docs/hosts.md#isolation) overlapping edits.
