# Five specialist workstreams

These task cards define a parallelizable five-role design. They are not a claim that five autonomous LLMs are presently running; the current notebook/site is deterministic and reviewable.

1. **Coordinator / Run Control** — week/season context, order, manifest, failure gates.
2. **Data Fetch & Team Labeling** — source ingestion, canonical aliases, completeness/32-team checks.
3. **Model & Confidence** — existing notebook formulas, schedule and pool-point outputs.
4. **Market Odds Enrichment** — current DraftKings mapping, timestamps, null/N/A handling.
5. **UI, QA & Release** — CSV contracts, accessible dashboard, tests and docs.

Agent 2–5 hand off through explicit artifacts; agent 3 cannot change model math without human approval; agent 4 cannot fabricate odds; agent 5 never generates picks. See [coordination rules](coordination.md).