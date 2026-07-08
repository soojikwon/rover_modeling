#!/usr/bin/env python3
"""Compare rover motion models against recorded telemetry."""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any


CURRENT_ACKERMANN_TO_SPIN_DELAY_SEC = 0.6707
CURRENT_SPIN_TO_ACKERMANN_DELAY_SEC = 0.6617
SPIN_SENSITIVITY = 100.0


@dataclass
class TelemetrySample:
    wall_time_sec: float
    phase: str
    cmd_vx: float
    cmd_wz: float
    odom_stamp_sec: float | None
    odom_x: float | None
    odom_y: float | None
    odom_yaw: float | None


@dataclass
class Pose:
    x: float
    y: float
    yaw: float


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


def load_samples(path: Path) -> list[TelemetrySample]:
    with path.open("r", encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        samples: list[TelemetrySample] = []
        for row in reader:
            wall_time = parse_float(row.get("wall_time_sec"))
            if wall_time is None:
                continue
            samples.append(
                TelemetrySample(
                    wall_time_sec=wall_time,
                    phase=row.get("phase", ""),
                    cmd_vx=parse_float(row.get("cmd_linear_x")) or 0.0,
                    cmd_wz=parse_float(row.get("cmd_angular_z")) or 0.0,
                    odom_stamp_sec=parse_float(row.get("odom_stamp_sec")),
                    odom_x=parse_float(row.get("odom_x")),
                    odom_y=parse_float(row.get("odom_y")),
                    odom_yaw=parse_float(row.get("odom_yaw")),
                )
            )
    if not samples:
        raise SystemExit(f"telemetry has no samples: {path}")
    return samples


def normalize_angle(angle: float) -> float:
    while angle > math.pi:
        angle -= 2.0 * math.pi
    while angle < -math.pi:
        angle += 2.0 * math.pi
    return angle


def mode_name(vx: float, wz: float) -> str:
    linear = abs(vx) >= 0.03
    angular = abs(wz) >= 0.03
    if not linear and not angular:
        return "stop"
    if not linear and angular:
        return "spin"
    if linear and angular:
        return "ackermann"
    return "straight"


def spin_weight(v: float) -> float:
    return math.exp(-SPIN_SENSITIVITY * v * v)


def current_transition_response(v_prev: float, v_curr: float, dt: float) -> float:
    spin_prev = spin_weight(v_prev)
    spin_curr = spin_weight(v_curr)
    ack_prev = 1.0 - spin_prev
    ack_curr = 1.0 - spin_curr
    ack_to_spin = ack_prev * spin_curr
    spin_to_ack = spin_prev * ack_curr
    steady = 1.0 - ack_to_spin - spin_to_ack
    ack_to_spin_response = dt / (dt + CURRENT_ACKERMANN_TO_SPIN_DELAY_SEC)
    spin_to_ack_response = dt / (dt + CURRENT_SPIN_TO_ACKERMANN_DELAY_SEC)
    return steady + ack_to_spin * ack_to_spin_response + spin_to_ack * spin_to_ack_response


def integrate(pose: Pose, vx: float, wz: float, dt: float) -> Pose:
    return Pose(
        x=pose.x + vx * math.cos(pose.yaw) * dt,
        y=pose.y + vx * math.sin(pose.yaw) * dt,
        yaw=normalize_angle(pose.yaw + wz * dt),
    )


def first_valid_odom(samples: list[TelemetrySample]) -> tuple[int, Pose]:
    for index, sample in enumerate(samples):
        if sample.odom_x is not None and sample.odom_y is not None and sample.odom_yaw is not None:
            return index, Pose(sample.odom_x, sample.odom_y, sample.odom_yaw)
    raise SystemExit("telemetry has no odom pose samples")


def command_at(samples: list[TelemetrySample], target_time: float, start_index: int) -> TelemetrySample:
    if target_time <= samples[start_index].wall_time_sec:
        return samples[start_index]
    lo = start_index
    hi = len(samples) - 1
    while lo <= hi:
        mid = (lo + hi) // 2
        if samples[mid].wall_time_sec <= target_time:
            lo = mid + 1
        else:
            hi = mid - 1
    return samples[max(start_index, hi)]


def candidate_delay_for_phase(phase: str, params: dict[str, Any], fallback: float) -> float:
    transitions = params.get("transition_wz_delay_by_mode_sec", {})
    if not isinstance(transitions, dict):
        return fallback
    if "spin_left_transition" in phase or "spin_right_transition" in phase:
        return float(transitions.get("ackermann_to_spin", fallback))
    if "spin_left_step" in phase or "spin_right_step" in phase:
        return float(transitions.get("stop_to_spin", fallback))
    if "stop_after_spin" in phase or phase == "stop_final":
        return float(transitions.get("spin_to_stop", fallback))
    return fallback


def should_compare(sample: TelemetrySample, last_stamp: float | None) -> bool:
    if sample.odom_x is None or sample.odom_y is None or sample.odom_yaw is None:
        return False
    if sample.odom_stamp_sec is None:
        return True
    return last_stamp is None or sample.odom_stamp_sec != last_stamp


def validate_telemetry(path: Path, candidate_params: dict[str, Any]) -> dict[str, Any]:
    samples = load_samples(path)
    start_index, initial_pose = first_valid_odom(samples)

    poses = {
        "baseline": Pose(initial_pose.x, initial_pose.y, initial_pose.yaw),
        "current": Pose(initial_pose.x, initial_pose.y, initial_pose.yaw),
        "candidate": Pose(initial_pose.x, initial_pose.y, initial_pose.yaw),
    }
    candidate_w = 0.0
    last_time = samples[start_index].wall_time_sec
    last_v_for_current = samples[start_index].cmd_vx
    last_odom_stamp: float | None = None
    phase_errors: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    model_errors: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))

    vx_delay = float(candidate_params.get("vx_command_delay_sec", 0.0))
    wz_delay = float(candidate_params.get("wz_command_delay_sec", 0.0))
    wz_tau = max(0.0, float(candidate_params.get("wz_time_constant_sec", 0.0)))
    vx_gain = float(candidate_params.get("steady_vx_gain", 1.0))
    wz_gain = float(candidate_params.get("steady_wz_gain", 1.0))

    for sample in samples[start_index + 1 :]:
        dt = sample.wall_time_sec - last_time
        last_time = sample.wall_time_sec
        if dt <= 0.0:
            continue
        dt = min(dt, 0.25)

        poses["baseline"] = integrate(poses["baseline"], sample.cmd_vx, sample.cmd_wz, dt)

        response = current_transition_response(last_v_for_current, sample.cmd_vx, dt)
        poses["current"] = integrate(poses["current"], sample.cmd_vx, sample.cmd_wz * response, dt)
        last_v_for_current = sample.cmd_vx

        delayed_v = command_at(samples, sample.wall_time_sec - vx_delay, start_index).cmd_vx
        phase_delay = candidate_delay_for_phase(sample.phase, candidate_params, wz_delay)
        delayed_w_sample = command_at(samples, sample.wall_time_sec - phase_delay, start_index)
        target_w = delayed_w_sample.cmd_wz * wz_gain
        if wz_tau > 1e-9:
            alpha = dt / (wz_tau + dt)
            candidate_w += alpha * (target_w - candidate_w)
        else:
            candidate_w = target_w
        poses["candidate"] = integrate(poses["candidate"], delayed_v * vx_gain, candidate_w, dt)

        if not should_compare(sample, last_odom_stamp):
            continue
        if sample.odom_stamp_sec is not None:
            last_odom_stamp = sample.odom_stamp_sec
        odom_pose = Pose(sample.odom_x or 0.0, sample.odom_y or 0.0, sample.odom_yaw or 0.0)
        for model, pose in poses.items():
            pos_error = math.hypot(pose.x - odom_pose.x, pose.y - odom_pose.y)
            yaw_error = abs(normalize_angle(pose.yaw - odom_pose.yaw))
            model_errors[model]["position_error_m"].append(pos_error)
            model_errors[model]["yaw_error_rad"].append(yaw_error)
            phase_errors[sample.phase][f"{model}_position_error_m"].append(pos_error)
            phase_errors[sample.phase][f"{model}_yaw_error_rad"].append(yaw_error)

    return {
        "telemetry": str(path),
        "sample_count": len(samples),
        "comparison_count": len(model_errors["baseline"]["position_error_m"]),
        "models": {
            model: summarize_errors(errors)
            for model, errors in model_errors.items()
        },
        "phase_metrics": summarize_phase_errors(phase_errors),
        "winner": pick_winner(model_errors),
    }


