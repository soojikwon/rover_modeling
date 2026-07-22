#!/usr/bin/env python3
"""Aggregate full-stack batch results using profile summary as the success source."""

from __future__ import annotations

import argparse
import json
import math
from collections import defaultdict
from pathlib import Path
from statistics import mean, median, stdev
from typing import Any


METRICS = [
    "time_to_goal_sim_sec",
    "final_position_error_m",
    "final_yaw_error_rad",
    "trajectory_end_error_m",
    "trajectory_yaw_error_rad",
    "path_efficiency",
    "mean_abs_cmd_v",
    "mean_abs_cmd_w",
    "stop_drift_m",
    "stop_yaw_drift_rad",
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--progress", type=Path, required=True)
    parser.add_argument("--out-json", type=Path, required=True)
    parser.add_argument("--out-md", type=Path, required=True)
    return parser.parse_args()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def angle_error(a: float, b: float) -> float:
    return abs(math.atan2(math.sin(a - b), math.cos(a - b)))


def summarize(values: list[float]) -> dict[str, float | int | None]:
    if not values:
        return {"count": 0, "mean": None, "median": None, "stdev": None, "min": None, "max": None}
    return {
        "count": len(values),
        "mean": mean(values),
        "median": median(values),
        "stdev": stdev(values) if len(values) >= 2 else 0.0,
        "min": min(values),
        "max": max(values),
    }


def load_trial(record: dict[str, Any]) -> dict[str, Any] | None:
    # A profile that ran to completion but did not reach its goal is recorded by
    # the batch runner as ``failed``.  Keep those performance results in the
    # denominator; infrastructure failures are still excluded because they do
    # not produce both result files below.
    if record.get("status") not in {"completed", "failed"} or not record.get("run_dir"):
        return None
    run_dir = Path(record["run_dir"])
    summary_path = run_dir / "summary.json"
    performance_path = run_dir / "goal_performance.json"
    if not summary_path.exists() or not performance_path.exists():
        return None
    profile_summary = load_json(summary_path)
    performance = load_json(performance_path)
    goal = profile_summary.get("goal") or {}
    final_odom = profile_summary.get("final_odom") or {}
    position_error = None
    yaw_error = None
    if all(key in goal for key in ("x", "y")) and all(key in final_odom for key in ("x", "y")):
        position_error = math.hypot(float(final_odom["x"]) - float(goal["x"]), float(final_odom["y"]) - float(goal["y"]))
    if "yaw" in goal and "yaw" in final_odom:
        yaw_error = angle_error(float(final_odom["yaw"]), float(goal["yaw"]))

    trajectory = next((phase for phase in performance.get("phases", []) if phase.get("mode") == "trajectory"), {})
    stop = next((phase for phase in performance.get("phases", []) if phase.get("label") == "stop_final"), {})
    metrics = {
        "time_to_goal_sim_sec": profile_summary.get("reached_goal_sim_sec"),
        "final_position_error_m": position_error,
        "final_yaw_error_rad": yaw_error,
        "trajectory_end_error_m": trajectory.get("goal_position_error_m"),
        "trajectory_yaw_error_rad": trajectory.get("goal_yaw_error_rad"),
        "path_efficiency": trajectory.get("path_efficiency"),
        "mean_abs_cmd_v": trajectory.get("mean_abs_cmd_v"),
        "mean_abs_cmd_w": trajectory.get("mean_abs_cmd_w"),
        "stop_drift_m": stop.get("stop_drift_m"),
        "stop_yaw_drift_rad": stop.get("stop_yaw_drift_rad"),
    }
    return {
        "repetition": record["repetition"],
        "variant": record["variant"],
        "run_dir": str(run_dir),
        "reached_goal": profile_summary.get("reached_goal_sim_sec") is not None,
        "metrics": metrics,
    }


def fmt(value: Any, digits: int = 4) -> str:
    return "-" if value is None else f"{float(value):.{digits}f}"


def main() -> int:
    args = parse_args()
    progress = load_json(args.progress)
    trials = [trial for record in progress.get("records", []) if (trial := load_trial(record)) is not None]
    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for trial in trials:
        groups[trial["variant"]].append(trial)

    variants = []
    for label, group in sorted(groups.items()):
        metric_summary = {}
        for metric in METRICS:
            values = [float(value) for trial in group if (value := trial["metrics"].get(metric)) is not None]
            metric_summary[metric] = summarize(values)
        success_count = sum(trial["reached_goal"] for trial in group)
        variants.append(
            {
                "variant": label,
                "trial_count": len(group),
                "success_count": success_count,
                "success_rate": success_count / len(group) if group else 0.0,
                "metrics": metric_summary,
            }
        )

    output = {
        "batch_id": progress["batch_id"],
        "progress": str(args.progress.resolve()),
        "valid_trial_count": len(trials),
        "variants": variants,
        "trials": trials,
    }
    args.out_json.parent.mkdir(parents=True, exist_ok=True)
    args.out_json.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")

    lines = [
        f"# Full-stack validation summary: {progress['batch_id']}",
        "",
        "성공 여부는 `summary.json`의 `reached_goal_sim_sec`를 기준으로 한다.",
        "",
        "| variant | success | t_goal median [s] | final error median [m] | final yaw median [rad] | stop drift median [m] | mean abs cmd w median |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for variant in variants:
        metrics = variant["metrics"]
        lines.append(
            f"| {variant['variant']} | {variant['success_count']}/{variant['trial_count']} | "
            f"{fmt(metrics['time_to_goal_sim_sec']['median'])} | "
            f"{fmt(metrics['final_position_error_m']['median'])} | "
            f"{fmt(metrics['final_yaw_error_rad']['median'])} | "
            f"{fmt(metrics['stop_drift_m']['median'])} | "
            f"{fmt(metrics['mean_abs_cmd_w']['median'])} |"
        )
    lines.extend(["", "## 상세 통계", ""])
    for variant in variants:
        lines.extend([f"### {variant['variant']}", "", "| metric | mean | median | stdev | min | max |", "| --- | ---: | ---: | ---: | ---: | ---: |"])
        for metric in METRICS:
            stats = variant["metrics"][metric]
            lines.append(
                f"| {metric} | {fmt(stats['mean'])} | {fmt(stats['median'])} | "
                f"{fmt(stats['stdev'])} | {fmt(stats['min'])} | {fmt(stats['max'])} |"
            )
        lines.append("")
    args.out_md.write_text("\n".join(lines), encoding="utf-8")
    print(json.dumps(output, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
