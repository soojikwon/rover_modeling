#!/usr/bin/env python3
"""Run a resumable, interleaved full-stack validation batch."""

from __future__ import annotations

import argparse
import fcntl
import json
import os
import signal
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


HARNESS_ROOT = Path("/home/soojik/isaacsim/rover_test_harness")
TRIAL_RUNNER = HARNESS_ROOT / "scripts/run_full_stack_closed_loop_trial.py"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--runs-dir", type=Path, default=HARNESS_ROOT / "runs")
    parser.add_argument("--timeout-sec", type=float, default=600.0)
    parser.add_argument("--sim-warmup-sec", type=float, default=15.0)
    parser.add_argument("--topic-wait-sec", type=float, default=45.0)
    parser.add_argument("--stop-on-error", action="store_true")
    return parser.parse_args()


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: dict[str, Any]) -> None:
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def render_progress(progress: dict[str, Any]) -> str:
    records = progress.get("records", [])
    successful = sum(record.get("status") == "completed" for record in records)
    failed = sum(record.get("status") == "failed" for record in records)
    timed_out = sum(record.get("status") == "timeout" for record in records)
    invalid = sum(record.get("status") == "invalid" for record in records)
    lines = [
        f"# Full-stack batch progress: {progress['batch_id']}",
        "",
        f"- Config: `{progress['config']}`",
        f"- Started: `{progress['started_at']}`",
        f"- Updated: `{progress['updated_at']}`",
        f"- Completed: `{successful}/{progress['total_trials']}`",
        f"- Failed: `{failed}`",
        f"- Timed out: `{timed_out}`",
        f"- Invalidated infrastructure runs: `{invalid}`",
        "",
        "| repetition | variant | domain | status | wall sec | run directory |",
        "| ---: | --- | ---: | --- | ---: | --- |",
    ]
    for record in records:
        wall_sec = record.get("wall_time_sec")
        wall_text = "-" if wall_sec is None else f"{wall_sec:.1f}"
        lines.append(
            f"| {record['repetition']} | {record['variant']} | {record['ros_domain_id']} | "
            f"{record['status']} | {wall_text} | `{record.get('run_dir') or '-'}` |"
        )
    return "\n".join(lines) + "\n"


def find_run_dir(runs_dir: Path, scenario: str, variant_label: str, started_after: float) -> Path | None:
    matches = sorted(runs_dir.glob(f"*_full_stack_{scenario}_{variant_label}"), reverse=True)
    for match in matches:
        try:
            if match.stat().st_mtime >= started_after - 2.0:
                return match
        except FileNotFoundError:
            continue
    return None


def terminate_trial(proc: subprocess.Popen[Any], cleanup_timeout_sec: float) -> None:
    """Ask a trial to run its cleanup, then force-stop only as a fallback."""
    if proc.poll() is not None:
        return
    proc.terminate()
    try:
        proc.wait(timeout=cleanup_timeout_sec)
    except subprocess.TimeoutExpired:
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        proc.wait()


def run_trial(command: list[str], timeout_sec: float, cleanup_timeout_sec: float = 60.0) -> int:
    """Run one trial and allow its signal handler to clean up child process groups."""
    proc = subprocess.Popen(command, start_new_session=True)
    try:
        return proc.wait(timeout=timeout_sec)
    except subprocess.TimeoutExpired:
        terminate_trial(proc, cleanup_timeout_sec)
        raise
    except BaseException:
        terminate_trial(proc, cleanup_timeout_sec)
        raise


