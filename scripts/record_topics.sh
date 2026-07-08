#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [[ -f "$SCRIPT_DIR/source_ros_env.sh" ]]; then
  # shellcheck disable=SC1091
  source "$SCRIPT_DIR/source_ros_env.sh"
fi

out_dir="${1:-/home/soojik/isaacsim/rover_test_harness/runs/bag_$(date +%Y%m%d_%H%M%S)}"

topics=(
  /clock
  /tf
  /tf_static
  /cmd_vel
  /motor_driver_node/odom
  /rtf
  /front/scan_cloud
  /rear/scan_cloud
  /imu/data
)

if ! command -v ros2 >/dev/null 2>&1; then
  echo "ros2 command not found. Source ROS before recording." >&2
  exit 1
fi

mkdir -p "$(dirname "$out_dir")"

echo "Recording topics to: $out_dir"
printf '  %s\n' "${topics[@]}"

exec ros2 bag record -o "$out_dir" "${topics[@]}"
