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
        choices=("szilard", "ratchet", "portfolio", "all", "ui"),
        help="experiment to run, or 'ui' for the local web interface",
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("results"),
        help="directory for figures and summary.json",
    )
    parser.add_argument(
        "--no-progress",
        action="store_true",
        help="disable the terminal progress bars and ETAs",
    )
    parser.add_argument(
        "--host",
        default="127.0.0.1",
        help="host for the web UI (default: loopback only)",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8765,
        help="port for the web UI",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    """Run the requested experiment and print the summary."""
    args = build_parser().parse_args(argv)
    if args.command == "ui":
        from .webapp import serve

        serve(args.host, args.port)
        return 0
    args.output.mkdir(parents=True, exist_ok=True)
    show_progress = not args.no_progress
    if args.command == "szilard":
        summary = {"szilard": experiments.run_szilard(args.output, show_progress)}
    elif args.command == "ratchet":
        summary = {"ratchet": experiments.run_ratchet(args.output, show_progress)}
    elif args.command == "portfolio":
        summary = {"portfolio": experiments.run_portfolio(args.output, show_progress)}
    else:
        summary = experiments.run_all(args.output, show_progress)
    print(json.dumps(summary, indent=2))
    return 0
