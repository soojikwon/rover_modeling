#!/usr/bin/env python3
"""Evaluate goal-reaching performance from mpc_closed_loop_profile telemetry."""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class PhaseSpec:
    label: str
    mode: str
    length: float = 0.0
    lateral_offset: float = 0.0
    end_lateral_offset: float = 0.0
    yaw_delta: float = 0.0
    goal_tolerance: float = 0.08


REFINED_STAGE3 = [
    PhaseSpec("settle_stop", "stop"),
    PhaseSpec("straight_tracking", "trajectory", length=1.2),
    PhaseSpec("stop_after_straight", "stop"),
    PhaseSpec("curve_left", "trajectory", length=1.0, lateral_offset=0.30, yaw_delta=0.35),
    PhaseSpec("stop_after_curve_left", "stop"),
    PhaseSpec("curve_right", "trajectory", length=1.0, lateral_offset=-0.30, yaw_delta=-0.35),
    PhaseSpec("stop_final", "stop"),
]

STRAIGHT_CHARACTERIZATION = [
    PhaseSpec("settle_stop", "stop"),
    PhaseSpec("straight_low", "trajectory", length=0.8),
    PhaseSpec("stop_after_low", "stop"),
    PhaseSpec("straight_mid", "trajectory", length=1.2),
    PhaseSpec("stop_after_mid", "stop"),
    PhaseSpec("straight_high", "trajectory", length=1.6),
    PhaseSpec("stop_final", "stop"),
]

DIAGONAL_GOAL_10M = [
    PhaseSpec("settle_stop", "stop"),
    PhaseSpec("diagonal_goal_10m", "trajectory", length=10.0, end_lateral_offset=10.0, yaw_delta=math.pi / 4.0, goal_tolerance=0.75),
    PhaseSpec("stop_final", "stop"),
]

SHORT_GOAL_5M = [
    PhaseSpec("settle_stop", "stop"),
    PhaseSpec("short_goal_5m", "trajectory", length=5.0, end_lateral_offset=5.0, yaw_delta=math.pi / 4.0, goal_tolerance=0.50),
    PhaseSpec("stop_final", "stop"),
]

TURN_GOAL_2X8 = [
    PhaseSpec("settle_stop", "stop"),
    PhaseSpec("turn_goal_2x8", "trajectory", length=2.0, end_lateral_offset=8.0, yaw_delta=math.atan2(8.0, 2.0), goal_tolerance=0.55),
    PhaseSpec("stop_final", "stop"),
]

TURN_GOAL_0X8 = [
    PhaseSpec("settle_stop", "stop"),
    PhaseSpec("turn_goal_0x8", "trajectory", length=0.0, end_lateral_offset=8.0, yaw_delta=math.pi / 2.0, goal_tolerance=0.60),
    PhaseSpec("stop_final", "stop"),
]

TURN_GOAL_2X8_RIGHT = [
    PhaseSpec("settle_stop", "stop"),
    PhaseSpec("turn_goal_2x8_right", "trajectory", length=2.0, end_lateral_offset=-8.0, yaw_delta=math.atan2(-8.0, 2.0), goal_tolerance=0.55),
    PhaseSpec("stop_final", "stop"),
]

TURN_GOAL_0X8_RIGHT = [
    PhaseSpec("settle_stop", "stop"),
    PhaseSpec("turn_goal_0x8_right", "trajectory", length=0.0, end_lateral_offset=-8.0, yaw_delta=-math.pi / 2.0, goal_tolerance=0.60),
    PhaseSpec("stop_final", "stop"),
]


def parse_float(value: str | None) -> float | None:
    if value is None or value == "":
        return None
    try:
        parsed = float(value)
    except ValueError:
        return None
    return parsed if math.isfinite(parsed) else None


def normalize_angle(angle: float) -> float:
    while angle > math.pi:
        angle -= 2.0 * math.pi
    while angle < -math.pi:
        angle += 2.0 * math.pi
    return angle


