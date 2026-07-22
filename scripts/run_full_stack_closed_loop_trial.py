#!/usr/bin/env python3
"""Run one Isaac Sim full-stack trial through local_path_planner and motion_controller."""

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
node = rclpy.create_node("full_stack_topic_probe")
try:
    rclpy.spin_once(node, timeout_sec=0.2)
    for name, _types in sorted(node.get_topic_names_and_types()):
        print(name)
finally:
    node.destroy_node()
    rclpy.shutdown()
"""


class TrialInterrupted(RuntimeError):
    """Raised when the batch runner asks this trial to stop cleanly."""

    def __init__(self, signum: int) -> None:
        super().__init__(f"trial interrupted by signal {signum}")
        self.signum = signum


def handle_termination_signal(signum: int, _frame: Any) -> None:
    raise TrialInterrupted(signum)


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
        try:
            os.killpg(proc.pid, 0)
        except ProcessLookupError:
            return
    print(f"[run_full_stack] stopping {name} pid={proc.pid}")
    try:
        os.killpg(proc.pid, signal.SIGINT)
    except ProcessLookupError:
        return
    try:
        proc.wait(timeout=timeout)
        return
    except subprocess.TimeoutExpired:
        pass
    try:
        os.killpg(proc.pid, signal.SIGTERM)
    except ProcessLookupError:
        return
    try:
        proc.wait(timeout=timeout)
        return
    except subprocess.TimeoutExpired:
        pass
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:
        return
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
    acceptable_states = {
        "configure": {"inactive", "active"},
        "activate": {"active"},
    }
    while time.monotonic() < deadline:
        for candidate in node_names:
            result = run_command(
                [
                    ros2,
                    "lifecycle",
                    "set",
                    "--no-daemon",
                    "--spin-time",
                    "2.0",
                    candidate,
                    transition,
                ],
                env,
                timeout=8.0,
            )
            if result.returncode == 0:
                return True
            last_error = (result.stderr or result.stdout).strip()
            state_result = run_command(
                [
                    ros2,
                    "lifecycle",
                    "get",
                    "--no-daemon",
                    "--spin-time",
                    "2.0",
                    candidate,
                ],
                env,
                timeout=8.0,
            )
            if state_result.returncode == 0:
                state = state_result.stdout.strip().split(maxsplit=1)[0].lower()
                if state in acceptable_states.get(transition, set()):
                    print(
                        f"[run_full_stack] lifecycle {candidate} already {state}; "
                        f"treating {transition} as complete"
                    )
                    return True
        time.sleep(1.0)
    if last_error:
        print(f"[run_full_stack] lifecycle {transition} failed for {node_name}: {last_error}")
    return False


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--variant-label", required=True)
    parser.add_argument(
        "--model-profile",
        choices=[
            "current",
            "candidate",
            "candidate_v2",
            "straight_stop_characterized",
            "straight_stop_ackermann_characterized",
            "straight_stop_ackermann_spin_characterized",
            "straight_stop_ackermann_spin_transition_characterized",
            "isaac_lab_characterized",
        ],
        required=True,
    )
    parser.add_argument(
        "--scenario",
        choices=[
            "short_goal_5m",
            "diagonal_goal_10m",
            "turn_goal_2x8",
            "turn_goal_0x8",
            "turn_goal_2x8_right",
            "turn_goal_0x8_right",
        ],
        default="diagonal_goal_10m",
    )
    parser.add_argument("--local-predict-time", type=float, required=True)
    parser.add_argument("--local-heading-cost-gain", type=float, required=True)
    parser.add_argument("--local-goal-cost-gain", type=float)
    parser.add_argument("--local-path-cost-gain", type=float)
    parser.add_argument("--profile-task-id", type=int, default=1)
    parser.add_argument("--profile-trajectory-type", choices=["ackermann", "docking"], default="ackermann")
    parser.add_argument("--robot", default="rover")
    parser.add_argument("--world", default="flat_grid")
    parser.add_argument("--headless", action="store_true")
    parser.add_argument("--no-launch-sim", action="store_true")
    parser.add_argument("--sim-warmup-sec", type=float, default=15.0)
    parser.add_argument("--topic-wait-sec", type=float, default=45.0)
    parser.add_argument("--ros-domain-id", type=int)
    parser.add_argument("--sim-root", type=Path, default=Path("/home/soojik/isaacsim"))
    parser.add_argument("--scripts-root", type=Path, default=Path("/home/soojik/scripts"))
    parser.add_argument("--runs-dir", type=Path, default=Path("/home/soojik/isaacsim/rover_test_harness/runs"))
    parser.add_argument("--ros-env-script", type=Path, default=Path("/home/soojik/isaacsim/rover_test_harness/scripts/source_ros_env.sh"))
    parser.add_argument(
        "--local-params-file",
        type=Path,
        default=Path("/home/soojik/gole_ws/src/gole_plant/path_planning/local_path_planner/config/local_path_planner_params.yaml"),
    )
    parser.add_argument(
        "--controller-params-file",
        type=Path,
        default=Path("/home/soojik/gole_ws/src/gole_plant/motion_controller/config/motion_controller_params.yaml"),
    )
    return parser.parse_args()


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(line_buffering=True)
    args = parse_args()
    signal.signal(signal.SIGTERM, handle_termination_signal)
    signal.signal(signal.SIGINT, handle_termination_signal)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = args.runs_dir / f"{timestamp}_full_stack_{args.scenario}_{args.variant_label}"
    run_dir.mkdir(parents=True, exist_ok=True)
    ros_home = run_dir / "ros_home"
    ros_log_dir = run_dir / "ros_log"
    mpc_debug_trace = run_dir / "mpc_debug_trace.csv"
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
    ros_env["MPC_DEBUG_TRACE_PATH"] = str(mpc_debug_trace)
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
        "variant_label": args.variant_label,
        "model_profile": args.model_profile,
        "scenario": args.scenario,
        "local_path_planner": {
            "predict_time": args.local_predict_time,
            "heading_cost_gain": args.local_heading_cost_gain,
            "goal_cost_gain": args.local_goal_cost_gain,
            "path_cost_gain": args.local_path_cost_gain,
            "params_file": str(args.local_params_file),
        },
        "profile": {
            "task_id": args.profile_task_id,
            "trajectory_type": args.profile_trajectory_type,
        },
        "motion_controller": {
            "params_file": str(args.controller_params_file),
            "mpc_debug_trace": str(mpc_debug_trace),
        },
        "robot": args.robot,
        "world": args.world,
        "headless": args.headless,
        "ros_domain_id": args.ros_domain_id,
        "started_at": timestamp,
    }

    sim_proc: subprocess.Popen[Any] | None = None
    local_proc: subprocess.Popen[Any] | None = None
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
            print("[run_full_stack] launching Isaac Sim")
            sim_proc = subprocess.Popen(
                sim_cmd,
                stdout=sim_log,
                stderr=subprocess.STDOUT,
                env=sim_env,
                cwd=str(args.sim_root),
                start_new_session=True,
            )
            manifest["isaacsim_pid"] = sim_proc.pid
            time.sleep(args.sim_warmup_sec)

        if not wait_for_topics(["/cmd_vel", "/motor_driver_node/odom"], args.topic_wait_sec, ros_env):
            print("[run_full_stack] topic wait timed out; continuing")

        ros2 = shutil.which("ros2", path=ros_env.get("PATH"))
        if ros2 is None:
            raise SystemExit("ros2 command not found")

        local_log = (run_dir / "local_path_planner.log").open("w", encoding="utf-8")
        local_cmd = [
            ros2,
            "run",
            "local_path_planner",
            "local_path_planner_node",
            "--ros-args",
            "-r",
            "__node:=local_path_planner_node",
            "--params-file",
            str(args.local_params_file),
            "-p",
            "use_sim_time:=true",
            "-p",
            f"dwa.predict_time:={args.local_predict_time}",
            "-p",
            f"dwa.heading_cost_gain:={args.local_heading_cost_gain}",
        ]
        if args.local_goal_cost_gain is not None:
            local_cmd.extend(["-p", f"dwa.goal_cost_gain:={args.local_goal_cost_gain}"])
        if args.local_path_cost_gain is not None:
            local_cmd.extend(["-p", f"dwa.path_cost_gain:={args.local_path_cost_gain}"])
        print("[run_full_stack] launching local_path_planner")
        local_proc = subprocess.Popen(
            local_cmd,
            stdout=local_log,
            stderr=subprocess.STDOUT,
            env=ros_env,
            start_new_session=True,
        )
        manifest["local_path_planner_pid"] = local_proc.pid

        controller_log = (run_dir / "motion_controller.log").open("w", encoding="utf-8")
        controller_cmd = [
            ros2,
            "run",
            "motion_controller",
            "motion_controller_node",
            "--ros-args",
            "-r",
            "__node:=motion_controller_node",
            "--params-file",
            str(args.controller_params_file),
            "-p",
            "use_sim_time:=true",
            "-p",
            f"mpc.rover_model.profile:={args.model_profile}",
        ]
        print("[run_full_stack] launching motion_controller")
        controller_proc = subprocess.Popen(
            controller_cmd,
            stdout=controller_log,
            stderr=subprocess.STDOUT,
            env=ros_env,
            start_new_session=True,
        )
        manifest["motion_controller_pid"] = controller_proc.pid

        if not lifecycle_set("/local_path_planner_node", "configure", ros_env):
            raise SystemExit("failed to configure local_path_planner_node")
        if not lifecycle_set("/local_path_planner_node", "activate", ros_env):
            raise SystemExit("failed to activate local_path_planner_node")
        if not lifecycle_set("/motion_controller_node", "configure", ros_env):
            raise SystemExit("failed to configure motion_controller_node")
        if not lifecycle_set("/motion_controller_node", "activate", ros_env):
            raise SystemExit("failed to activate motion_controller_node")

        telemetry = run_dir / "telemetry.csv"
        summary = run_dir / "summary.json"
        profile_log = (run_dir / "profile.log").open("w", encoding="utf-8")
        profile_cmd = [
            sys.executable,
            "/home/soojik/isaacsim/rover_test_harness/scripts/full_stack_goal_profile.py",
            "--out",
            str(telemetry),
            "--summary",
            str(summary),
            "--scenario",
            args.scenario,
            "--task-id",
            str(args.profile_task_id),
            "--trajectory-type",
            args.profile_trajectory_type,
        ]
        print("[run_full_stack] running full-stack profile")
        profile_proc = subprocess.Popen(
            profile_cmd,
            stdout=profile_log,
            stderr=subprocess.STDOUT,
            env=ros_env,
            start_new_session=True,
        )
        profile_return = profile_proc.wait()
        manifest["profile_returncode"] = profile_return
        reached_goal = False
        if summary.exists():
            try:
                profile_summary = json.loads(summary.read_text(encoding="utf-8"))
                reached_goal = profile_summary.get("reached_goal_sim_sec") is not None
            except (json.JSONDecodeError, OSError):
                reached_goal = False
        manifest["reached_goal"] = reached_goal
        if profile_return == 0 and not reached_goal:
            print("[run_full_stack] profile finished without reaching the goal")
            profile_return = 2
        manifest["trial_returncode"] = profile_return

        evaluate_cmd = [
            sys.executable,
            "/home/soojik/isaacsim/rover_test_harness/scripts/evaluate_goal_performance.py",
            "--telemetry",
            str(telemetry),
            "--variant",
            args.variant_label,
            "--scenario",
            args.scenario,
            "--out-json",
            str(run_dir / "goal_performance.json"),
            "--out-md",
            str(run_dir / "goal_performance.md"),
        ]
        subprocess.run(evaluate_cmd, check=False, env=ros_env)
        return profile_return
    except TrialInterrupted as exc:
        print(f"[run_full_stack] interrupted by signal {exc.signum}; cleaning up")
        return 128 + exc.signum
    finally:
        for proc, name in [
            (profile_proc, "full_stack_goal_profile"),
            (controller_proc, "motion_controller"),
            (local_proc, "local_path_planner"),
            (sim_proc, "isaacsim"),
        ]:
            if proc is not None:
                terminate_process(proc, name)
        manifest["finished_at_wall_time"] = time.time()
        (run_dir / "trial_manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
