#!/usr/bin/env python3
"""Analyze cmd_vel profile telemetry for rover model characterization."""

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
    cmd_linear_x: float
    cmd_angular_z: float
    odom_stamp_sec: float | None
    odom_x: float | None
    odom_y: float | None
    odom_yaw: float | None
    odom_vx: float | None
    odom_wz: float | None
    rtf: float | None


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
                    cmd_linear_x=parse_float(row.get("cmd_linear_x")) or 0.0,
                    cmd_angular_z=parse_float(row.get("cmd_angular_z")) or 0.0,
                    odom_stamp_sec=parse_float(row.get("odom_stamp_sec")),
                    odom_x=parse_float(row.get("odom_x")),
                    odom_y=parse_float(row.get("odom_y")),
                    odom_yaw=parse_float(row.get("odom_yaw")),
                    odom_vx=parse_float(row.get("odom_vx")),
                    odom_wz=parse_float(row.get("odom_wz")),
                    rtf=parse_float(row.get("rtf")),
                )
            )
    if not samples:
        raise SystemExit(f"telemetry has no usable samples: {path}")
    return samples


def load_json(path: Path | None) -> dict[str, Any] | None:
    if path is None:
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def median(values: Iterable[float | None]) -> float | None:
    clean = [value for value in values if value is not None and math.isfinite(value)]
    if not clean:
        return None
    return float(statistics.median(clean))


def mean(values: Iterable[float | None]) -> float | None:
    clean = [value for value in values if value is not None and math.isfinite(value)]
    if not clean:
        return None
    return float(statistics.fmean(clean))


def groups_by_contiguous_phase(samples: list[Sample]) -> list[tuple[str, list[Sample]]]:
    groups: list[tuple[str, list[Sample]]] = []
    for sample in samples:
        if not groups or groups[-1][0] != sample.phase:
            groups.append((sample.phase, [sample]))
        else:
            groups[-1][1].append(sample)
    return groups


def tail_window(samples: list[Sample], fraction: float = 0.25) -> list[Sample]:
    if not samples:
        return []
    count = max(3, int(math.ceil(len(samples) * fraction)))
    return samples[-min(count, len(samples)) :]


def head_window(samples: list[Sample], fraction: float = 0.25) -> list[Sample]:
    if not samples:
        return []
    count = max(3, int(math.ceil(len(samples) * fraction)))
    return samples[: min(count, len(samples))]


def mode_name(cmd_vx: float, cmd_wz: float) -> str:
    linear_active = abs(cmd_vx) >= 0.03
    angular_active = abs(cmd_wz) >= 0.03
    if not linear_active and not angular_active:
        return "stop"
    if not linear_active and angular_active:
        return "spin"
    if linear_active and not angular_active:
        return "straight"
    return "ackermann"


def get_field(sample: Sample, field: str) -> float | None:
    return getattr(sample, field)


def find_fraction_time(
    samples: list[Sample],
    field: str,
    baseline: float | None,
    target: float | None,
    fraction: float,
    min_delta: float,
) -> float | None:
    if baseline is None or target is None or not samples:
        return None
    delta = target - baseline
    if abs(delta) < min_delta:
        return None
    start_time = samples[0].wall_time_sec
    sign = 1.0 if delta >= 0.0 else -1.0
    threshold = abs(delta) * fraction
    for sample in samples:
        value = get_field(sample, field)
        if value is None:
            continue
        if (value - baseline) * sign >= threshold:
            return sample.wall_time_sec - start_time
    return None


def phase_command(samples: list[Sample]) -> tuple[float, float]:
    return (
        median(sample.cmd_linear_x for sample in samples) or 0.0,
        median(sample.cmd_angular_z for sample in samples) or 0.0,
    )


def path_length(samples: list[Sample]) -> float:
    total = 0.0
    last_xy: tuple[float, float] | None = None
    last_stamp: float | None = None
    for sample in samples:
        if sample.odom_x is None or sample.odom_y is None:
            continue
        if sample.odom_stamp_sec is not None and sample.odom_stamp_sec == last_stamp:
            continue
        if last_xy is not None:
            step = math.hypot(sample.odom_x - last_xy[0], sample.odom_y - last_xy[1])
            if step < 1.0:
                total += step
        last_xy = (sample.odom_x, sample.odom_y)
        last_stamp = sample.odom_stamp_sec
    return total