def load_rows(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            parsed = dict(row)
            for key in [
                "wall_time_sec",
                "cmd_linear_x",
                "cmd_angular_z",
                "odom_stamp_sec",
                "odom_x",
                "odom_y",
                "odom_yaw",
                "odom_vx",
                "odom_wz",
            ]:
                parsed[key] = parse_float(row.get(key))
            rows.append(parsed)
    return rows


def phase_groups(rows: list[dict[str, Any]]) -> list[tuple[str, list[dict[str, Any]]]]:
    groups: list[tuple[str, list[dict[str, Any]]]] = []
    for row in rows:
        phase = str(row.get("phase") or "unknown")
        if not groups or groups[-1][0] != phase:
            groups.append((phase, [row]))
        else:
            groups[-1][1].append(row)
    return groups


def odom_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    result = [
        row
        for row in rows
        if isinstance(row.get("odom_x"), float)
        and isinstance(row.get("odom_y"), float)
        and isinstance(row.get("odom_yaw"), float)
    ]
    unique: list[dict[str, Any]] = []
    last_stamp: float | None = None
    for row in result:
        stamp = row.get("odom_stamp_sec")
        if isinstance(stamp, float) and stamp == last_stamp:
            continue
        unique.append(row)
        if isinstance(stamp, float):
            last_stamp = stamp
    return unique


def path_length(rows: list[dict[str, Any]]) -> float | None:
    odom = odom_rows(rows)
    if len(odom) < 2:
        return None
    total = 0.0
    for prev, cur in zip(odom, odom[1:]):
        step = math.hypot(float(cur["odom_x"]) - float(prev["odom_x"]), float(cur["odom_y"]) - float(prev["odom_y"]))
        if step < 1.0:
            total += step
    return total


def mean_abs(rows: list[dict[str, Any]], key: str) -> float | None:
    values = [abs(float(row[key])) for row in rows if isinstance(row.get(key), float)]
    if not values:
        return None
    return statistics.fmean(values)


def phase_specs_for(scenario: str, groups: list[tuple[str, list[dict[str, Any]]]]) -> dict[str, PhaseSpec]:
    if scenario == "refined_stage3":
        specs = REFINED_STAGE3
    elif scenario == "straight_characterization":
        specs = STRAIGHT_CHARACTERIZATION
    elif scenario == "diagonal_goal_10m":
        specs = DIAGONAL_GOAL_10M
    elif scenario == "short_goal_5m":
        specs = SHORT_GOAL_5M
    elif scenario == "turn_goal_2x8":
        specs = TURN_GOAL_2X8
    elif scenario == "turn_goal_0x8":
        specs = TURN_GOAL_0X8
    elif scenario == "turn_goal_2x8_right":
        specs = TURN_GOAL_2X8_RIGHT
    elif scenario == "turn_goal_0x8_right":
        specs = TURN_GOAL_0X8_RIGHT
    else:
        # The simple scenario is configured from CLI in the profile script. For
        # post-hoc evaluation, infer the common defaults.
        specs = [PhaseSpec(groups[0][0], "trajectory", length=1.0, lateral_offset=0.25, yaw_delta=0.35)] if groups else []
    return {spec.label: spec for spec in specs}


def goal_from_start(start: dict[str, Any], spec: PhaseSpec) -> dict[str, float]:
    x = float(start["odom_x"])
    y = float(start["odom_y"])
    yaw = float(start["odom_yaw"])
    cos_yaw = math.cos(yaw)
    sin_yaw = math.sin(yaw)
    # lateral_offset is a temporary sinusoidal curve offset; end_lateral_offset
    # is a persistent goal displacement such as diagonal_goal_10m.
    goal_x = x + spec.length * cos_yaw - spec.end_lateral_offset * sin_yaw
    goal_y = y + spec.length * sin_yaw + spec.end_lateral_offset * cos_yaw
    goal_yaw = normalize_angle(yaw + spec.yaw_delta)
    return {"x": goal_x, "y": goal_y, "yaw": goal_yaw}


def summarize_trajectory_phase(label: str, rows: list[dict[str, Any]], spec: PhaseSpec) -> dict[str, Any]:
    odom = odom_rows(rows)
    if len(odom) < 2:
        return {"label": label, "mode": "trajectory", "valid": False}
    start = odom[0]
    end = odom[-1]
    goal = goal_from_start(start, spec)
    start_stamp = float(start["odom_stamp_sec"]) if isinstance(start.get("odom_stamp_sec"), float) else None
    best_goal_error = None
    time_to_goal = None
    goal_tolerance = spec.goal_tolerance
    for row in odom:
        error = math.hypot(float(row["odom_x"]) - goal["x"], float(row["odom_y"]) - goal["y"])
        if best_goal_error is None or error < best_goal_error:
            best_goal_error = error
        if time_to_goal is None and error <= goal_tolerance and start_stamp is not None:
            stamp = row.get("odom_stamp_sec")
            if isinstance(stamp, float):
                time_to_goal = stamp - start_stamp
    position_error = math.hypot(float(end["odom_x"]) - goal["x"], float(end["odom_y"]) - goal["y"])
    yaw_error = abs(normalize_angle(float(end["odom_yaw"]) - goal["yaw"]))
    length = path_length(rows)
    straight_distance = math.hypot(goal["x"] - float(start["odom_x"]), goal["y"] - float(start["odom_y"]))
    end_stamp = float(end["odom_stamp_sec"]) if isinstance(end.get("odom_stamp_sec"), float) else None
    return {
        "label": label,
        "mode": "trajectory",
        "valid": True,
        "goal": goal,
        "start": {"x": start["odom_x"], "y": start["odom_y"], "yaw": start["odom_yaw"]},
        "end": {"x": end["odom_x"], "y": end["odom_y"], "yaw": end["odom_yaw"]},
        "goal_position_error_m": position_error,
        "best_goal_position_error_m": best_goal_error,
        "goal_tolerance_m": goal_tolerance,
        "reached_goal": time_to_goal is not None,
        "time_to_goal_sim_sec": time_to_goal,
        "phase_duration_sim_sec": None if start_stamp is None or end_stamp is None else end_stamp - start_stamp,
        "goal_yaw_error_rad": yaw_error,
        "path_length_m": length,
        "path_efficiency": None if not length or length <= 1e-9 else straight_distance / length,
        "mean_abs_cmd_v": mean_abs(rows, "cmd_linear_x"),
        "mean_abs_cmd_w": mean_abs(rows, "cmd_angular_z"),
        "mean_abs_odom_vx": mean_abs(rows, "odom_vx"),
        "mean_abs_odom_wz": mean_abs(rows, "odom_wz"),
    }


def summarize_stop_phase(label: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    odom = odom_rows(rows)
    if len(odom) < 2:
        return {"label": label, "mode": "stop", "valid": False}
    start = odom[0]
    end = odom[-1]
    drift = math.hypot(float(end["odom_x"]) - float(start["odom_x"]), float(end["odom_y"]) - float(start["odom_y"]))
    yaw_drift = abs(normalize_angle(float(end["odom_yaw"]) - float(start["odom_yaw"])))
    return {
        "label": label,
        "mode": "stop",
        "valid": True,
        "stop_drift_m": drift,
        "stop_yaw_drift_rad": yaw_drift,
        "mean_abs_cmd_v": mean_abs(rows, "cmd_linear_x"),
        "mean_abs_cmd_w": mean_abs(rows, "cmd_angular_z"),
        "mean_abs_odom_vx": mean_abs(rows, "odom_vx"),
        "mean_abs_odom_wz": mean_abs(rows, "odom_wz"),
    }


def summarize_values(values: list[float]) -> dict[str, Any]:
    if not values:
        return {"count": 0}
    return {
        "count": len(values),
        "mean": round(statistics.fmean(values), 6),
        "median": round(statistics.median(values), 6),
        "min": round(min(values), 6),
        "max": round(max(values), 6),
    }


def clean(value: Any) -> Any:
    if isinstance(value, float):
        return round(value, 6) if math.isfinite(value) else None
    if isinstance(value, dict):
        return {key: clean(item) for key, item in value.items()}
    if isinstance(value, list):
        return [clean(item) for item in value]
    return value


def evaluate(path: Path, variant: str, scenario: str) -> dict[str, Any]:
    rows = load_rows(path)
    groups = phase_groups(rows)
    specs = phase_specs_for(scenario, groups)
    phases: list[dict[str, Any]] = []
    for label, phase_rows in groups:
        spec = specs.get(label)
        if spec is not None and spec.mode == "trajectory":
            phases.append(summarize_trajectory_phase(label, phase_rows, spec))
        else:
            phases.append(summarize_stop_phase(label, phase_rows))

    trajectory_phases = [phase for phase in phases if phase.get("mode") == "trajectory" and phase.get("valid")]
    stop_phases = [phase for phase in phases if phase.get("mode") == "stop" and phase.get("valid")]
    aggregate = {
        "trajectory_goal_position_error_m": summarize_values([float(p["goal_position_error_m"]) for p in trajectory_phases]),
        "trajectory_best_goal_position_error_m": summarize_values(
            [float(p["best_goal_position_error_m"]) for p in trajectory_phases if isinstance(p.get("best_goal_position_error_m"), (int, float))]
        ),
        "trajectory_time_to_goal_sim_sec": summarize_values(
            [float(p["time_to_goal_sim_sec"]) for p in trajectory_phases if isinstance(p.get("time_to_goal_sim_sec"), (int, float))]
        ),
        "trajectory_goal_yaw_error_rad": summarize_values([float(p["goal_yaw_error_rad"]) for p in trajectory_phases]),
        "trajectory_path_efficiency": summarize_values(
            [float(p["path_efficiency"]) for p in trajectory_phases if isinstance(p.get("path_efficiency"), (int, float))]
        ),
        "trajectory_mean_abs_cmd_w": summarize_values(
            [float(p["mean_abs_cmd_w"]) for p in trajectory_phases if isinstance(p.get("mean_abs_cmd_w"), (int, float))]
        ),
        "stop_drift_m": summarize_values([float(p["stop_drift_m"]) for p in stop_phases]),
        "stop_yaw_drift_rad": summarize_values([float(p["stop_yaw_drift_rad"]) for p in stop_phases]),
    }
    return clean({"variant": variant, "scenario": scenario, "telemetry": str(path), "aggregate": aggregate, "phases": phases})


def fmt(value: Any) -> str:
    if value is None:
        return "-"
    if isinstance(value, float):
        return f"{value:.6f}"
    return str(value)


def write_markdown(path: Path, report: dict[str, Any]) -> None:
    lines = [
        "# Goal Performance Evaluation",
        "",
        f"- Variant: `{report['variant']}`",
        f"- Scenario: `{report['scenario']}`",
        f"- Telemetry: `{report['telemetry']}`",
        "",
        "## Aggregate",
        "",
        "| metric | median | mean | min | max |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for key, values in report["aggregate"].items():
        lines.append(
            f"| `{key}` | {fmt(values.get('median'))} | {fmt(values.get('mean'))} | {fmt(values.get('min'))} | {fmt(values.get('max'))} |"
        )
    lines.extend(
        [
            "",
            "## Phases",
            "",
            "| phase | mode | position error | best error | reached | time to goal | yaw error | stop drift | stop yaw drift | mean cmd w |",
            "| --- | --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for phase in report["phases"]:
        lines.append(
            "| {label} | {mode} | {pos} | {best} | {reached} | {time_to_goal} | {yaw} | {drift} | {yaw_drift} | {cmd_w} |".format(
                label=phase.get("label"),
                mode=phase.get("mode"),
                pos=fmt(phase.get("goal_position_error_m")),
                best=fmt(phase.get("best_goal_position_error_m")),
                reached=phase.get("reached_goal", "-"),
                time_to_goal=fmt(phase.get("time_to_goal_sim_sec")),
                yaw=fmt(phase.get("goal_yaw_error_rad")),
                drift=fmt(phase.get("stop_drift_m")),
                yaw_drift=fmt(phase.get("stop_yaw_drift_rad")),
                cmd_w=fmt(phase.get("mean_abs_cmd_w")),
            )
        )
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--telemetry", required=True, type=Path)
    parser.add_argument("--variant", required=True)
    parser.add_argument(
        "--scenario",
        default="refined_stage3",
        choices=[
            "simple",
            "refined_stage3",
            "straight_characterization",
            "short_goal_5m",
            "diagonal_goal_10m",
            "turn_goal_2x8",
            "turn_goal_0x8",
            "turn_goal_2x8_right",
            "turn_goal_0x8_right",
        ],
    )
    parser.add_argument("--out-json", required=True, type=Path)
    parser.add_argument("--out-md", required=True, type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    report = evaluate(args.telemetry, args.variant, args.scenario)
    args.out_json.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    write_markdown(args.out_md, report)
    print(json.dumps(report["aggregate"], indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
