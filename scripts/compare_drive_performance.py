#!/usr/bin/env python3
"""Compare two drive performance reports."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
from typing import Any


LOWER_IS_BETTER = {
    "mean_abs_vx_error_mps",
    "mean_abs_wz_error_radps",
    "total_stop_drift_m",
    "max_stop_drift_m",
    "max_stop_yaw_drift_rad",
    "final_stop_tail_abs_vx_mps",
    "final_stop_tail_abs_wz_radps",
    "final_delta_radius_m",
}

CLOSER_TO_ONE_IS_BETTER = {
    "median_vx_gain",
    "median_wz_gain",
}

REFERENCE_ONLY = {
    "final_displacement_m",
    "final_yaw_delta_rad",
    "path_length_m",
}


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def metric_median(report: dict[str, Any], key: str) -> float | None:
    value = report.get("aggregate", {}).get("metrics", {}).get(key, {}).get("median")
    if isinstance(value, (int, float)) and math.isfinite(float(value)):
        return float(value)
    return None


def percent_change(before: float, after: float) -> float | None:
    if abs(before) < 1e-12:
        return None
    return (after - before) / abs(before) * 100.0


def improvement_for_metric(key: str, before: float, after: float) -> dict[str, Any]:
    delta = after - before
    pct = percent_change(before, after)
    if key in LOWER_IS_BETTER:
        improvement = before - after
        improvement_pct = None if abs(before) < 1e-12 else improvement / abs(before) * 100.0
        verdict = "improved" if improvement > 0.0 else "regressed" if improvement < 0.0 else "unchanged"
    elif key in CLOSER_TO_ONE_IS_BETTER:
        before_error = abs(1.0 - before)
        after_error = abs(1.0 - after)
        improvement = before_error - after_error
        improvement_pct = None if abs(before_error) < 1e-12 else improvement / abs(before_error) * 100.0
        verdict = "improved" if improvement > 0.0 else "regressed" if improvement < 0.0 else "unchanged"
    else:
        improvement = None
        improvement_pct = None
        verdict = "reference"
    return {
        "before": round(before, 6),
        "after": round(after, 6),
        "delta": round(delta, 6),
        "percent_change": None if pct is None else round(pct, 3),
        "improvement": None if improvement is None else round(improvement, 6),
        "improvement_percent": None if improvement_pct is None else round(improvement_pct, 3),
        "verdict": verdict,
    }


def final_delta_radius_median(report: dict[str, Any]) -> float | None:
    value = (
        report.get("aggregate", {})
        .get("repeatability", {})
        .get("final_delta_radius_m", {})
        .get("median")
    )
    if isinstance(value, (int, float)) and math.isfinite(float(value)):
        return float(value)
    return None


def compare(before: dict[str, Any], after: dict[str, Any]) -> dict[str, Any]:
    keys = sorted(LOWER_IS_BETTER | CLOSER_TO_ONE_IS_BETTER | REFERENCE_ONLY)
    metrics: dict[str, Any] = {}
    for key in keys:
        before_value = metric_median(before, key)
        after_value = metric_median(after, key)
        if before_value is None or after_value is None:
            continue
        metrics[key] = improvement_for_metric(key, before_value, after_value)

    before_radius = final_delta_radius_median(before)
    after_radius = final_delta_radius_median(after)
    if before_radius is not None and after_radius is not None:
        metrics["final_delta_radius_m"] = improvement_for_metric("final_delta_radius_m", before_radius, after_radius)

    return {
        "before_variant": before.get("variant"),
        "after_variant": after.get("variant"),
        "before_run_count": before.get("aggregate", {}).get("run_count"),
        "after_run_count": after.get("aggregate", {}).get("run_count"),
        "metrics": metrics,
    }


def fmt(value: Any) -> str:
    if value is None:
        return "-"
    if isinstance(value, float):
        return f"{value:.3f}"
    return str(value)


def write_markdown(path: Path, report: dict[str, Any]) -> None:
    lines = [
        "# Drive Performance Comparison",
        "",
        f"- Before: `{report.get('before_variant')}` ({report.get('before_run_count')} runs)",
        f"- After: `{report.get('after_variant')}` ({report.get('after_run_count')} runs)",
        "",
        "| metric | before | after | delta | improvement | verdict |",
        "| --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for key, values in report["metrics"].items():
        improvement = values.get("improvement_percent")
        improvement_text = "-" if improvement is None else f"{improvement:.1f}%"
        lines.append(
            "| {key} | {before} | {after} | {delta} | {improvement} | {verdict} |".format(
                key=key,
                before=fmt(values.get("before")),
                after=fmt(values.get("after")),
                delta=fmt(values.get("delta")),
                improvement=improvement_text,
                verdict=values.get("verdict"),
            )
        )
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before-json", required=True, type=Path)
    parser.add_argument("--after-json", required=True, type=Path)
    parser.add_argument(
        "--out-json",
        type=Path,
        default=Path("/home/soojik/isaacsim/rover_test_harness/runs/stage3_drive_performance_comparison.json"),
    )
    parser.add_argument(
        "--out-md",
        type=Path,
        default=Path("/home/soojik/isaacsim/rover_test_harness/runs/stage3_drive_performance_comparison.md"),
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    report = compare(load_json(args.before_json), load_json(args.after_json))
    args.out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    write_markdown(args.out_md, report)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