def odom_quality(samples: list[Sample]) -> dict[str, Any]:
    stamp_regressions = 0
    pose_jumps = 0
    last_stamp: float | None = None
    last_xy: tuple[float, float] | None = None
    for sample in samples:
        if sample.odom_stamp_sec is not None and last_stamp is not None:
            if sample.odom_stamp_sec < last_stamp - 0.1:
                stamp_regressions += 1
        if sample.odom_x is not None and sample.odom_y is not None:
            if last_xy is not None:
                step = math.hypot(sample.odom_x - last_xy[0], sample.odom_y - last_xy[1])
                if step > 0.5:
                    pose_jumps += 1
            last_xy = (sample.odom_x, sample.odom_y)
        if sample.odom_stamp_sec is not None:
            last_stamp = sample.odom_stamp_sec

    flags: list[str] = []
    if stamp_regressions:
        flags.append("odom_stamp_regression")
    if pose_jumps:
        flags.append("odom_pose_jump")
    return {
        "odom_stamp_regression_count": stamp_regressions,
        "odom_pose_jump_count": pose_jumps,
        "flags": flags,
    }


def signed_displacement(samples: list[Sample]) -> float | None:
    first = next((sample for sample in samples if sample.odom_x is not None and sample.odom_y is not None), None)
    last = next((sample for sample in reversed(samples) if sample.odom_x is not None and sample.odom_y is not None), None)
    if first is None or last is None:
        return None
    return math.hypot(last.odom_x - first.odom_x, last.odom_y - first.odom_y)


def summarize_phases(groups: list[tuple[str, list[Sample]]]) -> list[dict[str, Any]]:
    summaries: list[dict[str, Any]] = []
    previous: dict[str, Any] | None = None
    previous_samples: list[Sample] | None = None

    for label, samples in groups:
        cmd_vx, cmd_wz = phase_command(samples)
        tail = tail_window(samples)
        head = head_window(samples)
        phase_summary: dict[str, Any] = {
            "label": label,
            "mode": mode_name(cmd_vx, cmd_wz),
            "sample_count": len(samples),
            "start_wall_time_sec": samples[0].wall_time_sec,
            "end_wall_time_sec": samples[-1].wall_time_sec,
            "duration_sec": samples[-1].wall_time_sec - samples[0].wall_time_sec,
            "cmd_linear_x": cmd_vx,
            "cmd_angular_z": cmd_wz,
            "head_odom_vx_mps": median(sample.odom_vx for sample in head),
            "head_odom_wz_radps": median(sample.odom_wz for sample in head),
            "steady_odom_vx_mps": median(sample.odom_vx for sample in tail),
            "steady_odom_wz_radps": median(sample.odom_wz for sample in tail),
            "peak_abs_odom_vx_mps": max((abs(sample.odom_vx) for sample in samples if sample.odom_vx is not None), default=None),
            "peak_abs_odom_wz_radps": max((abs(sample.odom_wz) for sample in samples if sample.odom_wz is not None), default=None),
            "mean_rtf": mean(sample.rtf for sample in samples),
        }
        if abs(cmd_vx) >= 0.03 and phase_summary["steady_odom_vx_mps"] is not None:
            phase_summary["steady_vx_gain"] = phase_summary["steady_odom_vx_mps"] / cmd_vx
        if abs(cmd_wz) >= 0.03 and phase_summary["steady_odom_wz_radps"] is not None:
            phase_summary["steady_wz_gain"] = phase_summary["steady_odom_wz_radps"] / cmd_wz

        if previous is not None and previous_samples is not None:
            vx_baseline = previous.get("steady_odom_vx_mps")
            wz_baseline = previous.get("steady_odom_wz_radps")
            vx_target = phase_summary.get("steady_odom_vx_mps")
            wz_target = phase_summary.get("steady_odom_wz_radps")
            phase_summary["transition_from"] = previous["label"]
            phase_summary["cmd_linear_x_delta"] = cmd_vx - float(previous["cmd_linear_x"])
            phase_summary["cmd_angular_z_delta"] = cmd_wz - float(previous["cmd_angular_z"])
            phase_summary["odom_vx_response"] = response_metrics(
                samples,
                "odom_vx",
                vx_baseline,
                vx_target,
                min_delta=0.01,
            )
            phase_summary["odom_wz_response"] = response_metrics(
                samples,
                "odom_wz",
                wz_baseline,
                wz_target,
                min_delta=0.02,
            )

        summaries.append(phase_summary)
        previous = phase_summary
        previous_samples = samples

    return summaries


