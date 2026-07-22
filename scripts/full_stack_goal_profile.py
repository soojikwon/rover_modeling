#!/usr/bin/env python3
"""Publish a global goal/path and record full-stack closed-loop telemetry."""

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
from nav_msgs.msg import Odometry, Path as NavPath
from rclpy.node import Node
from rover_interfaces.msg import GlobalPathInfo, RobotInfo, Trajectory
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


def normalize_angle(angle: float) -> float:
    while angle > math.pi:
        angle -= 2.0 * math.pi
    while angle < -math.pi:
        angle += 2.0 * math.pi
    return angle


@dataclass
class OdomSample:
    stamp_sec: float
    x: float
    y: float
    yaw: float
    vx: float
    wz: float


@dataclass(frozen=True)
class GoalSpec:
    label: str
    forward_m: float
    lateral_m: float
    yaw_delta: float
    duration: float
    xy_goal_tolerance: float
    yaw_goal_tolerance: float
    points: int


SCENARIOS = {
    "short_goal_5m": GoalSpec(
        label="short_goal_5m",
        forward_m=5.0,
        lateral_m=5.0,
        yaw_delta=math.pi / 4.0,
        duration=24.0,
        xy_goal_tolerance=0.50,
        yaw_goal_tolerance=0.35,
        points=48,
    ),
    "diagonal_goal_10m": GoalSpec(
        label="diagonal_goal_10m",
        forward_m=10.0,
        lateral_m=10.0,
        yaw_delta=math.pi / 4.0,
        duration=36.0,
        xy_goal_tolerance=0.75,
        yaw_goal_tolerance=0.35,
        points=80,
    ),
    "turn_goal_2x8": GoalSpec(
        label="turn_goal_2x8",
        forward_m=2.0,
        lateral_m=8.0,
        yaw_delta=math.atan2(8.0, 2.0),
        duration=28.0,
        xy_goal_tolerance=0.55,
        yaw_goal_tolerance=0.30,
        points=64,
    ),
    "turn_goal_0x8": GoalSpec(
        label="turn_goal_0x8",
        forward_m=0.0,
        lateral_m=8.0,
        yaw_delta=math.pi / 2.0,
        duration=32.0,
        xy_goal_tolerance=0.60,
        yaw_goal_tolerance=0.35,
        points=64,
    ),
    "turn_goal_2x8_right": GoalSpec(
        label="turn_goal_2x8_right",
        forward_m=2.0,
        lateral_m=-8.0,
        yaw_delta=math.atan2(-8.0, 2.0),
        duration=28.0,
        xy_goal_tolerance=0.55,
        yaw_goal_tolerance=0.30,
        points=64,
    ),
    "turn_goal_0x8_right": GoalSpec(
        label="turn_goal_0x8_right",
        forward_m=0.0,
        lateral_m=-8.0,
        yaw_delta=-math.pi / 2.0,
        duration=32.0,
        xy_goal_tolerance=0.60,
        yaw_goal_tolerance=0.35,
        points=64,
    ),
}


