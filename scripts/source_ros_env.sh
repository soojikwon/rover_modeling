#!/usr/bin/env bash
# Source ROS 2 Humble and the local GOLE workspace for Isaac Sim harness tools.

_return_or_exit() {
  local code="$1"
  return "$code" 2>/dev/null || exit "$code"
}

GOLE_WS="${GOLE_WS:-/home/soojik/gole_ws}"
ROS_SETUP="${ROS_SETUP:-/opt/ros/humble/setup.bash}"
GOLE_WS_SETUP="${GOLE_WS_SETUP:-$GOLE_WS/install/setup.bash}"

if [[ ! -f "$ROS_SETUP" ]]; then
  echo "ROS setup file not found: $ROS_SETUP" >&2
  _return_or_exit 1
fi

# shellcheck disable=SC1090
source "$ROS_SETUP"

if [[ ! -f "$GOLE_WS_SETUP" ]]; then
  echo "GOLE workspace setup file not found: $GOLE_WS_SETUP" >&2
  echo "Build the workspace first, for example: colcon build --packages-up-to plant_bringup" >&2
  _return_or_exit 1
fi

# shellcheck disable=SC1090
source "$GOLE_WS_SETUP"

export RMW_IMPLEMENTATION="${RMW_IMPLEMENTATION:-rmw_cyclonedds_cpp}"