def main() -> int:
    args = parse_args()
    config = load_json(args.config)
    batch_id = str(config["batch_id"])
    control_dir = args.runs_dir / batch_id
    control_dir.mkdir(parents=True, exist_ok=True)
    lock_file = (control_dir / "batch.lock").open("w", encoding="utf-8")
    try:
        fcntl.flock(lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print(f"[validation_batch] another process already owns batch {batch_id}")
        return 2
    lock_file.write(f"pid={os.getpid()} started_at={utc_now()}\n")
    lock_file.flush()
    progress_path = control_dir / "progress.json"
    progress_md_path = control_dir / "progress.md"

    repeat = int(config["repeat"])
    variants = list(config["variants"])
    total_trials = repeat * len(variants)
    if progress_path.exists():
        progress = load_json(progress_path)
    else:
        progress = {
            "batch_id": batch_id,
            "config": str(args.config.resolve()),
            "started_at": utc_now(),
            "updated_at": utc_now(),
            "total_trials": total_trials,
            "records": [],
        }

    completed_keys = {
        (int(record["repetition"]), str(record["variant"]))
        for record in progress.get("records", [])
        if record.get("status") == "completed"
    }
    final_returncode = 0
    trial_index = 0
    for repetition in range(1, repeat + 1):
        for variant in variants:
            domain_id = int(config.get("domain_base", 110)) + trial_index
            if not 0 <= domain_id <= 232:
                raise SystemExit(
                    f"ROS_DOMAIN_ID {domain_id} is outside the CycloneDDS-safe range 0..232"
                )
            trial_index += 1
            variant_name = str(variant["label"])
            key = (repetition, variant_name)
            if key in completed_keys:
                print(f"[validation_batch] skip completed repetition={repetition} variant={variant_name}")
                continue

            run_label = f"{batch_id}_{variant_name}_r{repetition:02d}"
            command = [
                sys.executable,
                str(TRIAL_RUNNER),
                "--variant-label",
                run_label,
                "--model-profile",
                str(variant["model_profile"]),
                "--scenario",
                str(config["scenario"]),
                "--local-predict-time",
                str(variant["local_predict_time"]),
                "--local-heading-cost-gain",
                str(variant["local_heading_cost_gain"]),
                "--profile-task-id",
                str(config.get("profile_task_id", 1)),
                "--profile-trajectory-type",
                str(config.get("profile_trajectory_type", "ackermann")),
                "--ros-domain-id",
                str(domain_id),
                "--sim-warmup-sec",
                str(args.sim_warmup_sec),
                "--topic-wait-sec",
                str(args.topic_wait_sec),
            ]
            if config.get("headless", True):
                command.append("--headless")

            print(
                f"[validation_batch] repetition={repetition}/{repeat} "
                f"variant={variant_name} domain={domain_id}"
            )
            started_wall = time.time()
            status = "failed"
            returncode: int | None = None
            error: str | None = None
            try:
                returncode = run_trial(command, args.timeout_sec)
                status = "completed" if returncode == 0 else "failed"
            except subprocess.TimeoutExpired:
                status = "timeout"
                error = f"trial exceeded {args.timeout_sec:.1f}s"
            finished_wall = time.time()
            run_dir = find_run_dir(args.runs_dir, str(config["scenario"]), run_label, started_wall)
            record = {
                "repetition": repetition,
                "variant": variant_name,
                "run_label": run_label,
                "ros_domain_id": domain_id,
                "status": status,
                "returncode": returncode,
                "error": error,
                "started_at": datetime.fromtimestamp(started_wall, timezone.utc).isoformat(),
                "finished_at": datetime.fromtimestamp(finished_wall, timezone.utc).isoformat(),
                "wall_time_sec": finished_wall - started_wall,
                "run_dir": None if run_dir is None else str(run_dir.resolve()),
            }
            progress.setdefault("records", []).append(record)
            progress["updated_at"] = utc_now()
            save_json(progress_path, progress)
            progress_md_path.write_text(render_progress(progress), encoding="utf-8")

            if status != "completed":
                final_returncode = returncode or 1
                print(f"[validation_batch] {status}: {record}")
                if args.stop_on_error:
                    return final_returncode

    return final_returncode


if __name__ == "__main__":
    raise SystemExit(main())
