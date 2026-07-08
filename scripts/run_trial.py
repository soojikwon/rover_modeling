#!/usr/bin/env python3
"""Run one rover Isaac Sim trial around the existing GOLE launcher."""

from __future__ import annotations

import argparse
import json
import os
import shlex
import shutil
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any


DEFAULT_TOPICS = [
    "/clock",
    "/tf",
    "/tf_static",
    "/cmd_vel",
    "/motor_driver_node/odom",
    "/rtf",
    "/front/scan_cloud",
    "/rear/scan_cloud",
    "/imu/data",
]

TOPIC_PROBE_SCRIPT = r"""
import rclpy

rclpy.init()
node = rclpy.create_node("rover_topic_probe")
try:
    rclpy.spin_once(node, timeout_sec=0.2)
    for name, _types in sorted(node.get_topic_names_and_types()):
        print(name)
finally:
    node.destroy_node()
    rclpy.shutdown()
"""


def apply_isaac_ros_env(env: dict[str, str], sim_root: Path) -> None:
    if not env.get("ROS_DISTRO"):
        env["ROS_DISTRO"] = "humble"
    bridge_lib = sim_root / "exts" / "isaacsim.ros2.bridge" / env["ROS_DISTRO"] / "lib"
    old_ld = env.get("LD_LIBRARY_PATH", "")
    if bridge_lib.exists() and str(bridge_lib) not in old_ld.split(":"):
        env["LD_LIBRARY_PATH"] = f"{old_ld}:{bridge_lib}" if old_ld else str(bridge_lib)
    env.setdefault("RMW_IMPLEMENTATION", "rmw_cyclonedds_cpp")


def clean_ros_cli_env(env: dict[str, str], sim_root: Path) -> None:
    """Keep ROS CLI/profile subprocesses away from Isaac Sim bundled libraries."""
    ld_library_path = env.get("LD_LIBRARY_PATH", "")
    if not ld_library_path:
        return
    blocked_prefixes = (str(sim_root), "/opt/isaacsim")
    paths = [
        path
        for path in ld_library_path.split(":")
        if path and not path.startswith(blocked_prefixes)
    ]
    env["LD_LIBRARY_PATH"] = ":".join(paths)


def source_ros_env(env: dict[str, str], script: Path) -> dict[str, str]:
    if not script.exists():
        print(f"[run_trial] ROS env helper not found; continuing without it: {script}")
        return env
    command = f"source {shlex.quote(str(script))} >/dev/null && env -0"
    result = subprocess.run(
        ["bash", "-lc", command],
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
    )
    if result.returncode != 0:
        print("[run_trial] failed to source ROS env helper; continuing with current environment")
        print(result.stderr.decode(errors="replace").strip())
        return env
    sourced = env.copy()
    for item in result.stdout.split(b"\0"):
        if not item:
            continue
        key, _, value = item.partition(b"=")
        sourced[key.decode()] = value.decode(errors="surrogateescape")
    return sourced


def load_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def terminate_process(proc: subprocess.Popen[Any], name: str, timeout: float = 10.0) -> None:
    if proc.poll() is not None:
        return
    print(f"[run_trial] stopping {name} pid={proc.pid}")
    proc.send_signal(signal.SIGINT)
    try:
        proc.wait(timeout=timeout)
        return
    except subprocess.TimeoutExpired:
        pass
    proc.terminate()
    try:
        proc.wait(timeout=timeout)
        return
    except subprocess.TimeoutExpired:
        pass
    proc.kill()
    proc.wait()


