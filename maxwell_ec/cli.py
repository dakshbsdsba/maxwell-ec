"""Command line entry point for the Maxwell's demon project."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from . import experiments


def build_parser() -> argparse.ArgumentParser:
    """Return the argument parser."""
    parser = argparse.ArgumentParser(
        description=(
            "Run the Szilard engine, Brownian ratchet, or volatility "
            "harvesting experiment."
        )
    )
    parser.add_argument(
        "command",
        choices=("szilard", "ratchet", "portfolio", "all"),
        help="experiment to run",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("results"),
        help="directory for figures and summary.json",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the requested experiment and print the summary."""
    args = build_parser().parse_args(argv)
    args.output.mkdir(parents=True, exist_ok=True)
    if args.command == "szilard":
        summary = {"szilard": experiments.run_szilard(args.output)}
    elif args.command == "ratchet":
        summary = {"ratchet": experiments.run_ratchet(args.output)}
    elif args.command == "portfolio":
        summary = {"portfolio": experiments.run_portfolio(args.output)}
    else:
        summary = experiments.run_all(args.output)
    print(json.dumps(summary, indent=2))
    return 0
