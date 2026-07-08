#!/usr/bin/env python3
"""Feed a simple pallet_docking trajectory to motion_controller and record telemetry."""

from __future__ import annotations

import argparse
import csv
import json
import math
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import rclpy
from geometry_msgs.msg import Point, PoseStamped, Quaternion, Twist
from nav_msgs.msg import Odometry
from rclpy.node import Node
from rover_interfaces.msg import RobotInfo, Trajectory
from std_msgs.msg import Float32


def yaw_from_quaternion(q: Quaternion) -> float:
    siny_cosp = 2.0 * (q.w * q.z + q.x * q.y)
    cosy_cosp = 1.0 - 2.0 * (q.y * q.y + q.z * q.z)
    return math.atan2(siny_cosp, cosy_cosp)


def quaternion_from_yaw(yaw: float) -> Quaternion:
    q = Quaternion()
    q.z = math.sin(yaw * 0.5)
    q.w = math.cos(yaw * 0.5)
    return q


def stamp_to_sec(stamp: Any) -> float:
    return float(stamp.sec) + float(stamp.nanosec) * 1e-9


@dataclass
class OdomSample:
    stamp_sec: float
    x: float
    y: float
    yaw: float
    vx: float
    wz: float


@dataclass
class PhaseSpec:
    label: str
    duration: float
    mode: str
    length: float = 0.0
    lateral_offset: float = 0.0
    yaw_delta: float = 0.0
    target_speed: float = 0.25
    points: int = 20