def wait_for_topics(topics: list[str], timeout_sec: float, env: dict[str, str]) -> None:
    python = shutil.which("python3", path=env.get("PATH")) or sys.executable
    if python is None:
        print("[run_trial] python3 not found; skipping topic wait")
        time.sleep(min(timeout_sec, 5.0))
        return
    deadline = time.monotonic() + timeout_sec
    wanted = set(topics)
    while time.monotonic() < deadline:
        try:
            result = subprocess.run(
                [python, "-c", TOPIC_PROBE_SCRIPT],
                check=False,
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=3.0,
                env=env,
            )
        except (OSError, subprocess.TimeoutExpired):
            time.sleep(1.0)
            continue
        if result.returncode != 0:
            print("[run_trial] topic probe failed; retrying")
            if result.stderr:
                print(result.stderr.strip())
            time.sleep(1.0)
            continue
        seen = set(result.stdout.splitlines())
        if wanted.issubset(seen):
            print("[run_trial] required ROS topics are visible")
            return
        missing = sorted(wanted - seen)
        print(f"[run_trial] waiting for topics; missing={missing}")
        time.sleep(1.0)
    print("[run_trial] topic wait timed out; continuing anyway")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", required=True, type=Path, help="JSON command profile")
    parser.add_argument("--robot", default="rover", help="gole_isaacsim.py --robot value")
    parser.add_argument("--world", default="flat_grid", help="gole_isaacsim.py --world value")
    parser.add_argument("--headless", action="store_true", help="launch Isaac Sim headless")
    parser.add_argument("--record-bag", action="store_true", help="record a rosbag during the trial")
    parser.add_argument(
        "--no-launch-sim",
        action="store_true",
        help="assume Isaac Sim is already running; only run the ROS profile",
    )
    parser.add_argument("--skip-analysis", action="store_true", help="do not run analyze_trial.py after telemetry capture")
    parser.add_argument("--sim-warmup-sec", type=float, default=15.0)
    parser.add_argument("--topic-wait-sec", type=float, default=45.0)
    parser.add_argument("--sim-root", type=Path, default=Path("/home/soojik/isaacsim"))
    parser.add_argument("--scripts-root", type=Path, default=Path("/home/soojik/scripts"))
    parser.add_argument("--runs-dir", type=Path, default=Path("/home/soojik/isaacsim/rover_test_harness/runs"))
    parser.add_argument("--ros-domain-id", type=int, help="set ROS_DOMAIN_ID for both Isaac Sim and ROS profile")
    parser.add_argument(
        "--ros-env-script",
        type=Path,
        default=Path("/home/soojik/isaacsim/rover_test_harness/scripts/source_ros_env.sh"),
    )
    parser.add_argument("--python", default=sys.executable, help="Python executable for cmd_vel_profile.py")
    return parser.parse_args()


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(line_buffering=True)
    args = parse_args()
    profile = load_json(args.profile)
    profile_name = profile.get("name") or args.profile.stem
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = args.runs_dir / f"{timestamp}_{profile_name}"
    run_dir.mkdir(parents=True, exist_ok=True)

    copied_profile = run_dir / "profile.json"
    shutil.copy2(args.profile, copied_profile)

    base_env = os.environ.copy()
    if args.ros_domain_id is not None:
        base_env["ROS_DOMAIN_ID"] = str(args.ros_domain_id)
    ros_env = source_ros_env(base_env.copy(), args.ros_env_script)
    if args.ros_domain_id is not None:
        ros_env["ROS_DOMAIN_ID"] = str(args.ros_domain_id)
    clean_ros_cli_env(ros_env, args.sim_root)
    sim_env = base_env.copy()
    apply_isaac_ros_env(sim_env, args.sim_root)
    if args.ros_domain_id is not None:
        sim_env["ROS_DOMAIN_ID"] = str(args.ros_domain_id)
    sim_env.setdefault("PYTHONUNBUFFERED", "1")

    sim_proc: subprocess.Popen[Any] | None = None
    bag_proc: subprocess.Popen[Any] | None = None
    profile_proc: subprocess.Popen[Any] | None = None
    manifest: dict[str, Any] = {
        "profile": str(copied_profile),
        "robot": args.robot,
        "world": args.world,
        "headless": args.headless,
        "record_bag": args.record_bag,
        "ros_domain_id": args.ros_domain_id,
        "started_at": timestamp,
    }

    try:
        if not args.no_launch_sim:
            sim_log = (run_dir / "isaacsim.log").open("w", encoding="utf-8")
            sim_cmd = [
                str(args.sim_root / "python.sh"),
                str(args.scripts_root / "gole_isaacsim.py"),
                "--robot",
                args.robot,
                "--world",
                args.world,
                "--no-colliders",
            ]
            if args.headless:
                sim_cmd.append("--headless")
            print("[run_trial] launching Isaac Sim")
            print("[run_trial] " + " ".join(sim_cmd))
            sim_proc = subprocess.Popen(
                sim_cmd,
                stdout=sim_log,
                stderr=subprocess.STDOUT,
                env=sim_env,
                cwd=str(args.sim_root),
            )
            manifest["isaacsim_pid"] = sim_proc.pid
            time.sleep(args.sim_warmup_sec)

        wait_for_topics(
            ["/cmd_vel", profile.get("odom_topic", "/motor_driver_node/odom")],
            args.topic_wait_sec,
            ros_env,
        )

        if args.record_bag:
            bag_dir = run_dir / "bag"
            ros2 = shutil.which("ros2", path=ros_env.get("PATH"))
            if ros2 is None:
                print("[run_trial] ros2 not found; bag recording skipped")
            else:
                bag_cmd = [ros2, "bag", "record", "-o", str(bag_dir), *DEFAULT_TOPICS]
                print("[run_trial] starting rosbag record")
                bag_proc = subprocess.Popen(bag_cmd, cwd=str(run_dir), env=ros_env)
                manifest["bag_dir"] = str(bag_dir)

        profile_script = Path(__file__).with_name("cmd_vel_profile.py")
        telemetry = run_dir / "telemetry.csv"
        summary = run_dir / "summary.json"
        profile_cmd = [
            args.python,
            str(profile_script),
            "--profile",
            str(copied_profile),
            "--out",
            str(telemetry),
            "--summary",
            str(summary),
        ]
        print("[run_trial] running command profile")
        profile_proc = subprocess.Popen(profile_cmd, cwd=str(args.sim_root), env=ros_env)
        profile_rc = profile_proc.wait()
        manifest["profile_returncode"] = profile_rc
        manifest["telemetry"] = str(telemetry)
        manifest["summary"] = str(summary)
        if profile_rc != 0:
            return profile_rc

        if not args.skip_analysis:
            analyzer_script = Path(__file__).with_name("analyze_trial.py")
            if analyzer_script.exists():
                analysis_json = run_dir / "analysis.json"
                analysis_md = run_dir / "analysis.md"
                analysis_cmd = [
                    args.python,
                    str(analyzer_script),
                    "--telemetry",
                    str(telemetry),
                    "--profile",
                    str(copied_profile),
                    "--summary",
                    str(summary),
                    "--out-json",
                    str(analysis_json),
                    "--out-md",
                    str(analysis_md),
                ]
                print("[run_trial] analyzing telemetry")
                analysis_rc = subprocess.run(analysis_cmd, cwd=str(args.sim_root), env=base_env).returncode
                manifest["analysis_returncode"] = analysis_rc
                manifest["analysis_json"] = str(analysis_json)
                manifest["analysis_md"] = str(analysis_md)
                if analysis_rc != 0:
                    return analysis_rc
            else:
                print(f"[run_trial] analyzer not found; skipping: {analyzer_script}")
        return 0
    finally:
        if bag_proc is not None:
            terminate_process(bag_proc, "rosbag")
        if sim_proc is not None:
            terminate_process(sim_proc, "isaacsim", timeout=20.0)
        manifest["finished_at"] = datetime.now().strftime("%Y%m%d_%H%M%S")
        (run_dir / "trial_manifest.json").write_text(
            json.dumps(manifest, indent=2) + "\n",
            encoding="utf-8",
        )
        print(f"[run_trial] run directory: {run_dir}")


if __name__ == "__main__":
    raise SystemExit(main())