class FullStackGoalProfile(Node):
    def __init__(self, args: argparse.Namespace):
        super().__init__("full_stack_goal_profile")
        self.args = args
        self.spec = SCENARIOS[args.scenario]
        self.out_path = args.out
        self.summary_path = args.summary
        self.out_path.parent.mkdir(parents=True, exist_ok=True)
        self.summary_path.parent.mkdir(parents=True, exist_ok=True)

        self.last_odom: OdomSample | None = None
        self.first_odom: OdomSample | None = None
        self.goal_start_odom: OdomSample | None = None
        self.goal_path: GlobalPathInfo | None = None
        self.last_cmd = Twist()
        self.last_local_trajectory: Trajectory | None = None
        self.last_rtf: float | None = None
        self.started_wall = time.monotonic()
        self.phase_started_sim: float | None = None
        self.phase = "settle_stop"
        self.reached_goal_sim_sec: float | None = None
        self.done = False
        self.samples = 0

        self.odom_pub = self.create_publisher(Odometry, "/odom", 10)
        self.robot_info_pub = self.create_publisher(RobotInfo, "/task_manager_node/robot_info", 10)
        self.global_path_pub = self.create_publisher(
            GlobalPathInfo, "/global_path_planner_node/global_path_info", 10
        )
        self.create_subscription(Odometry, args.odom_topic, self._on_odom, 30)
        self.create_subscription(Twist, "/cmd_vel", self._on_cmd_vel, 30)
        self.create_subscription(Float32, "/rtf", self._on_rtf, 10)
        self.create_subscription(Trajectory, "/local_path_planner_node/trajectory", self._on_local_trajectory, 10)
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
                "local_trajectory_type",
                "local_trajectory_points",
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
            self.phase_started_sim = self.last_odom.stamp_sec
            self.get_logger().info("received first odom sample")
        self.odom_pub.publish(msg)

    def _on_cmd_vel(self, msg: Twist) -> None:
        self.last_cmd = msg

    def _on_local_trajectory(self, msg: Trajectory) -> None:
        self.last_local_trajectory = msg

    def _on_rtf(self, msg: Float32) -> None:
        self.last_rtf = float(msg.data)

    def _elapsed_sim(self) -> float:
        if self.last_odom is None or self.phase_started_sim is None:
            return 0.0
        return max(0.0, self.last_odom.stamp_sec - self.phase_started_sim)

    def _make_goal_path(self, start: OdomSample) -> GlobalPathInfo:
        spec = self.spec
        cos_yaw = math.cos(start.yaw)
        sin_yaw = math.sin(start.yaw)
        goal_x = start.x + spec.forward_m * cos_yaw - spec.lateral_m * sin_yaw
        goal_y = start.y + spec.forward_m * sin_yaw + spec.lateral_m * cos_yaw
        goal_yaw = normalize_angle(start.yaw + spec.yaw_delta)

        path = NavPath()
        path.header.frame_id = "odom"
        path.header.stamp = self.get_clock().now().to_msg()
        count = max(4, int(spec.points))
        for index in range(count):
            ratio = index / float(count - 1)
            pose = PoseStamped()
            pose.header.frame_id = "odom"
            pose.header.stamp = path.header.stamp
            pose.pose.position.x = start.x + (goal_x - start.x) * ratio
            pose.pose.position.y = start.y + (goal_y - start.y) * ratio
            pose.pose.orientation = quaternion_from_yaw(start.yaw + spec.yaw_delta * ratio)
            path.poses.append(pose)

        info = GlobalPathInfo()
        info.start_marker_id = 0
        info.goal_marker_id = 1
        info.task_id = int(self.args.task_id)
        info.trajectory_type = self.args.trajectory_type
        info.path = path
        info.goal_marker_detected = True
        info.goal = Point(x=goal_x, y=goal_y, z=goal_yaw)
        info.xy_goal_tolerance = float(spec.xy_goal_tolerance)
        info.yaw_goal_tolerance = float(spec.yaw_goal_tolerance)
        info.is_final_arrived = False
        info.is_start_on_marker = True
        info.is_forward = True
        return info

    def _goal_error(self) -> tuple[float, float] | None:
        if self.goal_path is None or self.last_odom is None:
            return None
        dx = self.last_odom.x - self.goal_path.goal.x
        dy = self.last_odom.y - self.goal_path.goal.y
        position_error = math.hypot(dx, dy)
        yaw_error = abs(normalize_angle(self.last_odom.yaw - self.goal_path.goal.z))
        return position_error, yaw_error

    def _publish_robot_info(self, state: str) -> None:
        msg = RobotInfo()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.current_state = state
        msg.current_task_name = self.spec.label
        msg.system_ready = True
        self.robot_info_pub.publish(msg)

    def _publish_global_path(self, final_arrived: bool) -> None:
        if self.goal_path is None:
            return
        self.goal_path.path.header.stamp = self.get_clock().now().to_msg()
        for pose in self.goal_path.path.poses:
            pose.header.stamp = self.goal_path.path.header.stamp
        self.goal_path.is_final_arrived = final_arrived
        self.global_path_pub.publish(self.goal_path)

    def _on_timer(self) -> None:
        if self.done:
            return
        if self.last_odom is None:
            self._write_row()
            return

        if self.phase == "settle_stop":
            self._publish_robot_info("idle")
            if self._elapsed_sim() >= self.args.settle_sec:
                self.phase = self.spec.label
                self.phase_started_sim = self.last_odom.stamp_sec
                self.goal_start_odom = self.last_odom
                self.goal_path = self._make_goal_path(self.last_odom)
                self.get_logger().info(f"started scenario={self.spec.label}")
        elif self.phase == self.spec.label:
            self._publish_robot_info("run")
            goal_error = self._goal_error()
            if goal_error is not None:
                position_error, yaw_error = goal_error
                if (
                    self.reached_goal_sim_sec is None
                    and position_error <= self.spec.xy_goal_tolerance
                    and yaw_error <= self.spec.yaw_goal_tolerance
                ):
                    self.reached_goal_sim_sec = self.last_odom.stamp_sec - (self.phase_started_sim or self.last_odom.stamp_sec)
                    self.get_logger().info(f"reached goal at {self.reached_goal_sim_sec:.3f}s")
                    self.phase = "stop_final"
                    self.phase_started_sim = self.last_odom.stamp_sec
            if self.phase == self.spec.label and self._elapsed_sim() >= self.spec.duration:
                self.get_logger().warn("scenario duration elapsed before goal reached")
                self.phase = "stop_final"
                self.phase_started_sim = self.last_odom.stamp_sec

            self._publish_global_path(final_arrived=self.phase != self.spec.label)
        elif self.phase == "stop_final":
            self._publish_robot_info("idle")
            self._publish_global_path(final_arrived=True)
            if self._elapsed_sim() >= self.args.stop_sec:
                self._finish()
                self.done = True
                return

        self._write_row()

    def _write_row(self) -> None:
        odom = self.last_odom
        trajectory = self.last_local_trajectory
        self.writer.writerow(
            {
                "wall_time_sec": f"{time.monotonic() - self.started_wall:.6f}",
                "phase": self.phase,
                "cmd_linear_x": f"{float(self.last_cmd.linear.x):.6f}",
                "cmd_angular_z": f"{float(self.last_cmd.angular.z):.6f}",
                "odom_stamp_sec": "" if odom is None else f"{odom.stamp_sec:.6f}",
                "odom_x": "" if odom is None else f"{odom.x:.6f}",
                "odom_y": "" if odom is None else f"{odom.y:.6f}",
                "odom_yaw": "" if odom is None else f"{odom.yaw:.6f}",
                "odom_vx": "" if odom is None else f"{odom.vx:.6f}",
                "odom_wz": "" if odom is None else f"{odom.wz:.6f}",
                "local_trajectory_type": "" if trajectory is None else trajectory.trajectory_type,
                "local_trajectory_points": "" if trajectory is None else str(len(trajectory.poses)),
                "rtf": "" if self.last_rtf is None else f"{self.last_rtf:.6f}",
            }
        )
        self.samples += 1

    def _finish(self) -> None:
        self.stream.flush()
        self.stream.close()
        summary = {
            "scenario": self.args.scenario,
            "samples": self.samples,
            "reached_goal_sim_sec": self.reached_goal_sim_sec,
            "goal": None
            if self.goal_path is None
            else {
                "x": self.goal_path.goal.x,
                "y": self.goal_path.goal.y,
                "yaw": self.goal_path.goal.z,
                "xy_goal_tolerance": self.goal_path.xy_goal_tolerance,
                "yaw_goal_tolerance": self.goal_path.yaw_goal_tolerance,
            },
            "final_odom": None
            if self.last_odom is None
            else {
                "x": self.last_odom.x,
                "y": self.last_odom.y,
                "yaw": self.last_odom.yaw,
                "vx": self.last_odom.vx,
                "wz": self.last_odom.wz,
            },
        }
        self.summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        self.get_logger().info("finished full-stack goal profile")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--summary", required=True, type=Path)
    parser.add_argument("--scenario", choices=sorted(SCENARIOS), default="diagonal_goal_10m")
    parser.add_argument("--odom-topic", default="/motor_driver_node/odom")
    parser.add_argument("--rate-hz", type=float, default=20.0)
    parser.add_argument("--settle-sec", type=float, default=3.0)
    parser.add_argument("--stop-sec", type=float, default=4.0)
    parser.add_argument("--task-id", type=int, default=1)
    parser.add_argument("--trajectory-type", choices=["ackermann", "docking"], default="ackermann")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    rclpy.init()
    node = FullStackGoalProfile(args)
    try:
        while rclpy.ok() and not node.done:
            rclpy.spin_once(node, timeout_sec=0.2)
    finally:
        if not node.done:
            node._finish()
        node.destroy_node()
        rclpy.shutdown()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
