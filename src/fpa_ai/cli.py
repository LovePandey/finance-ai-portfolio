"""`fpa-ai demo` — build the month-end pack from synthetic data and write it to markdown."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .llm import get_client
from .report import build_month_end_pack


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="fpa-ai")
    sub = p.add_subparsers(dest="cmd", required=True)
    demo = sub.add_parser("demo", help="build a month-end pack from synthetic data")
    demo.add_argument("--period", default="2025-12", help="YYYY-MM, default 2025-12")
    demo.add_argument("--out", default="month_end_pack.md")
    demo.add_argument("--offline", action="store_true", help="skip the LLM even if a key is set")
    args = p.parse_args(argv)

    pack = build_month_end_pack(args.period, client=get_client(prefer_offline=args.offline))
    Path(args.out).write_text(pack.markdown, encoding="utf-8")
    print(
        f"wrote {args.out}  model={pack.model}  anomalies={pack.anomalies_found}  "
        f"grounded={pack.commentary_grounded and pack.chain_grounded}  cost=€{pack.cost_eur:.4f}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
