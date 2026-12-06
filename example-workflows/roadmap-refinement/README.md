# Roadmap refinement

Turn project specifications, kickoff notes, decisions, and existing work items into a delivery roadmap with test-ready stories. The workflow traces requirements and risks through acceptance criteria to planned tests.

## Run

From an Orchflows checkout:

```sh
python scripts/orchflows.py setup --example roadmap-refinement
```

In a new Codex session, select **Refine project roadmap** or invoke `$roadmap-refinement:refine-project-roadmap`. The workflow uses `orchflows:orch-work`, `orchflows:orch-review`, and core `orchflows` and `writing` guidance.

> Refine these specifications and kickoff notes into a dependency-ordered roadmap. Preserve existing issue IDs, compare delivery pathways, and make the first delivery slice test-ready. Return a planning draft.

The output includes a source and decision register, alternatives with evidence gates, epics and estimated stories, and acceptance criteria with fixtures, observable outcomes, and a traceability matrix. By default the workflow produces a draft in chat. Issue publishing and implementation require separate authorization.

## Evaluation

The checkout contains a [manual synthetic scenario](evals/roadmap-offline-checklist/request.md) for offline checklist capture and future sync. The source workflow was exercised in a read-only Codex session with inline fixtures and a native reviewer. The scenario checks authority conflicts, input boundaries, failed writes, retries, restart, and conditional sync decisions. Live integrations and native loading through every host remain unverified.
