#!/usr/bin/env python3
"""Publish a cmd_vel profile and record lightweight odometry telemetry.

This script is meant for the first manual and semi-automated Isaac Sim tests.
Start Isaac Sim separately, then run this script from a ROS-sourced terminal.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

try:
    import rclpy
    from rclpy.node import Node
    from geometry_msgs.msg import Twist
    from nav_msgs.msg import Odometry
    from std_msgs.msg import Float32
except ImportError as exc:  # pragma: no cover - exercised only in unsourced shells
    raise SystemExit(
        "ROS Python modules are unavailable. Source ROS first, for example:\n"
        "  source /opt/ros/humble/setup.bash\n"
        "  source <your_gole_ws>/install/setup.bash\n"
        f"Original import error: {exc}"
    )


def yaw_from_quaternion(x: float, y: float, z: float, w: float) -> float:
    siny_cosp = 2.0 * (w * z + x * y)
    cosy_cosp = 1.0 - 2.0 * (y * y + z * z)
    return math.atan2(siny_cosp, cosy_cosp)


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


class ProfileRunner(Node):
    def __init__(self, profile: dict[str, Any], out_path: Path, summary_path: Path | None):
        super().__init__("rover_cmd_vel_profile")
        self.profile = profile
        self.out_path = out_path
        self.summary_path = summary_path
        self.last_odom: OdomSample | None = None
        self.last_rtf: float | None = None
        self.samples = 0
        self.path_length = 0.0
        self.max_abs_odom_wz = 0.0
        self.max_abs_cmd_wz = 0.0
        self._last_path_xy: tuple[float, float] | None = None
        self._first_odom: OdomSample | None = None
        self._last_written_odom_stamp: float | None = None

        cmd_topic = profile.get("cmd_vel_topic", "/cmd_vel")
        odom_topic = profile.get("odom_topic", "/motor_driver_node/odom")
        rtf_topic = profile.get("rtf_topic", "/rtf")

        self.publisher = self.create_publisher(Twist, cmd_topic, 10)
        self.create_subscription(Odometry, odom_topic, self._on_odom, 30)
        self.create_subscription(Float32, rtf_topic, self._on_rtf, 10)

        self.get_logger().info(f"publishing Twist to {cmd_topic}")
        self.get_logger().info(f"recording odometry from {odom_topic}")

    def _on_odom(self, msg: Odometry) -> None:
        q = msg.pose.pose.orientation
        p = msg.pose.pose.position
        tw = msg.twist.twist
        sample = OdomSample(
            stamp_sec=stamp_to_sec(msg.header.stamp),
            x=float(p.x),
            y=float(p.y),
            yaw=yaw_from_quaternion(float(q.x), float(q.y), float(q.z), float(q.w)),
            vx=float(tw.linear.x),
            wz=float(tw.angular.z),
        )
        self.last_odom = sample
        if self._first_odom is None:
            self._first_odom = sample
        if self._last_path_xy is not None:
            dx = sample.x - self._last_path_xy[0]
            dy = sample.y - self._last_path_xy[1]
            step = math.hypot(dx, dy)
            if step < 1.0:
                self.path_length += step
        self._last_path_xy = (sample.x, sample.y)
        self.max_abs_odom_wz = max(self.max_abs_odom_wz, abs(sample.wz))

    def _on_rtf(self, msg: Float32) -> None:
        self.last_rtf = float(msg.data)

    def run(self) -> None:
        self.out_path.parent.mkdir(parents=True, exist_ok=True)
        rate_hz = float(self.profile.get("rate_hz", 20.0))
        period = 1.0 / rate_hz
        started_wall = time.monotonic()

        with self.out_path.open("w", newline="") as stream:
            writer = csv.DictWriter(
                stream,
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
            writer.writeheader()

            for step in self.profile.get("steps", []):
                self._run_step(step, period, started_wall, writer)

            settle = float(self.profile.get("settle_sec", 1.0))
            if settle > 0.0:
                self._run_step(
                    {
                        "label": "settle_zero",
                        "duration": settle,
                        "linear_x": 0.0,
                        "angular_z": 0.0,
                    },
                    period,
                    started_wall,
                    writer,
                )

        self._publish_cmd(0.0, 0.0)
        self._write_summary(time.monotonic() - started_wall)

    def _run_step(
        self,
        step: dict[str, Any],
        period: float,
        started_wall: float,
        writer: csv.DictWriter,
    ) -> None:
        label = str(step.get("label", "unnamed"))
        duration = float(step.get("duration", 0.0))
        linear_x = float(step.get("linear_x", 0.0))
        angular_z = float(step.get("angular_z", 0.0))
        self.max_abs_cmd_wz = max(self.max_abs_cmd_wz, abs(angular_z))
        deadline = time.monotonic() + duration
        self.get_logger().info(
            f"phase={label} duration={duration:.2f}s vx={linear_x:.3f} wz={angular_z:.3f}"
        )
        while time.monotonic() < deadline and rclpy.ok():
            loop_start = time.monotonic()
            self._publish_cmd(linear_x, angular_z)
            rclpy.spin_once(self, timeout_sec=0.0)
            self._write_row(writer, time.monotonic() - started_wall, label, linear_x, angular_z)
            sleep_for = period - (time.monotonic() - loop_start)
            if sleep_for > 0.0:
                time.sleep(sleep_for)

    def _publish_cmd(self, linear_x: float, angular_z: float) -> None:
        msg = Twist()
        msg.linear.x = linear_x
        msg.angular.z = angular_z
        self.publisher.publish(msg)

    def _write_row(
        self,
        writer: csv.DictWriter,
        wall_time_sec: float,
        phase: str,
        cmd_linear_x: float,
        cmd_angular_z: float,
    ) -> None:
        odom = self.last_odom
        writer.writerow(
            {
                "wall_time_sec": f"{wall_time_sec:.6f}",
                "phase": phase,
                "cmd_linear_x": f"{cmd_linear_x:.6f}",
                "cmd_angular_z": f"{cmd_angular_z:.6f}",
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

    def _write_summary(self, duration_wall_sec: float) -> None:
        if self.summary_path is None:
            return
        self.summary_path.parent.mkdir(parents=True, exist_ok=True)
        first = self._first_odom
        last = self.last_odom
        displacement = None
        final_pose = None
        if first is not None and last is not None:
            displacement = math.hypot(last.x - first.x, last.y - first.y)
            final_pose = {"x": last.x, "y": last.y, "yaw": last.yaw}

        summary = {
            "profile": self.profile.get("name", "unnamed"),
            "duration_wall_sec": duration_wall_sec,
            "samples": self.samples,
            "saw_odom": last is not None,
            "final_pose": final_pose,
            "final_displacement_m": displacement,
            "odom_path_length_m": self.path_length,
            "max_abs_odom_wz_radps": self.max_abs_odom_wz,
            "max_abs_cmd_wz_radps": self.max_abs_cmd_wz,
            "last_rtf": self.last_rtf,
        }
        self.summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
        self.get_logger().info(f"wrote summary: {self.summary_path}")


def load_profile(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as stream:
        profile = json.load(stream)
    if "steps" not in profile or not isinstance(profile["steps"], list):
        raise SystemExit(f"profile must contain a steps list: {path}")
    return profile


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", required=True, type=Path, help="JSON command profile")
    parser.add_argument("--out", required=True, type=Path, help="CSV telemetry output")
    parser.add_argument("--summary", type=Path, help="JSON summary output")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    profile = load_profile(args.profile)
    os.makedirs(args.out.parent, exist_ok=True)
    rclpy.init()
    runner = ProfileRunner(profile, args.out, args.summary)
    try:
        runner.run()
    finally:
        runner.destroy_node()
        rclpy.shutdown()


if __name__ == "__main__":
    main()
