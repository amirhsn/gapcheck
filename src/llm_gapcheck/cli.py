from __future__ import annotations

import argparse
import sys

from .io import RunFormatError, load_run
from .metrics import analyze
from .report import format_table, to_json


def parse_thresholds(value: str) -> list[float]:
    # "100,175,250" ms -> [0.1, 0.175, 0.25] seconds, sorted and unique
    try:
        values = sorted({float(part.strip()) / 1000.0 for part in value.split(",") if part.strip()})
    except ValueError as exc:
        raise argparse.ArgumentTypeError(
            "thresholds must be comma-separated milliseconds, e.g. 100,175,250"
        ) from exc
    if not values or any(v <= 0 for v in values):
        raise argparse.ArgumentTypeError("thresholds must be positive numbers in milliseconds")
    return values


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="llm-gapcheck", description="Do concurrent LLM streams stall at the same time?"
    )
    sub = parser.add_subparsers(dest="command", required=True)
    run = sub.add_parser("run", help="analyze one benchmark run JSON file")
    run.add_argument("file", help="path to a run JSON file (start_times, ttfts, itls, errors)")
    run.add_argument(
        "--threshold-ms",
        type=parse_thresholds,
        default=parse_thresholds("100,175,250"),
        help="comma-separated stall thresholds in milliseconds (default: 100,175,250)",
    )
    run.add_argument("--json", action="store_true", help="print JSON instead of a table")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        run = load_run(args.file)
    except RunFormatError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    results = analyze(run, args.threshold_ms)
    if not results or all(r.n_eligible == 0 for r in results):
        print("insufficient data")
        return 0
    print(to_json(results, run) if args.json else format_table(results, run))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
