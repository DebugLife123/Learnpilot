"""CLI for deterministic and real-provider structured-output probes."""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

from pydantic import ValidationError

from .baseline import generate_baseline_plan
from .catalog import ROOT, load_catalog, load_goal
from .provider import ProviderConfig, request_plan
from .schemas import validate_plan_against_catalog


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("baseline", "provider"), default="baseline")
    parser.add_argument("--goal-file", type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / "artifacts" / "stage-0" / "plan-probe.json")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    started = time.perf_counter()
    result: dict = {"mode": args.mode, "status": "failed"}
    exit_code = 1
    try:
        goal = load_goal(args.goal_file)
        catalog = load_catalog()
        usage: dict = {}
        if args.mode == "baseline":
            proposal = generate_baseline_plan(goal, catalog)
        else:
            proposal, usage = request_plan(ProviderConfig.from_environment(), goal, catalog)
        validate_plan_against_catalog(proposal, goal, catalog)
        result.update(status="succeeded", proposal=proposal.model_dump(), usage=usage)
        exit_code = 0
    except (OSError, ValueError, ValidationError, RuntimeError) as error:
        result["error"] = {"type": type(error).__name__, "message": str(error)}
    finally:
        result["duration_ms"] = round((time.perf_counter() - started) * 1000, 3)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        print(f"result_file={args.output}")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())

