#!/usr/bin/env python3
"""Evaluate actual rover drive performance from recorded telemetry."""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable


@dataclass
class Sample:
    wall_time_sec: float
    phase: str
    cmd_vx: float
    cmd_wz: float
    odom_stamp_sec: float | None
    odom_x: float | None
    odom_y: float | None
    odom_yaw: float | None
    odom_vx: float | None
    odom_wz: float | None


def parse_float(value: str | None) -> float | None:
    if value is None or value == "":
        return None
    try:
        parsed = float(value)
    except ValueError:
        return None
    if not math.isfinite(parsed):
        return None
    return parsed


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def load_samples(path: Path) -> list[Sample]:
    with path.open("r", encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        samples: list[Sample] = []
        for row in reader:
            wall_time = parse_float(row.get("wall_time_sec"))
            if wall_time is None:
                continue
            samples.append(
                Sample(
                    wall_time_sec=wall_time,
                    phase=row.get("phase", ""),
                    cmd_vx=parse_float(row.get("cmd_linear_x")) or 0.0,
                    cmd_wz=parse_float(row.get("cmd_angular_z")) or 0.0,
                    odom_stamp_sec=parse_float(row.get("odom_stamp_sec")),
                    odom_x=parse_float(row.get("odom_x")),
                    odom_y=parse_float(row.get("odom_y")),
                    odom_yaw=parse_float(row.get("odom_yaw")),
                    odom_vx=parse_float(row.get("odom_vx")),
                    odom_wz=parse_float(row.get("odom_wz")),
                )
            )
    if not samples:
        raise SystemExit(f"telemetry has no usable samples: {path}")
    return samples


def normalize_angle(angle: float) -> float:
    while angle > math.pi:
        angle -= 2.0 * math.pi
    while angle < -math.pi:
        angle += 2.0 * math.pi
    return angle


def median(values: Iterable[float | None]) -> float | None:
    clean_values = [value for value in values if value is not None and math.isfinite(value)]
    if not clean_values:
        return None
    return float(statistics.median(clean_values))


def mean(values: Iterable[float | None]) -> float | None:
    clean_values = [value for value in values if value is not None and math.isfinite(value)]
    if not clean_values:
        return None
    return float(statistics.fmean(clean_values))


def clean(value: Any) -> Any:
    if isinstance(value, float):
        if not math.isfinite(value):
            return None
        return round(value, 6)
    if isinstance(value, dict):
        return {key: clean(item) for key, item in value.items()}
    if isinstance(value, list):
        return [clean(item) for item in value]
    return value


def groups_by_contiguous_phase(samples: list[Sample]) -> list[tuple[str, list[Sample]]]:
    groups: list[tuple[str, list[Sample]]] = []
    for sample in samples:
        if not groups or groups[-1][0] != sample.phase:
            groups.append((sample.phase, [sample]))
        else:
            groups[-1][1].append(sample)
    return groups


def unique_odom_samples(samples: list[Sample]) -> list[Sample]:
    unique: list[Sample] = []
    last_stamp: float | None = None
    for sample in samples:
        if sample.odom_x is None or sample.odom_y is None or sample.odom_yaw is None:
            continue
        if sample.odom_stamp_sec is not None and sample.odom_stamp_sec == last_stamp:
            continue
        unique.append(sample)
        if sample.odom_stamp_sec is not None:
            last_stamp = sample.odom_stamp_sec
    return unique


def tail_window(samples: list[Sample], fraction: float = 0.25) -> list[Sample]:
    if not samples:
        return []
    count = max(3, int(math.ceil(len(samples) * fraction)))
    return samples[-min(count, len(samples)) :]


def path_length(samples: list[Sample]) -> float | None:
    odom = unique_odom_samples(samples)
    if len(odom) < 2:
        return None
    total = 0.0
    for previous, current in zip(odom, odom[1:]):
        step = math.hypot((current.odom_x or 0.0) - (previous.odom_x or 0.0), (current.odom_y or 0.0) - (previous.odom_y or 0.0))
        if step < 1.0:
            total += step
    return total


def phase_displacement(samples: list[Sample]) -> float | None:
    odom = unique_odom_samples(samples)
    if len(odom) < 2:
        return None
    first = odom[0]
    last = odom[-1]
    return math.hypot((last.odom_x or 0.0) - (first.odom_x or 0.0), (last.odom_y or 0.0) - (first.odom_y or 0.0))


def phase_yaw_delta(samples: list[Sample]) -> float | None:
    odom = unique_odom_samples(samples)
    if len(odom) < 2 or odom[0].odom_yaw is None or odom[-1].odom_yaw is None:
        return None
    return normalize_angle(odom[-1].odom_yaw - odom[0].odom_yaw)


def first_odom(samples: list[Sample]) -> Sample | None:
    return next((sample for sample in samples if sample.odom_x is not None and sample.odom_y is not None and sample.odom_yaw is not None), None)


def last_odom(samples: list[Sample]) -> Sample | None:
    return next((sample for sample in reversed(samples) if sample.odom_x is not None and sample.odom_y is not None and sample.odom_yaw is not None), None)


def command_mode(vx: float, wz: float) -> str:
    linear = abs(vx) >= 0.03
    angular = abs(wz) >= 0.03
    if not linear and not angular:
        return "stop"
    if linear and angular:
        return "ackermann"
    if linear:
        return "straight"
    return "spin"


def summarize_phase(label: str, samples: list[Sample]) -> dict[str, Any]:
    cmd_vx = median(sample.cmd_vx for sample in samples) or 0.0
    cmd_wz = median(sample.cmd_wz for sample in samples) or 0.0
    tail = tail_window(samples)
    steady_vx = median(sample.odom_vx for sample in tail)
    steady_wz = median(sample.odom_wz for sample in tail)
    mode = command_mode(cmd_vx, cmd_wz)
    phase = {
        "label": label,
        "mode": mode,
        "duration_sec": samples[-1].wall_time_sec - samples[0].wall_time_sec,
        "cmd_vx": cmd_vx,
        "cmd_wz": cmd_wz,
        "steady_vx_mps": steady_vx,
        "steady_wz_radps": steady_wz,
        "displacement_m": phase_displacement(samples),
        "yaw_delta_rad": phase_yaw_delta(samples),
        "path_length_m": path_length(samples),
    }
    if abs(cmd_vx) >= 0.03 and steady_vx is not None:
        phase["vx_gain"] = steady_vx / cmd_vx
        phase["vx_abs_error_mps"] = abs(steady_vx - cmd_vx)
    if abs(cmd_wz) >= 0.03 and steady_wz is not None:
        phase["wz_gain"] = steady_wz / cmd_wz
        phase["wz_abs_error_radps"] = abs(steady_wz - cmd_wz)
    if mode == "stop":
        phase["stop_drift_m"] = phase["displacement_m"]
        phase["stop_abs_yaw_drift_rad"] = None if phase["yaw_delta_rad"] is None else abs(phase["yaw_delta_rad"])
        phase["tail_abs_vx_mps"] = median(abs(sample.odom_vx) if sample.odom_vx is not None else None for sample in tail)
        phase["tail_abs_wz_radps"] = median(abs(sample.odom_wz) if sample.odom_wz is not None else None for sample in tail)
    return clean(phase)


def summarize_run(path: Path) -> dict[str, Any]:
    samples = load_samples(path)
    phases = [summarize_phase(label, phase_samples) for label, phase_samples in groups_by_contiguous_phase(samples)]
    first = first_odom(samples)
    last = last_odom(samples)
    stop_phases = [phase for phase in phases if phase.get("mode") == "stop"]
    active_vx_phases = [phase for phase in phases if abs(float(phase.get("cmd_vx", 0.0))) >= 0.03]
    active_wz_phases = [phase for phase in phases if abs(float(phase.get("cmd_wz", 0.0))) >= 0.03]

    final_displacement = None
    final_yaw_delta = None
    final_pose = None
    final_delta = None
    if first is not None and last is not None:
        dx = (last.odom_x or 0.0) - (first.odom_x or 0.0)
        dy = (last.odom_y or 0.0) - (first.odom_y or 0.0)
        final_displacement = math.hypot(dx, dy)
        final_yaw_delta = normalize_angle((last.odom_yaw or 0.0) - (first.odom_yaw or 0.0))
        final_pose = {"x": last.odom_x, "y": last.odom_y, "yaw": last.odom_yaw}
        final_delta = {"x": dx, "y": dy, "yaw": final_yaw_delta}

    return clean(
        {
            "run_id": path.parent.name,
            "telemetry": str(path),
            "sample_count": len(samples),
            "duration_sec": samples[-1].wall_time_sec - samples[0].wall_time_sec,
            "final_pose": final_pose,
            "final_delta": final_delta,
            "final_displacement_m": final_displacement,
            "final_yaw_delta_rad": final_yaw_delta,
            "path_length_m": path_length(samples),
            "median_vx_gain": median(phase.get("vx_gain") for phase in active_vx_phases),
            "median_wz_gain": median(phase.get("wz_gain") for phase in active_wz_phases),
            "mean_abs_vx_error_mps": mean(phase.get("vx_abs_error_mps") for phase in active_vx_phases),
            "mean_abs_wz_error_radps": mean(phase.get("wz_abs_error_radps") for phase in active_wz_phases),
            "total_stop_drift_m": sum(float(phase.get("stop_drift_m") or 0.0) for phase in stop_phases),
            "max_stop_drift_m": max((float(phase.get("stop_drift_m") or 0.0) for phase in stop_phases), default=None),
            "max_stop_yaw_drift_rad": max((float(phase.get("stop_abs_yaw_drift_rad") or 0.0) for phase in stop_phases), default=None),
            "final_stop_tail_abs_vx_mps": stop_phases[-1].get("tail_abs_vx_mps") if stop_phases else None,
            "final_stop_tail_abs_wz_radps": stop_phases[-1].get("tail_abs_wz_radps") if stop_phases else None,
            "phases": phases,
        }
    )


def scalar_values(runs: list[dict[str, Any]], key: str) -> list[float]:
    values: list[float] = []
    for run in runs:
        value = run.get(key)
        if isinstance(value, (int, float)) and math.isfinite(float(value)):
            values.append(float(value))
    return values


def summarize_values(values: list[float]) -> dict[str, Any]:
    if not values:
        return {"count": 0}
    med = statistics.median(values)
    stdev = statistics.stdev(values) if len(values) >= 2 else 0.0
    cv = None if abs(med) < 1e-9 else stdev / abs(med)
    return clean(
        {
            "count": len(values),
            "median": med,
            "mean": statistics.fmean(values),
            "min": min(values),
            "max": max(values),
            "stdev": stdev,
            "cv": cv,
        }
    )


def aggregate_runs(runs: list[dict[str, Any]]) -> dict[str, Any]:
    keys = [
        "final_displacement_m",
        "final_yaw_delta_rad",
        "path_length_m",
        "median_vx_gain",
        "median_wz_gain",
        "mean_abs_vx_error_mps",
        "mean_abs_wz_error_radps",
        "total_stop_drift_m",
        "max_stop_drift_m",
        "max_stop_yaw_drift_rad",
        "final_stop_tail_abs_vx_mps",
        "final_stop_tail_abs_wz_radps",
    ]
    final_x = [
        float(run["final_delta"]["x"])
        for run in runs
        if isinstance(run.get("final_delta"), dict) and isinstance(run["final_delta"].get("x"), (int, float))
    ]
    final_y = [
        float(run["final_delta"]["y"])
        for run in runs
        if isinstance(run.get("final_delta"), dict) and isinstance(run["final_delta"].get("y"), (int, float))
    ]
    repeatability: dict[str, Any] = {}
    if final_x and final_y and len(final_x) == len(final_y):
        center_x = statistics.median(final_x)
        center_y = statistics.median(final_y)
        radii = [math.hypot(x - center_x, y - center_y) for x, y in zip(final_x, final_y)]
        repeatability = {
            "final_delta_center_x_m": clean(center_x),
            "final_delta_center_y_m": clean(center_y),
            "final_delta_radius_m": summarize_values(radii),
        }
    return {
        "run_count": len(runs),
        "metrics": {key: summarize_values(scalar_values(runs, key)) for key in keys},
        "phase_metrics": aggregate_phase_metrics(runs),
        "repeatability": repeatability,
    }


def aggregate_phase_metrics(runs: list[dict[str, Any]]) -> dict[str, Any]:
    phase_values: dict[str, dict[str, list[float]]] = {}
    keys = [
        "duration_sec",
        "displacement_m",
        "yaw_delta_rad",
        "path_length_m",
        "vx_gain",
        "wz_gain",
        "vx_abs_error_mps",
        "wz_abs_error_radps",
        "stop_drift_m",
        "stop_abs_yaw_drift_rad",
        "tail_abs_vx_mps",
        "tail_abs_wz_radps",
    ]
    for run in runs:
        for phase in run.get("phases", []):
            label = str(phase.get("label", "unknown"))
            values = phase_values.setdefault(label, {key: [] for key in keys})
            for key in keys:
                value = phase.get(key)
                if isinstance(value, (int, float)) and math.isfinite(float(value)):
                    values[key].append(float(value))
    return {
        label: {key: summarize_values(values) for key, values in metrics.items() if values}
        for label, metrics in phase_values.items()
    }


def accepted_telemetry_from_aggregate(path: Path) -> list[Path]:
    aggregate = load_json(path)
    telemetry_paths: list[Path] = []
    for run in aggregate.get("accepted_runs", []):
        analysis_path = Path(run["analysis_path"])
        analysis = load_json(analysis_path)
        telemetry_paths.append(Path(analysis["telemetry"]))
    return telemetry_paths


def fmt_metric(metrics: dict[str, Any], key: str, field: str = "median") -> str:
    value = metrics.get(key, {}).get(field)
    if value is None:
        return "-"
    if isinstance(value, float):
        return f"{value:.3f}"
    return str(value)


def write_markdown(path: Path, report: dict[str, Any]) -> None:
    metrics = report["aggregate"]["metrics"]
    repeatability = report["aggregate"].get("repeatability", {})
    radius = repeatability.get("final_delta_radius_m", {})
    lines = [
        "# Stage 3 Drive Performance Evaluation",
        "",
        f"- Variant: `{report['variant']}`",
        f"- Run count: {report['aggregate']['run_count']}",
        "",
        "## Aggregate Metrics",
        "",
        "| metric | median | min | max | CV |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    rows = [
        ("final displacement (m)", "final_displacement_m"),
        ("final yaw delta (rad)", "final_yaw_delta_rad"),
        ("path length (m)", "path_length_m"),
        ("vx gain", "median_vx_gain"),
        ("wz gain", "median_wz_gain"),
        ("mean abs vx error (m/s)", "mean_abs_vx_error_mps"),
        ("mean abs wz error (rad/s)", "mean_abs_wz_error_radps"),
        ("total stop drift (m)", "total_stop_drift_m"),
        ("max stop drift (m)", "max_stop_drift_m"),
        ("max stop yaw drift (rad)", "max_stop_yaw_drift_rad"),
        ("final stop abs vx (m/s)", "final_stop_tail_abs_vx_mps"),
        ("final stop abs wz (rad/s)", "final_stop_tail_abs_wz_radps"),
    ]
    for label, key in rows:
        lines.append(
            f"| {label} | {fmt_metric(metrics, key)} | {fmt_metric(metrics, key, 'min')} | "
            f"{fmt_metric(metrics, key, 'max')} | {fmt_metric(metrics, key, 'cv')} |"
        )
    lines.extend(
        [
            "",
            "## Repeatability",
            "",
            f"- Final delta center: x=`{repeatability.get('final_delta_center_x_m', '-')}`, y=`{repeatability.get('final_delta_center_y_m', '-')}`",
            f"- Final delta radius median: `{radius.get('median', '-')}` m",
            f"- Final delta radius max: `{radius.get('max', '-')}` m",
            "",
            "## Per-Run Summary",
            "",
            "| run | final displacement | path length | vx gain | wz gain | total stop drift |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for run in report["runs"]:
        lines.append(
            "| {run} | {disp} | {path_len} | {vx_gain} | {wz_gain} | {stop_drift} |".format(
                run=run["run_id"],
                disp=run.get("final_displacement_m"),
                path_len=run.get("path_length_m"),
                vx_gain=run.get("median_vx_gain"),
                wz_gain=run.get("median_wz_gain"),
                stop_drift=run.get("total_stop_drift_m"),
            )
        )
    phase_metrics = report["aggregate"].get("phase_metrics", {})
    if phase_metrics:
        lines.extend(
            [
                "",
                "## Phase Metrics",
                "",
                "| phase | displacement | yaw delta | vx gain | wz gain | stop drift |",
                "| --- | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for phase, metrics in phase_metrics.items():
            lines.append(
                "| {phase} | {disp} | {yaw} | {vx_gain} | {wz_gain} | {stop_drift} |".format(
                    phase=phase,
                    disp=fmt_metric(metrics, "displacement_m"),
                    yaw=fmt_metric(metrics, "yaw_delta_rad"),
                    vx_gain=fmt_metric(metrics, "vx_gain"),
                    wz_gain=fmt_metric(metrics, "wz_gain"),
                    stop_drift=fmt_metric(metrics, "stop_drift_m"),
                )
            )
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--telemetry", type=Path, nargs="*", help="telemetry.csv files to evaluate")
    parser.add_argument(
        "--aggregate",
        type=Path,
        default=Path("/home/soojik/isaacsim/rover_test_harness/runs/stage1_flat_grid_aggregate.json"),
    )
    parser.add_argument("--variant", default="current_open_loop_flat_grid")
    parser.add_argument(
        "--out-json",
        type=Path,
        default=Path("/home/soojik/isaacsim/rover_test_harness/runs/stage3_drive_performance_current.json"),
    )
    parser.add_argument(
        "--out-md",
        type=Path,
        default=Path("/home/soojik/isaacsim/rover_test_harness/runs/stage3_drive_performance_current.md"),
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    telemetry_paths = args.telemetry if args.telemetry else accepted_telemetry_from_aggregate(args.aggregate)
    if not telemetry_paths:
        raise SystemExit("no telemetry files to evaluate")
    runs = [summarize_run(path) for path in telemetry_paths]
    report = {
        "variant": args.variant,
        "telemetry_files": [str(path) for path in telemetry_paths],
        "aggregate": aggregate_runs(runs),
        "runs": runs,
    }
    args.out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    write_markdown(args.out_md, report)
    print(json.dumps(report["aggregate"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
