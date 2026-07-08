#!/usr/bin/env python3
"""Aggregate repeated rover characterization trial analyses."""

from __future__ import annotations

import argparse
import json
import math
import statistics
from pathlib import Path
from typing import Any


PARAM_KEYS = [
    "vx_command_delay_sec",
    "vx_time_constant_sec",
    "wz_command_delay_sec",
    "wz_time_constant_sec",
    "steady_vx_gain",
    "steady_wz_gain",
]

TRANSITION_DELAY_KEY = "transition_wz_delay_by_mode_sec"


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def finite(value: Any) -> float | None:
    if isinstance(value, (int, float)) and math.isfinite(float(value)):
        return float(value)
    return None


def median(values: list[float]) -> float | None:
    if not values:
        return None
    return float(statistics.median(values))


def stdev(values: list[float]) -> float | None:
    if len(values) < 2:
        return None
    return float(statistics.stdev(values))


def percentile(values: list[float], p: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    rank = (len(ordered) - 1) * p
    low = math.floor(rank)
    high = math.ceil(rank)
    if low == high:
        return ordered[low]
    weight = rank - low
    return ordered[low] * (1.0 - weight) + ordered[high] * weight


def summarize_values(values: list[float]) -> dict[str, Any]:
    med = median(values)
    sd = stdev(values)
    q1 = percentile(values, 0.25)
    q3 = percentile(values, 0.75)
    iqr = None if q1 is None or q3 is None else q3 - q1
    cv = None
    if med is not None and sd is not None and abs(med) > 1e-9:
        cv = abs(sd / med)
    return {
        "count": len(values),
        "values": [round(value, 6) for value in values],
        "median": clean_number(med),
        "mean": clean_number(statistics.fmean(values) if values else None),
        "stdev": clean_number(sd),
        "min": clean_number(min(values) if values else None),
        "max": clean_number(max(values) if values else None),
        "q1": clean_number(q1),
        "q3": clean_number(q3),
        "iqr": clean_number(iqr),
        "cv": clean_number(cv),
        "support_within_0_4": support_count(values, med, 0.4),
        "support_within_0_15": support_count(values, med, 0.15),
    }


def clean_number(value: float | None) -> float | None:
    if value is None or not math.isfinite(value):
        return None
    return round(value, 6)


def support_count(values: list[float], center: float | None, tolerance: float) -> int | None:
    if center is None:
        return None
    return sum(1 for value in values if abs(value - center) <= tolerance)


def quality_flags(analysis: dict[str, Any]) -> list[str]:
    quality = analysis.get("quality")
    if not isinstance(quality, dict):
        return ["missing_quality"]
    flags = quality.get("flags", [])
    if not isinstance(flags, list):
        return ["invalid_quality"]
    return [str(flag) for flag in flags]


def profile_name(analysis: dict[str, Any]) -> str:
    profile = analysis.get("profile")
    if isinstance(profile, dict):
        return str(profile.get("name", ""))
    summary = analysis.get("summary")
    if isinstance(summary, dict):
        return str(summary.get("profile", ""))
    return ""


def run_id_from_path(path: Path) -> str:
    return path.parent.name


def collect_analysis(paths: list[Path], profile_filter: str | None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    accepted: list[dict[str, Any]] = []
    rejected: list[dict[str, Any]] = []
    for path in paths:
        analysis = load_json(path)
        name = profile_name(analysis)
        flags = quality_flags(analysis)
        record = {
            "run_id": run_id_from_path(path),
            "analysis_path": str(path),
            "profile": name,
            "quality_flags": flags,
            "analysis": analysis,
        }
        if profile_filter is not None and name != profile_filter:
            record["reject_reason"] = f"profile_mismatch:{name}"
            rejected.append(record)
            continue
        if flags:
            record["reject_reason"] = "quality_flags"
            rejected.append(record)
            continue
        accepted.append(record)
    return accepted, rejected


def decision_for_metric(key: str, stats: dict[str, Any], accepted_count: int, min_runs: int) -> tuple[str, str]:
    if stats["count"] < min_runs or accepted_count < min_runs:
        return "insufficient_runs", f"clean run count is below {min_runs}"
    if stats["median"] is None:
        return "insufficient_data", "metric has no finite values"

    iqr = stats.get("iqr")
    cv = stats.get("cv")
    value_range = None
    if stats.get("min") is not None and stats.get("max") is not None:
        value_range = float(stats["max"]) - float(stats["min"])

    if key.endswith("_gain"):
        stable = (
            iqr is not None
            and cv is not None
            and float(iqr) <= 0.15
            and float(cv) <= 0.15
            and 0.0 <= float(stats["median"]) <= 1.5
        )
        if stable:
            return "promote_candidate", "gain CV <= 0.15 and IQR <= 0.15"
        return "needs_more_data", "gain spread is above stability threshold"

    if "time_constant" in key:
        stable = (
            iqr is not None
            and value_range is not None
            and float(iqr) <= 0.25
            and value_range <= 0.5
        )
        if stable:
            return "promote_candidate", "time-constant IQR <= 0.25 sec and range <= 0.5 sec"
        return "needs_more_data", "time-constant spread is above stability threshold"

    support = stats.get("support_within_0_4")
    stable = False
    if iqr is not None and float(iqr) <= 0.5:
        if cv is None:
            stable = value_range is not None and value_range <= 0.5
        else:
            stable = (
                float(cv) <= 0.35
                or (support is not None and int(support) >= max(1, min_runs - 1))
                or (value_range is not None and value_range <= 0.5)
            )
    if stable:
        return "promote_candidate", "delay IQR <= 0.5 sec and CV/support/range is acceptable"
    return "needs_more_data", "delay spread is above stability threshold"


def aggregate(accepted: list[dict[str, Any]], rejected: list[dict[str, Any]], min_runs: int) -> dict[str, Any]:
    metric_values: dict[str, list[float]] = {key: [] for key in PARAM_KEYS}
    transition_values: dict[str, list[float]] = {}

    for record in accepted:
        params = record["analysis"].get("suggested_model_params", {})
        if not isinstance(params, dict):
            continue
        for key in PARAM_KEYS:
            value = finite(params.get(key))
            if value is not None:
                metric_values[key].append(value)
        transitions = params.get(TRANSITION_DELAY_KEY, {})
        if isinstance(transitions, dict):
            for name, raw_value in transitions.items():
                value = finite(raw_value)
                if value is not None:
                    transition_values.setdefault(str(name), []).append(value)

    metrics: dict[str, Any] = {}
    for key, values in metric_values.items():
        stats = summarize_values(values)
        decision, reason = decision_for_metric(key, stats, len(accepted), min_runs)
        stats["decision"] = decision
        stats["decision_reason"] = reason
        metrics[key] = stats

    transitions: dict[str, Any] = {}
    for key, values in sorted(transition_values.items()):
        stats = summarize_values(values)
        decision, reason = decision_for_metric(f"{key}_delay", stats, len(accepted), min_runs)
        stats["decision"] = decision
        stats["decision_reason"] = reason
        transitions[key] = stats

    promote = {
        key: stats["median"]
        for key, stats in metrics.items()
        if stats.get("decision") == "promote_candidate"
    }
    promote[TRANSITION_DELAY_KEY] = {
        key: stats["median"]
        for key, stats in transitions.items()
        if stats.get("decision") == "promote_candidate"
    }

    return {
        "criteria": {
            "min_clean_runs": min_runs,
            "accepted_quality_flags": "none",
            "gain_candidate": "CV <= 0.15, IQR <= 0.15, and median in [0.0, 1.5]",
            "delay_candidate": "IQR <= 0.5 sec and CV <= 0.35, or at least 4 of 5 samples within 0.4 sec of median",
            "time_constant_candidate": "IQR <= 0.25 sec and range <= 0.5 sec",
        },
        "accepted_runs": [
            {
                "run_id": record["run_id"],
                "analysis_path": record["analysis_path"],
                "profile": record["profile"],
            }
            for record in accepted
        ],
        "rejected_runs": [
            {
                "run_id": record["run_id"],
                "analysis_path": record["analysis_path"],
                "profile": record["profile"],
                "quality_flags": record["quality_flags"],
                "reject_reason": record.get("reject_reason"),
            }
            for record in rejected
        ],
        "metrics": metrics,
        "transition_metrics": transitions,
        "promoted_parameter_candidates": promote,
    }


def fmt(value: Any, digits: int = 3) -> str:
    if value is None:
        return "-"
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def write_markdown(path: Path, report: dict[str, Any]) -> None:
    lines = [
        "# Rover Characterization Aggregate",
        "",
        "## Criteria",
        "",
        f"- Minimum clean runs: {report['criteria']['min_clean_runs']}",
        "- Clean run condition: `Quality flags` must be empty",
        f"- Gain candidate: {report['criteria']['gain_candidate']}",
        f"- Delay candidate: {report['criteria']['delay_candidate']}",
        f"- Time-constant candidate: {report['criteria']['time_constant_candidate']}",
        "",
        "## Runs",
        "",
        f"- Accepted: {len(report['accepted_runs'])}",
        f"- Rejected: {len(report['rejected_runs'])}",
        "",
    ]

    if report["accepted_runs"]:
        lines.extend(["### Accepted Runs", ""])
        for run in report["accepted_runs"]:
            lines.append(f"- `{run['run_id']}`")
        lines.append("")

    if report["rejected_runs"]:
        lines.extend(["### Rejected Runs", ""])
        for run in report["rejected_runs"]:
            flags = ", ".join(run["quality_flags"]) or "-"
            lines.append(f"- `{run['run_id']}`: {run['reject_reason']} ({flags})")
        lines.append("")

    lines.extend(
        [
            "## Parameter Metrics",
            "",
            "| metric | median | stdev | iqr | cv | min | max | decision | reason |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |",
        ]
    )
    for key, stats in report["metrics"].items():
        lines.append(
            "| {key} | {median} | {stdev} | {iqr} | {cv} | {minv} | {maxv} | {decision} | {reason} |".format(
                key=key,
                median=fmt(stats.get("median")),
                stdev=fmt(stats.get("stdev")),
                iqr=fmt(stats.get("iqr")),
                cv=fmt(stats.get("cv")),
                minv=fmt(stats.get("min")),
                maxv=fmt(stats.get("max")),
                decision=stats.get("decision"),
                reason=stats.get("decision_reason"),
            )
        )
    lines.append("")

    lines.extend(
        [
            "## Transition Delay Metrics",
            "",
            "| transition | median | stdev | iqr | cv | min | max | decision |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
        ]
    )
    for key, stats in report["transition_metrics"].items():
        lines.append(
            "| {key} | {median} | {stdev} | {iqr} | {cv} | {minv} | {maxv} | {decision} |".format(
                key=key,
                median=fmt(stats.get("median")),
                stdev=fmt(stats.get("stdev")),
                iqr=fmt(stats.get("iqr")),
                cv=fmt(stats.get("cv")),
                minv=fmt(stats.get("min")),
                maxv=fmt(stats.get("max")),
                decision=stats.get("decision"),
            )
        )
    lines.append("")

    lines.extend(["## Promoted Parameter Candidates", ""])
    promoted = report["promoted_parameter_candidates"]
    for key in PARAM_KEYS:
        if promoted.get(key) is not None:
            lines.append(f"- `{key}`: {fmt(promoted[key])}")
    transition_promoted = promoted.get(TRANSITION_DELAY_KEY, {})
    if isinstance(transition_promoted, dict) and transition_promoted:
        lines.append(f"- `{TRANSITION_DELAY_KEY}`:")
        for key, value in transition_promoted.items():
            lines.append(f"  - `{key}`: {fmt(value)}")
    if not any(promoted.get(key) is not None for key in PARAM_KEYS) and not transition_promoted:
        lines.append("- none")
    lines.append("")

    path.write_text("\n".join(lines), encoding="utf-8")


def default_analysis_paths(runs_dir: Path) -> list[Path]:
    return sorted(runs_dir.glob("*_flat_grid_characterization/analysis.json"))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs-dir", type=Path, default=Path("/home/soojik/isaacsim/rover_test_harness/runs"))
    parser.add_argument("--analysis", type=Path, nargs="*", help="explicit analysis.json files to aggregate")
    parser.add_argument("--profile", default="flat_grid_characterization")
    parser.add_argument("--min-runs", type=int, default=5)
    parser.add_argument("--out-json", type=Path, default=Path("/home/soojik/isaacsim/rover_test_harness/runs/stage1_flat_grid_aggregate.json"))
    parser.add_argument("--out-md", type=Path, default=Path("/home/soojik/isaacsim/rover_test_harness/runs/stage1_flat_grid_aggregate.md"))
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    paths = args.analysis if args.analysis else default_analysis_paths(args.runs_dir)
    if not paths:
        raise SystemExit(f"no analysis files found in {args.runs_dir}")
    accepted, rejected = collect_analysis(paths, args.profile)
    report = aggregate(accepted, rejected, args.min_runs)
    args.out_json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    write_markdown(args.out_md, report)
    print(json.dumps(report["promoted_parameter_candidates"], indent=2))
    print(f"accepted={len(accepted)} rejected={len(rejected)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