def response_metrics(
    samples: list[Sample],
    field: str,
    baseline: float | None,
    target: float | None,
    min_delta: float,
) -> dict[str, float | None]:
    t10 = find_fraction_time(samples, field, baseline, target, 0.10, min_delta)
    t63 = find_fraction_time(samples, field, baseline, target, 0.632, min_delta)
    t90 = find_fraction_time(samples, field, baseline, target, 0.90, min_delta)
    tau = None
    if t10 is not None and t63 is not None and t63 >= t10:
        tau = t63 - t10
    observed_delta = None if baseline is None or target is None else target - baseline
    return {
        "baseline": baseline,
        "target": target,
        "observed_delta": observed_delta,
        "delay_10pct_sec": t10,
        "time_to_63pct_sec": t63,
        "time_to_90pct_sec": t90,
        "approx_time_constant_sec": tau,
    }


def clean_numbers(value: Any) -> Any:
    if isinstance(value, float):
        if not math.isfinite(value):
            return None
        return round(value, 6)
    if isinstance(value, dict):
        return {key: clean_numbers(item) for key, item in value.items()}
    if isinstance(value, list):
        return [clean_numbers(item) for item in value]
    return value


def median_metric(phases: list[dict[str, Any]], response_key: str, metric_key: str) -> float | None:
    return median(
        phase.get(response_key, {}).get(metric_key)
        for phase in phases
        if isinstance(phase.get(response_key), dict)
    )


def aggregate_params(phases: list[dict[str, Any]]) -> dict[str, Any]:
    vx_transition_phases = [
        phase for phase in phases if abs(float(phase.get("cmd_linear_x_delta", 0.0))) >= 0.05
    ]
    wz_transition_phases = [
        phase for phase in phases if abs(float(phase.get("cmd_angular_z_delta", 0.0))) >= 0.05
    ]
    active_vx_phases = [
        phase for phase in phases if abs(float(phase.get("cmd_linear_x", 0.0))) >= 0.03
    ]
    active_wz_phases = [
        phase for phase in phases if abs(float(phase.get("cmd_angular_z", 0.0))) >= 0.03
    ]

    transition_delay_by_mode: dict[str, list[float]] = {}
    for phase in phases:
        previous = phase.get("transition_from")
        if previous is None:
            continue
        response = phase.get("odom_wz_response")
        if not isinstance(response, dict):
            continue
        delay = response.get("delay_10pct_sec")
        if delay is None:
            continue
        key = f"{phase.get('transition_from_mode', 'unknown')}_to_{phase.get('mode', 'unknown')}"
        transition_delay_by_mode.setdefault(key, []).append(float(delay))

    return {
        "vx_command_delay_sec": median_metric(vx_transition_phases, "odom_vx_response", "delay_10pct_sec"),
        "vx_time_constant_sec": median_metric(vx_transition_phases, "odom_vx_response", "approx_time_constant_sec"),
        "wz_command_delay_sec": median_metric(wz_transition_phases, "odom_wz_response", "delay_10pct_sec"),
        "wz_time_constant_sec": median_metric(wz_transition_phases, "odom_wz_response", "approx_time_constant_sec"),
        "steady_vx_gain": median(phase.get("steady_vx_gain") for phase in active_vx_phases),
        "steady_wz_gain": median(phase.get("steady_wz_gain") for phase in active_wz_phases),
        "transition_wz_delay_by_mode_sec": {
            key: median(values) for key, values in sorted(transition_delay_by_mode.items())
        },
    }


def attach_previous_modes(phases: list[dict[str, Any]]) -> None:
    previous_mode: str | None = None
    for phase in phases:
        if "transition_from" in phase:
            phase["transition_from_mode"] = previous_mode
        previous_mode = str(phase.get("mode", "unknown"))


