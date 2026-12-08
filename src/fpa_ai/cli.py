"""`fpa-ai demo`: build the month-end pack from synthetic data or a dbt mart export, write it to markdown."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .data import generate_gl
from .llm import get_client
from .mart import latest_period, load_budget_vs_actual
from .report import build_month_end_pack


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="fpa-ai")
    sub = p.add_subparsers(dest="cmd", required=True)
    demo = sub.add_parser("demo", help="build a month-end pack")
    demo.add_argument("--source", help="parquet export of fct_budget_vs_actual; default is the built-in generator")
    demo.add_argument("--period", help="YYYY-MM, default the latest month in the data")
    demo.add_argument("--out", default="month_end_pack.md")
    demo.add_argument("--offline", action="store_true", help="skip the LLM even if a key is set")
    args = p.parse_args(argv)

    if args.source:
        df, source = load_budget_vs_actual(args.source), f"`{Path(args.source).name}`"
    else:
        df, source = generate_gl(), "the built-in generator"
    period = args.period or latest_period(df)
    pack = build_month_end_pack(period, df=df, client=get_client(prefer_offline=args.offline), source=source)
    Path(args.out).write_text(pack.markdown, encoding="utf-8")
    print(
        f"wrote {args.out}  model={pack.model}  anomalies={pack.anomalies_found}  "
        f"grounded={pack.commentary_grounded and pack.chain_grounded}  cost=€{pack.cost_eur:.4f}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
