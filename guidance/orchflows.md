# Orchflows

For composing processes and authoring workflows or guidance. Follow [architecture](../docs/architecture.md) for contracts and [libraries](../docs/libraries.md) for placement and packaging.

Preserve deliberate choices in the shortest clear wording. Define what the reader cannot infer; reference shared contracts. Judge concision across all required context, not just the entrypoint.

Group work whose quality should be judged together; split where downstream work needs a checked decision or artifact. Guidance informs boundaries; domains, roles and files do not determine gate counts. Keep coordination proportional to the work.

Expose expected variations as inputs without speculative options or dependence on authoring history. Preserve chosen processes; leave other staffing flexible. Reuse components whose contracts fit; plain assignments may be simpler.

## Guidance

Write reusable quality criteria, methods and taste for a recurring kind of work, usable without its original workflow. Reuse existing guidance unless useful differences justify another domain or specialization. Specializations state differences from parents, not the name of a consuming skill.

Put shared criteria in the common body. Use optional Make and Review sections for role-specific methods without duplicating those criteria. Keep task details in prompts, process obligations in workflows and supporting knowledge in references. Use subject guidance as source material when authoring it.

Keep temporary model corrections separately removable, each naming the failure it corrects and the model it was observed on. Distinguish observed failures from deliberate policy.

## Review

For workflows, check coherent results, consequential handoffs, scoped guidance and settings, and clear inputs, outputs and stopping conditions. Flag duplicated instructions, unnecessary gates or specializations, misplaced responsibilities and dependence on authoring history.

Inspect actual consumer evals, resulting artifacts and native process evidence. Distinguish demonstrated behavior from predictions and untested branches. Preserve deliberate choices; cut instructions that add no useful distinction.

## Token-efficient composition

Optimize repeated mechanics, not semantics. Keep acceptance criteria, authorization, allowed effects, stopping conditions, review scope and unresolved gaps explicit. Prefer references and resolved artifacts for duplicated evidence; never replace a binding constraint with a summary.

Resolve guidance once per composed task into an ordered closure. Use the smallest applicable closure; pass it to makers and reviewers instead of re-resolving or restating it. Reuse artifact and result references for logs, diffs and completed checks. Join independent results through their declared fields and state, not by inventing a second handoff narrative.

Use structured result bundles for meaningful handoffs:

- result and useful artifacts
- changed paths and stable state identifiers
- completed checks and their evidence references
- unresolved gaps and further-work requests
- review scope and required criteria

Do not expose a routing runtime or add hidden retries, compatibility aliases or automatic migrations. Deterministic mechanics need public inputs and stopping conditions. Preserve native role isolation: a reviewer receives task-only context and must not inherit the maker's advocacy or planning history.

For review and join operations, provide stable candidates and exact requirements. Keep working evidence separate from evaluator material. A compact format passes only if every consequential criterion and evidence path remains available.

## Quality-preserving efficiency gate

Before accepting a workflow or primitive optimization, establish a matched baseline and run representative evals through the public interfaces.

Compare:

- passing and failing behavior
- required evidence and acceptance coverage
- routing and guidance closure
- isolation and repair bounds
- repeated-run determinism
- wall time and token usage
- consequential misses and unresolved gaps

Do not accept an optimization for a quality-neutral case count alone. It fails promotion if it omits a binding criterion, weakens authorization, hides evidence, adds hidden work, changes review authority or creates a consequential missed requirement.

Use matched handoff comparisons for measurable evidence:

- keep result state, artifacts, changed paths, checks and gaps structurally matched
- keep review acceptance criteria, candidate, evidence, guidance, bounds and allowed effects matched
- report deterministic UTF-8 byte and approximate-token reduction separately from model-specific tokenizer counts
- block promotion when any binding field changes or no reduction is demonstrated
- do not treat a shorter summary as proof of semantic equivalence; pair structural checks with representative behavior evals
