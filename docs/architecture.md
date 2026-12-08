# Architecture

How the toolkit sits on a group finance data platform: the platform underneath, finance logic in pandas in the middle, and an LLM only for writing commentary. The repo uses synthetic data; the layout matches what I run at work.

```mermaid
flowchart LR
  subgraph Sources
    GL[ERP / GL<br/>e.g. DATEV]
    CONS[Consolidation<br/>e.g. LucaNet]
    BUD[Budget & forecast<br/>Excel / planning tool]
    HR[HRIS, CRM, billing]
  end

  subgraph Platform["Data platform (Snowflake or DuckDB)"]
    B[Bronze<br/>raw, append-only]
    S[Silver<br/>typed, deduplicated,<br/>group CoA mapped, FX]
    G[Gold<br/>P&L cube, BvA,<br/>cost centre facts]
  end

  subgraph Logic["fpa_ai (this repo)"]
    V[variance.py<br/>BvA, materiality,<br/>EBITDA bridge]
    F[forecast.py<br/>model selection<br/>+ backtest]
    A[anomaly.py<br/>GL outliers vs plan]
  end

  subgraph AI["LLM layer"]
    C[commentary.py]
    R[agents.py<br/>analyst → risk → CFO]
    GR{{guardrails.py<br/>numeric grounding}}
  end

  BI[Power BI / reports]
  H[Human sign-off<br/>FP&A + Controlling]

  GL --> B
  CONS --> B
  BUD --> B
  HR --> B
  B --> S --> G
  G --> BI
  G --> V & F & A
  V & A --> C & R
  C --> GR
  R --> GR
  GR -- pass --> H
  GR -- fail: retry, then deterministic draft --> H
```

## Layers and what each one owns

**Platform (dbt models over Snowflake, or DuckDB + Parquet for a laptop build).** Bronze keeps raw extracts exactly as delivered so any number can be traced back to a file and a load timestamp. Silver is where the real FP&A work happens: one group chart of accounts mapped from several local GAAPs, cost centres normalised, intercompany flagged, FX applied. Gold exposes a small number of wide, documented tables that both BI and this toolkit read. Errors in the gold layer flow straight into every forecast and every comment, so most of the testing effort goes here.

**Finance logic (`variance`, `forecast`, `anomaly`).** Plain pandas with unit tests. Every figure in the pack is computed here, so it can be reproduced and diffed between runs.

**LLM layer (`commentary`, `agents`).** The model receives facts and a deterministic draft and is asked to write, not to calculate. Output then passes through `guardrails.check_grounding`.

**Human sign-off.** Nothing is published automatically. The pack lands with FP&A and Controlling, with the anomaly list as the review checklist.

## Design decisions

| Decision | Why | Trade-off |
|---|---|---|
| LLM writes prose only; pandas computes every number | One invented figure makes the whole comment unusable | The model can't point out a pattern the code didn't compute |
| Numeric grounding check on every output | A failed check is visible; a wrong number in fluent text isn't | Derived figures (a margin the model works out) are rejected unless passed in as facts |
| One retry with the bad figures fed back, then fall back to the deterministic draft | Most failures are a single stray number; a second attempt usually fixes it | Fallback text is accurate but flat |
| Offline client returns the draft unchanged | Pipeline, tests and CI run with no key and no spend; you can diff model output against the draft | Offline output doesn't exercise the model |
| Anomalies scored on actual/budget, median + MAD | The budget already holds trend and seasonality, so growth and trade-fair months don't trigger; MAD isn't distorted by the outlier itself | Only as good as the budget |
| A few simple forecast models plus a holdout | Short finance series with regime changes; "same month last year, scaled for growth" is easy to explain | Weaker than a tuned ML model on long, stable series |
| Materiality needs both €-threshold and %-threshold | Matches how controllers already triage; avoids flagging €2k lines at 40% or €9M lines at 0.5% | Thresholds need agreeing per organisation |
| Frozen eval fixtures for the guardrail | Each misjudged output becomes a regression test | Someone who knows the numbers has to curate them |

## Running it against real data

`build_month_end_pack(df=...)` takes any long-format frame with `entity, entity_name, account, account_name, pl_line, period, budget, actual`. In production that's one `SELECT` from the gold layer. Model choice, prices for cost logging and the API key are all environment variables, so routing through an internal LLM gateway is a config change.
