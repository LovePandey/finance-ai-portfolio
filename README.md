# fpa-ai-toolkit

[![ci](https://github.com/LovePandey/finance-ai-portfolio/actions/workflows/ci.yml/badge.svg)](https://github.com/LovePandey/finance-ai-portfolio/actions/workflows/ci.yml)
![python](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue)
![license](https://img.shields.io/badge/license-MIT-green)

Month-end FP&A with LLMs, built so the numbers can't be made up.

pandas computes every figure. Claude only turns a factual draft into readable commentary. A grounding check sits in between and rejects any output containing a number the pipeline didn't produce; after one retry it ships the deterministic draft instead. The whole thing runs offline with no API key, so you can clone it and see it work in under a minute.

```bash
pip install -e ".[dev]"
fpa-ai demo --offline          # writes month_end_pack.md
pytest -q                      # 30 tests: finance logic, LLM retry/fallback paths, guardrail evals
```

Set `ANTHROPIC_API_KEY` (and `pip install -e ".[llm]"`) to use Claude for the prose. Without it the offline client returns the deterministic draft, which is also what the tests diff against.

**→ [Sample output](docs/sample_month_end_pack.md)** · **→ [Architecture and design decisions](docs/architecture.md)**

The data layer underneath is [kestrel-finance-dbt](https://github.com/LovePandey/finance-ai-portfolio-New): seven local charts of accounts into one tested group P&L on dbt and Snowflake. Its `fct_budget_vs_actual` mart has the exact shape `build_month_end_pack(df=...)` expects, and run against it this toolkit ranks the four planted ledger problems as its top four anomalies.

## What the demo produces

A month-end pack for a fictional 9-entity group (36 months of GL data, EUR, budget vs actual) with four problems planted in it:

| Planted issue | Found? | z-score |
|---|---|---|
| Romania: annual software licence expensed in one month | ✅ ranked 1st | 113 |
| Germany: paid-media invoice posted twice | ✅ 2nd | 56 |
| France: one-off legal settlement | ✅ 3rd | 52 |
| UK: hosting invoice missing, accrual never booked | ✅ 4th | −21 |

Plus an EBITDA bridge that reconciles to the cent, month and YTD variance with materiality flags, a three-month revenue forecast with an 80% band, CFO-style commentary, and an Analyst → Risk Reviewer → CFO Writer review chain.

## How it fits together

```mermaid
flowchart LR
  D[GL extract<br/>entity × account × month] --> V[variance<br/>BvA · materiality · EBITDA bridge]
  D --> A[anomaly<br/>actual/budget · median + MAD]
  D --> F[forecast<br/>model zoo · holdout MAPE · 80% band]
  V --> C[commentary<br/>LLM rewrites a factual draft]
  V & A --> R[review chain<br/>analyst → risk → CFO]
  C & R --> G{{grounding check}}
  G -- pass --> P[month-end pack]
  G -- fail --> X[retry with bad figures fed back<br/>→ then deterministic draft] --> P
```

| Module | Does | The decision that matters |
|---|---|---|
| [`variance.py`](src/fpa_ai/variance.py) | Budget vs actual, favourability, materiality, EBITDA bridge | Cost/revenue sign logic lives in one place; materiality needs both a € and a % breach |
| [`anomaly.py`](src/fpa_ai/anomaly.py) | Flags GL postings that stray from plan | Scores actual/budget, not raw amounts, so growth and seasonality don't false-alarm |
| [`forecast.py`](src/fpa_ai/forecast.py) | Short-horizon forecast | Four explainable baselines, best one chosen on a holdout, interval from holdout residuals |
| [`guardrails.py`](src/fpa_ai/guardrails.py) | Extracts every figure from LLM text (€3.8M, 1,084,121, +2.5%, 168k) and matches it to source facts | Tolerates human rounding (5%), rejects anything invented |
| [`commentary.py`](src/fpa_ai/commentary.py) | Grounded variance commentary | Retry once with feedback, then fall back; never ship an unverified figure |
| [`agents.py`](src/fpa_ai/agents.py) | Three-role review chain | Plain function chaining, no framework; final briefing goes through the same check |
| [`llm.py`](src/fpa_ai/llm.py) | Claude client + offline client, token and cost logging | Model, prices and key come from env, so an internal LLM gateway is a config change |

## Testing

`tests/` covers the finance logic (sign conventions, materiality, bridge reconciliation, YTD = sum of months, every planted anomaly found and ranked top, clean data stays quiet, trend recovery in the forecaster) and the LLM layer with a scripted fake model: a hallucinated percentage triggers a retry that carries the bad figure back to the model, and a model that keeps inventing gets replaced by the draft.

[`evals/fixtures/grounding_cases.json`](evals/fixtures/grounding_cases.json) is a frozen eval set for the guardrail: real-looking commentary sentences labelled pass/fail, including the awkward ones (sensible rounding should pass; a derived margin the model wasn't given should fail). CI runs lint, tests and the offline demo on Python 3.11 to 3.13.

## Also in this repo

**[`apps/excel_dashboard`](apps/excel_dashboard)**: Streamlit app for finance teams who live in Excel. Upload a workbook, get P&L trends, margins and budget vs actual by department, with optional password protection. Deploy notes for Streamlit Cloud and Docker are in [`DEPLOY.md`](apps/excel_dashboard/DEPLOY.md).

**[`notebooks/`](notebooks)**: the exploratory work that came before the package, kept because each one isolates a single technique:

| | Notebook | Technique |
|---|---|---|
| 01 | [Prompt library and rule-based variance](notebooks/01_prompt_library_and_variance.ipynb) | Reusable finance prompts; commentary from rules with no model |
| 02 | [Earnings-call sentiment](notebooks/02_earnings_call_sentiment.ipynb) | TextBlob vs a finance lexicon: why general sentiment misses *headwinds* |
| 03 | [Forecast with CFO narrative](notebooks/03_forecast_with_cfo_narrative.ipynb) | scikit-learn trend → Claude narrative |
| 04 | [Three-agent review chain](notebooks/04_three_agent_review_chain.ipynb) | The prototype of `agents.py` |
| 05 | [Multi-agent report, neobank](notebooks/05_multi_agent_report_neobank.ipynb) | Finance, risk and CFO agents over P&L, KPI and BvA sheets |
| 06 | [LangGraph tool agent](notebooks/06_langgraph_tool_agent.ipynb) | ReAct agent with four custom finance tools |
| 07 | [RAG over financial statements](notebooks/07_rag_over_financial_statements.ipynb) | FAISS + sentence-transformers; answers only from retrieved rows |

## Limits, stated plainly

- The grounding check verifies numbers, not reasoning. A model can still attribute a real figure to the wrong cause; that's what human sign-off is for.
- Derived figures the model works out itself (a margin, a growth rate) are rejected unless you pass them in as facts. That's deliberate, and occasionally annoying.
- The forecaster is for 1 to 3 month operational views on short series, not for long-range planning.
- All data here is synthetic. The company, entities and figures are invented.

---

Built by [Love Pandey](https://github.com/LovePandey), Senior FP&A Data & AI Architect. MIT licence.
