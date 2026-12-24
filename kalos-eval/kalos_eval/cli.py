"""CLI entrypoint for kalos-eval."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .report import compare_scorecards, write_scorecard
from .runner import run_suite, validate_suite


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="kalos-eval",
        description="Run batch evaluation task suites against kalos-engine.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_val = sub.add_parser("validate", help="Validate suite YAML and fixture paths.")
    p_val.add_argument("suite", type=Path, help="Path to suite YAML file.")

    p_run = sub.add_parser("run", help="Run a task suite in http, asgi, or dry-run mode.")
    p_run.add_argument("suite", type=Path, help="Path to suite YAML file.")
    p_run.add_argument("--mode", choices=["http", "asgi", "dry-run"], default="dry-run")
    p_run.add_argument("--engine", default="http://127.0.0.1:8050", help="Base URL of kalos-engine (http mode).")
    p_run.add_argument("--out", type=Path, default=Path("runs/latest"), help="Output directory for scorecards.")

    p_cmp = sub.add_parser("compare", help="Compare candidate scorecard.json against a baseline.")
    p_cmp.add_argument("baseline", type=Path)
    p_cmp.add_argument("candidate", type=Path)

    args = parser.parse_args(argv)

    if args.command == "validate":
        errors = validate_suite(args.suite)
        if errors:
            for err in errors:
                print(f"ERROR: {err}", file=sys.stderr)
            return 1
        print(f"OK: {args.suite} is valid.")
        return 0

    if args.command == "run":
        errors = validate_suite(args.suite)
        if errors:
            for err in errors:
                print(f"ERROR: {err}", file=sys.stderr)
            return 1
        result = run_suite(args.suite, engine_url=args.engine, mode=args.mode)
        json_path, md_path = write_scorecard(result, args.out)
        print(
            f"{result.run_mode.upper()}: {result.passed_tasks}/{result.total_tasks} passed "
            f"({result.duration_ms:.1f} ms) -> {json_path}, {md_path}"
        )
        return 0 if result.failed_tasks == 0 else 1

    if args.command == "compare":
        diff = compare_scorecards(args.baseline, args.candidate)
        print(json.dumps(diff, indent=2))
        return 0 if diff["ok"] else 1

    return 2
