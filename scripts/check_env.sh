#!/usr/bin/env bash
set -u

ISAACSIM_ROOT="${ISAACSIM_ROOT:-/home/soojik/isaacsim}"
GOLE_ISAAC_SCRIPTS="${GOLE_ISAAC_SCRIPTS:-/home/soojik/scripts}"
GOLE_WS="${GOLE_WS:-/home/soojik/gole_ws}"
GOLE_ROS_ENV="${GOLE_ROS_ENV:-$ISAACSIM_ROOT/rover_test_harness/scripts/source_ros_env.sh}"
ROVER_USD="${ROVER_USD:-$ISAACSIM_ROOT/assets/robots/rover/rover/rover.usd}"

failures=0

check_file() {
  local path="$1"
  local label="$2"
  if [[ -e "$path" ]]; then
    echo "[ok] $label: $path"
  else
    echo "[missing] $label: $path"
    failures=$((failures + 1))
  fi
}

echo "== Rover Isaac Sim environment check =="
echo "host: $(hostname)"
echo "date: $(date -Is)"
echo

check_file "$ISAACSIM_ROOT/python.sh" "Isaac Sim python.sh"
check_file "$ISAACSIM_ROOT/setup_ros_env.sh" "Isaac Sim ROS env script"
check_file "$GOLE_ISAAC_SCRIPTS/gole_isaacsim.py" "GOLE Isaac launcher"
check_file "$GOLE_ROS_ENV" "GOLE ROS env helper"
check_file "$GOLE_WS/install/setup.bash" "GOLE workspace overlay"
check_file "$ROVER_USD" "Rover USD"
echo

if command -v nvidia-smi >/dev/null 2>&1; then
  if nvidia-smi >/tmp/rover_harness_nvidia_smi.txt 2>&1; then
    echo "[ok] nvidia-smi"
    sed -n '1,12p' /tmp/rover_harness_nvidia_smi.txt
  else
    echo "[fail] nvidia-smi is present but cannot talk to the NVIDIA driver"
    sed -n '1,12p' /tmp/rover_harness_nvidia_smi.txt
    failures=$((failures + 1))
  fi
else
  echo "[missing] nvidia-smi"
  failures=$((failures + 1))
fi
echo

if [[ -n "${DISPLAY:-}" ]]; then
  echo "[ok] DISPLAY=$DISPLAY"
else
  echo "[warn] DISPLAY is empty. GUI launch needs Remmina/XFCE/X forwarding; headless may still work."
fi

if [[ -f "$GOLE_ROS_ENV" ]]; then
  set +u
  # shellcheck disable=SC1090
  source "$GOLE_ROS_ENV"
  set -u
  echo "[ok] sourced GOLE ROS env helper"
elif [[ -n "${ROS_DISTRO:-}" ]]; then
  echo "[ok] ROS_DISTRO=$ROS_DISTRO"
elif [[ -f /opt/ros/humble/setup.bash ]]; then
  set +u
  # shellcheck disable=SC1091
  source /opt/ros/humble/setup.bash
  set -u
  echo "[ok] sourced /opt/ros/humble/setup.bash for this check"
else
  echo "[warn] ROS_DISTRO is empty and /opt/ros/humble/setup.bash was not found"
fi

if command -v ros2 >/dev/null 2>&1; then
  echo "[ok] ros2: $(command -v ros2)"
  ros2 --help >/dev/null 2>&1 || echo "[warn] ros2 exists but did not run cleanly"
  for pkg in plant_bringup vision_processing local_path_planner task_manager; do
    if ros2 pkg prefix "$pkg" >/dev/null 2>&1; then
      echo "[ok] ROS package: $pkg"
    else
      echo "[missing] ROS package: $pkg"
      failures=$((failures + 1))
    fi
  done
else
  echo "[warn] ros2 command not found. Source ROS before running ROS-side harness scripts."
fi

python3 - <<'PY'
import importlib.util

required = ["rclpy", "geometry_msgs", "nav_msgs", "std_msgs"]
missing = [name for name in required if importlib.util.find_spec(name) is None]
if missing:
    print("[warn] missing Python ROS modules: " + ", ".join(missing))
    print("       Source /opt/ros/humble/setup.bash and your workspace install/setup.bash before running profiles.")
else:
    print("[ok] Python ROS modules: rclpy geometry_msgs nav_msgs std_msgs")
PY

echo
if [[ "$failures" -eq 0 ]]; then
  echo "Environment check finished without hard failures."
else
  echo "Environment check found $failures hard failure(s). Fix those before running Isaac Sim."
fi

exit "$failures"
