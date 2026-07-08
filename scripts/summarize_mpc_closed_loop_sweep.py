#!/usr/bin/env python3
"""Aggregate and compare completed MPC closed-loop sweep runs."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def valid_telemetry(run_dir: Path) -> Path | None:
    telemetry = run_dir / "telemetry.csv"
    summary = run_dir / "summary.json"
    if not telemetry.exists() or not summary.exists():
        return None
    try:
        data = load_json(summary)
    except json.JSONDecodeError:
        return None
    if data.get("final_displacement_m") is None:
        return None
    line_count = sum(1 for _ in telemetry.open("r", encoding="utf-8"))
    if line_count < 100:
        return None
    return telemetry


def run_command(command: list[str]) -> None:
    print("[summarize]", " ".join(command))
    result = subprocess.run(command, check=False)
    if result.returncode != 0:
        raise SystemExit(result.returncode)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sweep-manifest", type=Path, required=True)
    parser.add_argument("--runs-dir", type=Path, default=Path("/home/soojik/isaacsim/rover_test_harness/runs"))
    parser.add_argument("--out-prefix", type=Path)
    parser.add_argument("--baseline-label", default="current")
    parser.add_argument("--min-valid", type=int, default=3)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    manifest = load_json(args.sweep_manifest)
    sweep_id = manifest.get("sweep_id") or args.sweep_manifest.stem
    out_prefix = args.out_prefix or args.runs_dir / f"sweep_{sweep_id}"
    evaluator = Path("/home/soojik/isaacsim/rover_test_harness/scripts/evaluate_drive_performance.py")
    comparator = Path("/home/soojik/isaacsim/rover_test_harness/scripts/compare_drive_performance.py")

    by_label: dict[str, list[Path]] = {}
    invalid: list[dict[str, Any]] = []
    for record in manifest.get("runs", []):
        label = record.get("variant_label")
        if not label:
            continue
        domain_id = record.get("ros_domain_id")
        pattern = f"*mpc_closed_loop_{manifest.get('scenario')}_{label}"
        candidates = []
        for run_dir in args.runs_dir.glob(pattern):
            trial_manifest = run_dir / "trial_manifest.json"
            if not trial_manifest.exists():
                continue
            trial_data = load_json(trial_manifest)
            if trial_data.get("ros_domain_id") == domain_id:
                candidates.append(run_dir)
        if not candidates:
            invalid.append({"label": label, "ros_domain_id": domain_id, "reason": "missing_run_dir"})
            continue
        telemetry = valid_telemetry(candidates[-1])
        if telemetry is None:
            invalid.append({"label": label, "ros_domain_id": domain_id, "run_dir": str(candidates[-1]), "reason": "invalid_telemetry"})
            continue
        by_label.setdefault(label, []).append(telemetry)

    reports: dict[str, Path] = {}
    summary = {
        "sweep_manifest": str(args.sweep_manifest),
        "valid_counts": {label: len(paths) for label, paths in by_label.items()},
        "invalid": invalid,
        "reports": {},
    }
    for label, telemetry_paths in sorted(by_label.items()):
        if len(telemetry_paths) < args.min_valid:
            print(f"[summarize] skip label={label}: valid={len(telemetry_paths)} < min_valid={args.min_valid}")
            continue
        out_json = Path(f"{out_prefix}_{label}.json")
        out_md = Path(f"{out_prefix}_{label}.md")
        command = [
            sys.executable,
            str(evaluator),
            "--variant",
            f"{sweep_id}_{label}",
            "--out-json",
            str(out_json),
            "--out-md",
            str(out_md),
            "--telemetry",
            *[str(path) for path in telemetry_paths],
        ]
        run_command(command)
        reports[label] = out_json
        summary["reports"][label] = {"json": str(out_json), "md": str(out_md)}

    baseline = reports.get(args.baseline_label)
    if baseline is not None:
        for label, report_json in sorted(reports.items()):
            if label == args.baseline_label:
                continue
            out_json = Path(f"{out_prefix}_{label}_vs_{args.baseline_label}.json")
            out_md = Path(f"{out_prefix}_{label}_vs_{args.baseline_label}.md")
            run_command(
                [
                    sys.executable,
                    str(comparator),
                    "--before-json",
                    str(baseline),
                    "--after-json",
                    str(report_json),
                    "--out-json",
                    str(out_json),
                    "--out-md",
                    str(out_md),
                ]
            )
            summary["reports"][f"{label}_vs_{args.baseline_label}"] = {"json": str(out_json), "md": str(out_md)}

    summary_path = Path(f"{out_prefix}_summary.json")
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(f"[summarize] wrote {summary_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