class MpcClosedLoopProfile(Node):
    def __init__(self, args: argparse.Namespace):
        super().__init__("mpc_closed_loop_profile")
        self.args = args
        self.out_path = args.out
        self.summary_path = args.summary
        self.out_path.parent.mkdir(parents=True, exist_ok=True)
        if self.summary_path is not None:
            self.summary_path.parent.mkdir(parents=True, exist_ok=True)

        self.last_odom: OdomSample | None = None
        self.first_odom: OdomSample | None = None
        self.last_cmd = Twist()
        self.last_rtf: float | None = None
        self.trajectory: Trajectory | None = None
        self.started_wall = time.monotonic()
        self.phases = self._make_phases()
        self.phase_index = 0
        self.phase_started_wall = self.started_wall
        self.phase_trajectory_initialized = False
        self.samples = 0
        self.done = False
        self.last_written_odom_stamp: float | None = None
        self.get_logger().info(f"phase={self.phases[0].label}")

        self.odom_pub = self.create_publisher(Odometry, "/odom", 10)
        self.robot_info_pub = self.create_publisher(RobotInfo, "/task_manager_node/robot_info", 10)
        self.trajectory_pub = self.create_publisher(Trajectory, "/local_path_planner_node/trajectory", 10)
        self.create_subscription(Odometry, args.odom_topic, self._on_odom, 30)
        self.create_subscription(Twist, "/cmd_vel", self._on_cmd_vel, 30)
        self.create_subscription(Float32, "/rtf", self._on_rtf, 10)
        self.timer = self.create_timer(1.0 / args.rate_hz, self._on_timer)

        self.stream = self.out_path.open("w", newline="", encoding="utf-8")
        self.writer = csv.DictWriter(
            self.stream,
            fieldnames=[
                "wall_time_sec",
                "phase",
                "cmd_linear_x",
                "cmd_angular_z",
                "odom_stamp_sec",
                "odom_x",
                "odom_y",
                "odom_yaw",
                "odom_vx",
                "odom_wz",
                "rtf",
            ],
        )
        self.writer.writeheader()

    def _on_odom(self, msg: Odometry) -> None:
        q = msg.pose.pose.orientation
        p = msg.pose.pose.position
        tw = msg.twist.twist
        self.last_odom = OdomSample(
            stamp_sec=stamp_to_sec(msg.header.stamp),
            x=float(p.x),
            y=float(p.y),
            yaw=yaw_from_quaternion(q),
            vx=float(tw.linear.x),
            wz=float(tw.angular.z),
        )
        if self.first_odom is None:
            self.first_odom = self.last_odom
            self.get_logger().info("received first odom sample")
        self.odom_pub.publish(msg)

    def _on_cmd_vel(self, msg: Twist) -> None:
        self.last_cmd = msg

    def _on_rtf(self, msg: Float32) -> None:
        self.last_rtf = float(msg.data)

    def _make_phases(self) -> list[PhaseSpec]:
        if self.args.scenario == "straight_characterization":
            return [
                PhaseSpec("settle_stop", 3.0, "stop"),
                PhaseSpec("straight_low", 8.0, "trajectory", length=0.8, target_speed=0.15, points=16),
                PhaseSpec("stop_after_low", 4.0, "stop"),
                PhaseSpec("straight_mid", 8.0, "trajectory", length=1.2, target_speed=0.25, points=20),
                PhaseSpec("stop_after_mid", 4.0, "stop"),
                PhaseSpec("straight_high", 8.0, "trajectory", length=1.6, target_speed=0.35, points=24),
                PhaseSpec("stop_final", 4.0, "stop"),
            ]
        if self.args.scenario == "refined_stage3":
            return [
                PhaseSpec("settle_stop", 3.0, "stop"),
                PhaseSpec("straight_tracking", 8.0, "trajectory", length=1.2, target_speed=0.25, points=20),
                PhaseSpec("stop_after_straight", 4.0, "stop"),
                PhaseSpec("curve_left", 8.0, "trajectory", length=1.0, lateral_offset=0.30, yaw_delta=0.35, target_speed=0.22, points=24),
                PhaseSpec("stop_after_curve_left", 4.0, "stop"),
                PhaseSpec("curve_right", 8.0, "trajectory", length=1.0, lateral_offset=-0.30, yaw_delta=-0.35, target_speed=0.22, points=24),
                PhaseSpec("stop_final", 4.0, "stop"),
            ]
        return [
            PhaseSpec(
                "mpc_closed_loop",
                self.args.duration,
                "trajectory",
                length=self.args.length,
                lateral_offset=self.args.lateral_offset,
                yaw_delta=self.args.yaw_delta,
                target_speed=self.args.target_speed,
                points=self.args.points,
            )
        ]

    def _current_phase(self) -> PhaseSpec | None:
        if self.phase_index >= len(self.phases):
            return None
        return self.phases[self.phase_index]

    def _advance_phase_if_needed(self) -> None:
        while True:
            phase = self._current_phase()
            if phase is None:
                self._finish()
                self.done = True
                return
            if time.monotonic() - self.phase_started_wall < phase.duration:
                return
            self.phase_index += 1
            self.phase_started_wall = time.monotonic()
            self.phase_trajectory_initialized = False
            self.trajectory = None
            next_phase = self._current_phase()
            if next_phase is None:
                self._finish()
                self.done = True
                return
            self.get_logger().info(f"phase={next_phase.label}")

    def _make_trajectory(self, start: OdomSample, phase: PhaseSpec) -> Trajectory:
        trajectory = Trajectory()
        trajectory.header.frame_id = "odom"
        trajectory.trajectory_type = "pallet_docking"
        trajectory.is_forward = True
        trajectory.goal_marker_detected = True
        trajectory.xy_goal_tolerance = 0.08
        trajectory.yaw_goal_tolerance = 0.12
        trajectory.total_distance = float(phase.length)
        trajectory.estimated_duration = float(phase.duration)

        count = max(4, int(phase.points))
        cos_yaw = math.cos(start.yaw)
        sin_yaw = math.sin(start.yaw)
        final_yaw = start.yaw + phase.yaw_delta
        for index in range(count):
            ratio = index / float(count - 1)
            forward = phase.length * ratio
            lateral = phase.lateral_offset * math.sin(math.pi * ratio)
            x = start.x + forward * cos_yaw - lateral * sin_yaw
            y = start.y + forward * sin_yaw + lateral * cos_yaw
            yaw = start.yaw + phase.yaw_delta * ratio

            pose = PoseStamped()
            pose.header.frame_id = "odom"
            pose.pose.position.x = x
            pose.pose.position.y = y
            pose.pose.orientation = quaternion_from_yaw(yaw)
            trajectory.poses.append(pose)
            trajectory.linear_velocities.append(float(phase.target_speed))
            trajectory.angular_velocities.append(0.0)

        trajectory.goal = Point(x=trajectory.poses[-1].pose.position.x, y=trajectory.poses[-1].pose.position.y, z=final_yaw)
        return trajectory

    def _on_timer(self) -> None:
        self._advance_phase_if_needed()
        if self.done:
            return
        phase = self._current_phase()
        if phase is None:
            return

        now = self.get_clock().now().to_msg()
        robot_info = RobotInfo()
        robot_info.header.stamp = now
        robot_info.current_state = "run" if phase.mode == "trajectory" else "idle"
        robot_info.system_ready = True
        self.robot_info_pub.publish(robot_info)

        if phase.mode == "trajectory" and self.last_odom is not None and not self.phase_trajectory_initialized:
            self.trajectory = self._make_trajectory(self.last_odom, phase)
            self.phase_trajectory_initialized = True
            self.get_logger().info(f"initialized trajectory for phase={phase.label}")

        if phase.mode == "trajectory" and self.trajectory is not None:
            self.trajectory.header.stamp = now
            self.trajectory_pub.publish(self.trajectory)

        self._write_row(phase.label)

    def _write_row(self, phase_label: str) -> None:
        odom = self.last_odom
        self.writer.writerow(
            {
                "wall_time_sec": f"{time.monotonic() - self.started_wall:.6f}",
                "phase": phase_label,
                "cmd_linear_x": f"{float(self.last_cmd.linear.x):.6f}",
                "cmd_angular_z": f"{float(self.last_cmd.angular.z):.6f}",
                "odom_stamp_sec": "" if odom is None else f"{odom.stamp_sec:.6f}",
                "odom_x": "" if odom is None else f"{odom.x:.6f}",
                "odom_y": "" if odom is None else f"{odom.y:.6f}",
                "odom_yaw": "" if odom is None else f"{odom.yaw:.6f}",
                "odom_vx": "" if odom is None else f"{odom.vx:.6f}",
                "odom_wz": "" if odom is None else f"{odom.wz:.6f}",
                "rtf": "" if self.last_rtf is None else f"{self.last_rtf:.6f}",
            }
        )
        self.samples += 1

    def _finish(self) -> None:
        self.stream.flush()
        self.stream.close()
        if self.summary_path is None:
            return
        first = self.first_odom
        last = self.last_odom
        displacement = None
        final_pose = None
        if first is not None and last is not None:
            displacement = math.hypot(last.x - first.x, last.y - first.y)
            final_pose = {"x": last.x, "y": last.y, "yaw": last.yaw}
        summary = {
            "samples": self.samples,
            "duration_wall_sec": time.monotonic() - self.started_wall,
            "final_displacement_m": displacement,
            "final_pose": final_pose,
        }
        self.summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--summary", type=Path)
    parser.add_argument("--odom-topic", default="/motor_driver_node/odom")
    parser.add_argument("--duration", type=float, default=28.0)
    parser.add_argument("--scenario", choices=["simple", "refined_stage3", "straight_characterization"], default="simple")
    parser.add_argument("--rate-hz", type=float, default=25.0)
    parser.add_argument("--length", type=float, default=1.0)
    parser.add_argument("--lateral-offset", type=float, default=0.25)
    parser.add_argument("--yaw-delta", type=float, default=0.35)
    parser.add_argument("--target-speed", type=float, default=0.25)
    parser.add_argument("--points", type=int, default=20)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    rclpy.init()
    node = MpcClosedLoopProfile(args)
    try:
        while rclpy.ok() and not node.done:
            rclpy.spin_once(node, timeout_sec=0.1)
    finally:
        if not node.stream.closed:
            node._finish()
        node.destroy_node()
        rclpy.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
