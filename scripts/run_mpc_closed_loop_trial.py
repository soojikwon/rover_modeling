#!/usr/bin/env python3
"""Run one Isaac Sim closed-loop trial through motion_controller/MPC."""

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


TOPIC_PROBE_SCRIPT = r"""
import rclpy

rclpy.init()
node = rclpy.create_node("mpc_closed_loop_topic_probe")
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
    ld_library_path = env.get("LD_LIBRARY_PATH", "")
    if not ld_library_path:
        return
    blocked_prefixes = (str(sim_root), "/opt/isaacsim")
    env["LD_LIBRARY_PATH"] = ":".join(
        path for path in ld_library_path.split(":") if path and not path.startswith(blocked_prefixes)
    )


def sanitize_env(env: dict[str, str]) -> dict[str, str]:
    clean: dict[str, str] = {}
    for key, value in env.items():
        if not key or "=" in key or "\x00" in key or "\x00" in value:
            continue
        # ros2cli daemon spawning can reject exported shell function names.
        if not (key[0].isalpha() or key[0] == "_"):
            continue
        if any(not (char.isalnum() or char == "_") for char in key):
            continue
        clean[key] = value
    return clean


def source_ros_env(env: dict[str, str], script: Path) -> dict[str, str]:
    command = f"source {shlex.quote(str(script))} >/dev/null && env -0"
    result = subprocess.run(
        ["bash", "-lc", command],
        check=False,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
    )
    if result.returncode != 0:
        raise SystemExit(result.stderr.decode(errors="replace"))
    sourced = env.copy()
    for item in result.stdout.split(b"\0"):
        if not item:
            continue
        key, _, value = item.partition(b"=")
        sourced[key.decode()] = value.decode(errors="surrogateescape")
    return sanitize_env(sourced)


def terminate_process(proc: subprocess.Popen[Any], name: str, timeout: float = 10.0) -> None:
    if proc.poll() is not None:
        return
    print(f"[run_mpc_closed_loop] stopping {name} pid={proc.pid}")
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


def run_command(command: list[str], env: dict[str, str], timeout: float = 10.0) -> subprocess.CompletedProcess[str]:
    return subprocess.run(command, check=False, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=env, timeout=timeout)


def wait_for_topics(topics: list[str], timeout_sec: float, env: dict[str, str]) -> bool:
    python = shutil.which("python3", path=env.get("PATH")) or sys.executable
    deadline = time.monotonic() + timeout_sec
    wanted = set(topics)
    while time.monotonic() < deadline:
        try:
            result = run_command([python, "-c", TOPIC_PROBE_SCRIPT], env, timeout=3.0)
        except subprocess.TimeoutExpired:
            time.sleep(1.0)
            continue
        if result.returncode == 0 and wanted.issubset(set(result.stdout.splitlines())):
            return True
        time.sleep(1.0)
    return False


def lifecycle_set(node_name: str, transition: str, env: dict[str, str], timeout_sec: float = 45.0) -> bool:
    ros2 = shutil.which("ros2", path=env.get("PATH"))
    if ros2 is None:
        raise SystemExit("ros2 command not found")
    deadline = time.monotonic() + timeout_sec
    node_names = [node_name]
    if node_name.startswith("/"):
        node_names.append(node_name[1:])
    else:
        node_names.append(f"/{node_name}")
    last_error = ""
    while time.monotonic() < deadline:
        for candidate in node_names:
            result = run_command([ros2, "lifecycle", "set", candidate, transition], env, timeout=5.0)
            if result.returncode == 0:
                return True
            last_error = (result.stderr or result.stdout).strip()
        time.sleep(1.0)
    if last_error:
        print(f"[run_mpc_closed_loop] lifecycle {transition} failed: {last_error}")
    return False


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model-profile", choices=["current", "candidate", "candidate_v2"], required=True)
    parser.add_argument("--variant-label")
    parser.add_argument("--rover-steady-vx-gain", type=float)
    parser.add_argument("--rover-steady-wz-gain", type=float)
    parser.add_argument("--rover-wz-time-constant-sec", type=float)
    parser.add_argument("--rover-ackermann-to-spin-delay-sec", type=float)
    parser.add_argument("--rover-spin-to-ackermann-delay-sec", type=float)
    parser.add_argument("--robot", default="rover")
    parser.add_argument("--world", default="flat_grid")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--no-launch-sim", action="store_true")
    parser.add_argument("--duration", type=float, default=28.0)
    parser.add_argument("--scenario", choices=["simple", "refined_stage3", "straight_characterization"], default="simple")
    parser.add_argument("--sim-warmup-sec", type=float, default=15.0)
    parser.add_argument("--topic-wait-sec", type=float, default=45.0)
    parser.add_argument("--ros-domain-id", type=int)
    parser.add_argument("--sim-root", type=Path, default=Path("/home/soojik/isaacsim"))
    parser.add_argument("--scripts-root", type=Path, default=Path("/home/soojik/scripts"))
    parser.add_argument("--runs-dir", type=Path, default=Path("/home/soojik/isaacsim/rover_test_harness/runs"))
    parser.add_argument("--ros-env-script", type=Path, default=Path("/home/soojik/isaacsim/rover_test_harness/scripts/source_ros_env.sh"))
    parser.add_argument("--params-file", type=Path, default=Path("/home/soojik/gole_ws/install/motion_controller/share/motion_controller/config/motion_controller_params.yaml"))
    return parser.parse_args()


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(line_buffering=True)
    args = parse_args()
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    variant_label = args.variant_label or args.model_profile
    run_dir = args.runs_dir / f"{timestamp}_mpc_closed_loop_{args.scenario}_{variant_label}"
    run_dir.mkdir(parents=True, exist_ok=True)
    ros_home = run_dir / "ros_home"
    ros_log_dir = run_dir / "ros_log"
    ros_home.mkdir(parents=True, exist_ok=True)
    ros_log_dir.mkdir(parents=True, exist_ok=True)

    base_env = os.environ.copy()
    if args.ros_domain_id is not None:
        base_env["ROS_DOMAIN_ID"] = str(args.ros_domain_id)
    ros_env = source_ros_env(base_env.copy(), args.ros_env_script)
    if args.ros_domain_id is not None:
        ros_env["ROS_DOMAIN_ID"] = str(args.ros_domain_id)
    ros_env["ROS_HOME"] = str(ros_home)
    ros_env["ROS_LOG_DIR"] = str(ros_log_dir)
    clean_ros_cli_env(ros_env, args.sim_root)
    ros_env = sanitize_env(ros_env)
    sim_env = base_env.copy()
    apply_isaac_ros_env(sim_env, args.sim_root)
    if args.ros_domain_id is not None:
        sim_env["ROS_DOMAIN_ID"] = str(args.ros_domain_id)
    sim_env["ROS_HOME"] = str(ros_home)
    sim_env["ROS_LOG_DIR"] = str(ros_log_dir)
    sim_env.setdefault("PYTHONUNBUFFERED", "1")
    sim_env = sanitize_env(sim_env)

    manifest: dict[str, Any] = {
        "model_profile": args.model_profile,
        "variant_label": variant_label,
        "rover_model_overrides": {
            "steady_vx_gain": args.rover_steady_vx_gain,
            "steady_wz_gain": args.rover_steady_wz_gain,
            "wz_time_constant_sec": args.rover_wz_time_constant_sec,
            "ackermann_to_spin_delay_sec": args.rover_ackermann_to_spin_delay_sec,
            "spin_to_ackermann_delay_sec": args.rover_spin_to_ackermann_delay_sec,
        },
        "scenario": args.scenario,
        "robot": args.robot,
        "world": args.world,
        "headless": args.headless,
        "ros_domain_id": args.ros_domain_id,
        "started_at": timestamp,
    }
    sim_proc: subprocess.Popen[Any] | None = None
    controller_proc: subprocess.Popen[Any] | None = None
    profile_proc: subprocess.Popen[Any] | None = None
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
            print("[run_mpc_closed_loop] launching Isaac Sim")
            sim_proc = subprocess.Popen(sim_cmd, stdout=sim_log, stderr=subprocess.STDOUT, env=sim_env, cwd=str(args.sim_root))
            manifest["isaacsim_pid"] = sim_proc.pid
            time.sleep(args.sim_warmup_sec)

        if not wait_for_topics(["/cmd_vel", "/motor_driver_node/odom"], args.topic_wait_sec, ros_env):
            print("[run_mpc_closed_loop] topic wait timed out; continuing")

        controller_log = (run_dir / "motion_controller.log").open("w", encoding="utf-8")
        ros2 = shutil.which("ros2", path=ros_env.get("PATH"))
        if ros2 is None:
            raise SystemExit("ros2 command not found")
        controller_cmd = [
            ros2,
            "run",
            "motion_controller",
            "motion_controller_node",
            "--ros-args",
            "-r",
            "__node:=motion_controller_node",
            "--params-file",
            str(args.params_file),
            "-p",
            "use_sim_time:=true",
            "-p",
            f"mpc.rover_model.profile:={args.model_profile}",
        ]
        rover_override_args = {
            "mpc.rover_model.steady_vx_gain": args.rover_steady_vx_gain,
            "mpc.rover_model.steady_wz_gain": args.rover_steady_wz_gain,
            "mpc.rover_model.wz_time_constant_sec": args.rover_wz_time_constant_sec,
            "mpc.rover_model.ackermann_to_spin_delay_sec": args.rover_ackermann_to_spin_delay_sec,
            "mpc.rover_model.spin_to_ackermann_delay_sec": args.rover_spin_to_ackermann_delay_sec,
        }
        for param_name, param_value in rover_override_args.items():
            if param_value is not None:
                controller_cmd.extend(["-p", f"{param_name}:={param_value}"])
        print("[run_mpc_closed_loop] launching motion_controller")
        controller_proc = subprocess.Popen(controller_cmd, stdout=controller_log, stderr=subprocess.STDOUT, env=ros_env)
        manifest["motion_controller_pid"] = controller_proc.pid

        if not lifecycle_set("/motion_controller_node", "configure", ros_env):
            raise SystemExit("failed to configure motion_controller_node")
        if not lifecycle_set("/motion_controller_node", "activate", ros_env):
            raise SystemExit("failed to activate motion_controller_node")

        telemetry = run_dir / "telemetry.csv"
        summary = run_dir / "summary.json"
        profile_log = (run_dir / "profile.log").open("w", encoding="utf-8")
        profile_cmd = [
            sys.executable,
            "/home/soojik/isaacsim/rover_test_harness/scripts/mpc_closed_loop_profile.py",
            "--out",
            str(telemetry),
            "--summary",
            str(summary),
            "--duration",
            str(args.duration),
            "--scenario",
            args.scenario,
        ]
        print("[run_mpc_closed_loop] running closed-loop profile")
        profile_proc = subprocess.Popen(profile_cmd, stdout=profile_log, stderr=subprocess.STDOUT, env=ros_env)
        profile_return = profile_proc.wait()
        manifest["profile_returncode"] = profile_return

        analyze_cmd = [
            sys.executable,
            "/home/soojik/isaacsim/rover_test_harness/scripts/analyze_trial.py",
            "--telemetry",
            str(telemetry),
            "--summary",
            str(summary),
            "--out-json",
            str(run_dir / "analysis.json"),
            "--out-md",
            str(run_dir / "analysis.md"),
        ]
        subprocess.run(analyze_cmd, check=False, env=ros_env)
        return profile_return
    finally:
        if controller_proc is not None:
            terminate_process(controller_proc, "motion_controller")
        if sim_proc is not None:
            terminate_process(sim_proc, "isaacsim")
        manifest["finished_at_wall_time"] = time.time()
        (run_dir / "trial_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
