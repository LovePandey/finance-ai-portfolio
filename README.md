# fpa-ai-toolkit

[![ci](https://github.com/LovePandey/finance-ai-portfolio/actions/workflows/ci.yml/badge.svg)](https://github.com/LovePandey/finance-ai-portfolio/actions/workflows/ci.yml)

A month-end FP&A pack with LLM commentary, for a fictional group of 9 entities. pandas computes the variances, the EBITDA bridge, GL anomalies and a short forecast. Claude only rewrites a factual draft into readable commentary, and a grounding check rejects the text if it contains a figure the pipeline didn't produce. After one failed retry the plain draft goes out instead.

```bash
pip install -e ".[dev]"
fpa-ai demo --offline      # writes month_end_pack.md
pytest -q                  # 36 tests
```

Set `ANTHROPIC_API_KEY` and install `.[llm]` to have Claude write the commentary. Without a key the offline client returns the draft unchanged, which is also what the tests compare against.

Sample output is in [docs/sample_month_end_pack.md](docs/sample_month_end_pack.md), and the design notes in [docs/architecture.md](docs/architecture.md).

## Modules

| File | Does |
|---|---|
| [variance.py](src/fpa_ai/variance.py) | Budget vs actual, favourability, materiality (a line needs both a € and a % breach), EBITDA bridge |
| [anomaly.py](src/fpa_ai/anomaly.py) | Median-based z-score of actual/budget per entity and account |
| [forecast.py](src/fpa_ai/forecast.py) | Four simple models, chosen on a 6-month holdout; 80% band from the holdout residuals |
| [guardrails.py](src/fpa_ai/guardrails.py) | Extracts every figure from LLM text (€3.8M, 1,084,121, +2.5%, 168k) and matches it to computed facts within 5% |
| [commentary.py](src/fpa_ai/commentary.py) | LLM rewrite, grounding check, one retry, fallback to the draft |
| [agents.py](src/fpa_ai/agents.py) | Analyst, risk reviewer and CFO writer in sequence; the same check on the final text |
| [llm.py](src/fpa_ai/llm.py) | Claude and offline clients, token and cost logging |
| [mart.py](src/fpa_ai/mart.py) | Reads a parquet export of the dbt `fct_budget_vs_actual` mart and checks its columns |

## Demo data

36 months of GL for 9 entities with four problems planted in it. The anomaly detector ranks all four at the top:

| Planted | Rank | z |
|---|---|---|
| RO01 annual licence expensed in one month | 1 | 113 |
| DE02 campaign invoice posted twice | 2 | 56 |
| FR01 one-off legal settlement | 3 | 52 |
| UK01 hosting invoice missing, accrual not booked | 4 | −21 |

## Tests

The finance tests cover sign conventions, materiality, the bridge reconciling to the cent, YTD equalling the sum of months, the anomaly ranking, quiet output on clean data and trend recovery in the forecaster. The LLM tests use a scripted model: an invented percentage triggers a retry with the bad figure quoted back, and a model that keeps inventing is replaced by the draft. [evals/fixtures/grounding_cases.json](evals/fixtures/grounding_cases.json) holds labelled sentences for the guardrail, including rounding that should pass and derived margins that should fail. CI runs on Python 3.11 to 3.13.

## Also in the repo

[apps/excel_dashboard](apps/excel_dashboard) is a Streamlit app for P&L workbooks: upload, trends, margins, budget vs actual by department. [notebooks/](notebooks) has seven earlier notebooks, one technique each: a prompt library, earnings-call sentiment, a forecast with a written narrative, a three-agent chain, a multi-agent report, a LangGraph tool agent and RAG over financial statements.

## Limits

The guardrail checks figures, not reasoning, so a real number can still be given the wrong cause. Figures the model works out itself (a margin, a growth rate) are rejected unless passed in as facts. The forecaster is meant for one to three months ahead. All data is synthetic.

## Reading the dbt mart

The data layer is [kestrel-finance-dbt](https://github.com/LovePandey/finance-ai-portfolio-New). Export its `fct_budget_vs_actual` mart to parquet and pass it in place of the generator:

```bash
pip install -e ".[parquet]"
fpa-ai demo --offline --source path/to/budget_vs_actual.parquet
```

The period defaults to the latest month in the file. [tests/fixtures/budget_vs_actual_sample.parquet](tests/fixtures/budget_vs_actual_sample.parquet) is a real export for three entities (DE02, FR01, RO01); the pack built from it passes the grounding check, the bridge reconciles to the cent, and the RO01, FR01 and DE02 postings planted in the dbt data are flagged. Unmapped postings in account 9999 come through as a Suspense line in the bridge.
