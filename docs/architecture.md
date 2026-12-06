# Reference architecture: an AI layer on top of a finance data platform

This toolkit is the top layer of a pattern I use for group FP&A: a governed data platform underneath, deterministic finance logic in the middle, and LLMs only where language is the product. The data in this repo is synthetic; the shape is real.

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

**Platform (dbt models over Snowflake, or DuckDB + Parquet for a laptop build).** Bronze keeps raw extracts exactly as delivered so any number can be traced back to a file and a load timestamp. Silver is where the real FP&A work happens: one group chart of accounts mapped from several local GAAPs, cost centres normalised, intercompany flagged, FX applied. Gold exposes a small number of wide, documented tables that both BI and this toolkit read. If the gold layer is wrong, no amount of AI on top will fix it, which is why most of the effort goes here.

**Finance logic (`variance`, `forecast`, `anomaly`).** Plain pandas, fully unit-tested. Every figure that reaches a CFO is computed here, so it can be reproduced, audited and diffed between runs.

**LLM layer (`commentary`, `agents`).** The model receives facts and a deterministic draft and is asked to write, not to calculate. Output then passes through `guardrails.check_grounding`.

**Human sign-off.** Nothing is published automatically. The pack lands with FP&A and Controlling, with the anomaly list as the review checklist.

## Design decisions

| Decision | Why | Trade-off |
|---|---|---|
| LLM writes prose only; pandas computes every number | Finance commentary with one invented figure is worse than none | Less "clever" output; the model can't spot a pattern the code didn't compute |
| Numeric grounding check on every output | Turns "the model usually gets numbers right" into a test that fails loudly | Legitimate derived figures (e.g. a margin the model works out) are rejected unless passed in as facts |
| One retry with the bad figures fed back, then fall back to the deterministic draft | Most failures are a single stray number; a second attempt usually fixes it | Fallback text is accurate but flat |
| Offline client returns the draft unchanged | Pipeline, tests and CI run with no key and no spend; you can diff model output against the draft | Offline output doesn't exercise the model |
| Anomalies scored on actual/budget, median + MAD | Budget carries trend and seasonality, so growth and trade-fair months don't false-alarm; MAD isn't distorted by the outlier it's hunting | Needs a sensible budget; garbage plan means garbage baseline |
| Forecast = small model zoo + holdout | Short, regime-heavy finance series; a CFO can follow "same month last year, scaled for growth" | Won't beat a well-tuned ML model on long, stable series |
| Materiality needs both €-threshold and %-threshold | Matches how controllers already triage; avoids flagging €2k lines at 40% or €9M lines at 0.5% | Thresholds need agreeing per organisation |
| Frozen eval fixtures for the guardrail | Every misjudged real output becomes a regression test | Fixture set has to be curated by someone who knows the numbers |

## Running it against real data

`build_month_end_pack(df=...)` takes any long-format frame with `entity, entity_name, account, account_name, pl_line, period, budget, actual`. In production that's one `SELECT` from the gold layer. Model choice, prices for cost logging and the API key are all environment variables, so routing through an internal LLM gateway is a config change.