def rmse(values: list[float]) -> float | None:
    if not values:
        return None
    return math.sqrt(sum(value * value for value in values) / len(values))


def mean(values: list[float]) -> float | None:
    if not values:
        return None
    return statistics.fmean(values)


def clean(value: float | None) -> float | None:
    if value is None or not math.isfinite(value):
        return None
    return round(value, 6)


def summarize_errors(errors: dict[str, list[float]]) -> dict[str, Any]:
    pos = errors.get("position_error_m", [])
    yaw = errors.get("yaw_error_rad", [])
    return {
        "position_rmse_m": clean(rmse(pos)),
        "position_mean_m": clean(mean(pos)),
        "position_final_m": clean(pos[-1] if pos else None),
        "yaw_rmse_rad": clean(rmse(yaw)),
        "yaw_mean_rad": clean(mean(yaw)),
        "yaw_final_rad": clean(yaw[-1] if yaw else None),
    }


def summarize_phase_errors(phase_errors: dict[str, dict[str, list[float]]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for phase, values in phase_errors.items():
        result[phase] = {
            key: clean(rmse(metric_values))
            for key, metric_values in values.items()
            if key.endswith("_position_error_m") or key.endswith("_yaw_error_rad")
        }
    return result


def pick_winner(model_errors: dict[str, dict[str, list[float]]]) -> str | None:
    scores: dict[str, float] = {}
    for model, errors in model_errors.items():
        pos_rmse = rmse(errors.get("position_error_m", []))
        yaw_rmse = rmse(errors.get("yaw_error_rad", []))
        if pos_rmse is None or yaw_rmse is None:
            continue
        scores[model] = pos_rmse + yaw_rmse
    if not scores:
        return None
    return min(scores, key=scores.get)


def accepted_telemetry_from_aggregate(path: Path) -> list[Path]:
    aggregate = load_json(path)
    telemetry_paths: list[Path] = []
    for run in aggregate.get("accepted_runs", []):
        analysis_path = Path(run["analysis_path"])
        analysis = load_json(analysis_path)
        telemetry_paths.append(Path(analysis["telemetry"]))
    return telemetry_paths


def aggregate_validation(results: list[dict[str, Any]]) -> dict[str, Any]:
    combined: dict[str, dict[str, list[float]]] = defaultdict(lambda: defaultdict(list))
    winners: dict[str, int] = defaultdict(int)
    for result in results:
        if result.get("winner"):
            winners[str(result["winner"])] += 1
        for model, metrics in result["models"].items():
            for key, value in metrics.items():
                if isinstance(value, (int, float)) and math.isfinite(float(value)):
                    combined[model][key].append(float(value))
    return {
        "run_count": len(results),
        "winner_counts": dict(sorted(winners.items())),
        "models": {
            model: {
                key: {
                    "median": clean(statistics.median(values)),
                    "mean": clean(statistics.fmean(values)),
                    "min": clean(min(values)),
                    "max": clean(max(values)),
                }
                for key, values in metrics.items()
            }
            for model, metrics in combined.items()
        },
        "overall_winner": pick_aggregate_winner(combined),
    }


def pick_aggregate_winner(combined: dict[str, dict[str, list[float]]]) -> str | None:
    scores: dict[str, float] = {}
    for model, metrics in combined.items():
        pos = statistics.median(metrics.get("position_rmse_m", [])) if metrics.get("position_rmse_m") else None
        yaw = statistics.median(metrics.get("yaw_rmse_rad", [])) if metrics.get("yaw_rmse_rad") else None
        if pos is None or yaw is None:
            continue
        scores[model] = pos + yaw
    if not scores:
        return None
    return min(scores, key=scores.get)


def write_markdown(path: Path, report: dict[str, Any]) -> None:
    lines = [
        "# Stage 2 Offline Model Validation",
        "",
        "## Models",
        "",
        "- `baseline`: no delay, no gain compensation",
        "- `current`: current Ackermann/spin transition delay model",
        "- `candidate`: Stage 1 delay/gain candidate model",
        "",
        "## Aggregate Result",
        "",
        f"- Run count: {report['aggregate']['run_count']}",
        f"- Overall winner: `{report['aggregate'].get('overall_winner')}`",
        f"- Winner counts: `{report['aggregate'].get('winner_counts')}`",
        "",
        "| model | position RMSE median (m) | yaw RMSE median (rad) | position final median (m) | yaw final median (rad) |",
        "| --- | ---: | ---: | ---: | ---: |",
    ]
    for model, metrics in report["aggregate"]["models"].items():
        lines.append(
            "| {model} | {pos} | {yaw} | {pos_final} | {yaw_final} |".format(
                model=model,
                pos=format_metric(metrics, "position_rmse_m"),
                yaw=format_metric(metrics, "yaw_rmse_rad"),
                pos_final=format_metric(metrics, "position_final_m"),
                yaw_final=format_metric(metrics, "yaw_final_rad"),
            )
        )
    lines.extend(["", "## Per-Run Results", ""])
    for result in report["runs"]:
        lines.append(f"### `{Path(result['telemetry']).parent.name}`")
        lines.append("")
        lines.append(f"- Winner: `{result.get('winner')}`")
        lines.append(f"- Comparison samples: {result.get('comparison_count')}")
        lines.append("")
        lines.append("| model | position RMSE (m) | yaw RMSE (rad) | final position error (m) | final yaw error (rad) |")
        lines.append("| --- | ---: | ---: | ---: | ---: |")
        for model, metrics in result["models"].items():
            lines.append(
                "| {model} | {pos} | {yaw} | {pos_final} | {yaw_final} |".format(
                    model=model,
                    pos=metrics.get("position_rmse_m"),
                    yaw=metrics.get("yaw_rmse_rad"),
                    pos_final=metrics.get("position_final_m"),
                    yaw_final=metrics.get("yaw_final_rad"),
                )
            )
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def format_metric(metrics: dict[str, Any], key: str) -> Any:
    value = metrics.get(key, {}).get("median")
    return "-" if value is None else value


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--telemetry", type=Path, nargs="*", help="telemetry.csv files to validate")
    parser.add_argument(
        "--aggregate",
        type=Path,
        default=Path("/home/soojik/isaacsim/rover_test_harness/runs/stage1_flat_grid_aggregate.json"),
        help="aggregate JSON whose accepted runs should be validated",
    )
    parser.add_argument(
        "--candidate",
        type=Path,
        default=Path("/home/soojik/isaacsim/rover_test_harness/config/rover_model_params_flat_grid_candidate.json"),
        help="candidate parameter JSON",
    )
    parser.add_argument(
        "--out-json",
        type=Path,
        default=Path("/home/soojik/isaacsim/rover_test_harness/runs/stage2_offline_validation.json"),
    )
    parser.add_argument(
        "--out-md",
        type=Path,
        default=Path("/home/soojik/isaacsim/rover_test_harness/runs/stage2_offline_validation.md"),
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    candidate_doc = load_json(args.candidate)
    candidate_params = candidate_doc.get("candidate_parameters", candidate_doc)
    telemetry_paths = args.telemetry if args.telemetry else accepted_telemetry_from_aggregate(args.aggregate)
    if not telemetry_paths:
        raise SystemExit("no telemetry files to validate")
    runs = [validate_telemetry(path, candidate_params) for path in telemetry_paths]
    report = {
        "candidate": str(args.candidate),
        "telemetry_files": [str(path) for path in telemetry_paths],
        "aggregate": aggregate_validation(runs),
        "runs": runs,
    }
    args.out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    write_markdown(args.out_md, report)
    print(json.dumps(report["aggregate"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