def analyze(
    telemetry_path: Path,
    profile_path: Path | None,
    summary_path: Path | None,
) -> dict[str, Any]:
    samples = load_samples(telemetry_path)
    groups = groups_by_contiguous_phase(samples)
    phases = summarize_phases(groups)
    attach_previous_modes(phases)

    odom_samples = [sample for sample in samples if sample.odom_x is not None and sample.odom_y is not None]
    last_odom = odom_samples[-1] if odom_samples else None
    analysis = {
        "telemetry": str(telemetry_path),
        "profile": load_json(profile_path) if profile_path else None,
        "summary": load_json(summary_path) if summary_path else None,
        "sample_count": len(samples),
        "duration_wall_sec": samples[-1].wall_time_sec - samples[0].wall_time_sec,
        "saw_odom": bool(odom_samples),
        "final_pose": None
        if last_odom is None
        else {
            "x": last_odom.odom_x,
            "y": last_odom.odom_y,
            "yaw": last_odom.odom_yaw,
        },
        "final_displacement_m": signed_displacement(samples),
        "odom_path_length_m": path_length(samples),
        "mean_rtf": mean(sample.rtf for sample in samples),
        "min_rtf": min((sample.rtf for sample in samples if sample.rtf is not None), default=None),
        "max_rtf": max((sample.rtf for sample in samples if sample.rtf is not None), default=None),
        "quality": odom_quality(samples),
        "phase_metrics": phases,
    }
    analysis["suggested_model_params"] = aggregate_params(phases)
    return clean_numbers(analysis)


def fmt(value: Any, digits: int = 3) -> str:
    if value is None:
        return "-"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def write_markdown(path: Path, analysis: dict[str, Any]) -> None:
    params = analysis.get("suggested_model_params", {})
    phases = analysis.get("phase_metrics", [])
    lines = [
        "# Rover Trial Analysis",
        "",
        f"- Telemetry: `{analysis.get('telemetry')}`",
        f"- Samples: {analysis.get('sample_count')}",
        f"- Duration: {fmt(analysis.get('duration_wall_sec'))} sec",
        f"- Saw odom: {analysis.get('saw_odom')}",
        f"- Mean RTF: {fmt(analysis.get('mean_rtf'))}",
        f"- Path length: {fmt(analysis.get('odom_path_length_m'))} m",
        f"- Quality flags: {', '.join(analysis.get('quality', {}).get('flags', [])) or 'none'}",
        "",
        "## Suggested Model Parameters",
        "",
        f"- vx command delay: {fmt(params.get('vx_command_delay_sec'))} sec",
        f"- vx time constant: {fmt(params.get('vx_time_constant_sec'))} sec",
        f"- wz command delay: {fmt(params.get('wz_command_delay_sec'))} sec",
        f"- wz time constant: {fmt(params.get('wz_time_constant_sec'))} sec",
        f"- steady vx gain: {fmt(params.get('steady_vx_gain'))}",
        f"- steady wz gain: {fmt(params.get('steady_wz_gain'))}",
        "",
        "## Phase Metrics",
        "",
        "| phase | mode | cmd vx | cmd wz | steady vx | steady wz | vx delay | wz delay |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for phase in phases:
        vx_response = phase.get("odom_vx_response", {}) if isinstance(phase, dict) else {}
        wz_response = phase.get("odom_wz_response", {}) if isinstance(phase, dict) else {}
        lines.append(
            "| {label} | {mode} | {cmd_vx} | {cmd_wz} | {vx} | {wz} | {vx_delay} | {wz_delay} |".format(
                label=phase.get("label"),
                mode=phase.get("mode"),
                cmd_vx=fmt(phase.get("cmd_linear_x")),
                cmd_wz=fmt(phase.get("cmd_angular_z")),
                vx=fmt(phase.get("steady_odom_vx_mps")),
                wz=fmt(phase.get("steady_odom_wz_radps")),
                vx_delay=fmt(vx_response.get("delay_10pct_sec")),
                wz_delay=fmt(wz_response.get("delay_10pct_sec")),
            )
        )
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--telemetry", required=True, type=Path, help="telemetry.csv from cmd_vel_profile.py")
    parser.add_argument("--profile", type=Path, help="profile.json used for the trial")
    parser.add_argument("--summary", type=Path, help="summary.json from cmd_vel_profile.py")
    parser.add_argument("--out-json", type=Path, help="analysis JSON output")
    parser.add_argument("--out-md", type=Path, help="human-readable markdown report output")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    out_json = args.out_json or args.telemetry.with_name("analysis.json")
    analysis = analyze(args.telemetry, args.profile, args.summary)
    out_json.write_text(json.dumps(analysis, indent=2) + "\n", encoding="utf-8")
    if args.out_md is not None:
        write_markdown(args.out_md, analysis)
    print(json.dumps(analysis["suggested_model_params"], indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
