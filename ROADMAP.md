# Roadmap

Worked top to bottom, one item per pull request. Tick the box in the same PR that does the work.

- [x] **Read the dbt mart.** `fpa-ai demo --source path/to/budget_vs_actual.parquet` builds the pack from kestrel-finance-dbt output instead of the built-in generator, with a test using a small committed parquet sample.
- [ ] **Entity bridges.** An EBITDA bridge per entity alongside the group bridge, each reconciling to the cent, in the pack and in the tests.
- [ ] **Notebook clean-up.** Plain, short markdown in the seven notebooks; no code changes; outputs kept.
- [ ] **Eval fixtures from real failures.** Run the guardrail over 20 varied commentary drafts, add every misjudged sentence to `evals/fixtures/grounding_cases.json` with the right label, and fix the guardrail if needed.
