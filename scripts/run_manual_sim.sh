#!/usr/bin/env bash
set -euo pipefail

ISAACSIM_ROOT="${ISAACSIM_ROOT:-/home/soojik/isaacsim}"
GOLE_ISAAC_SCRIPTS="${GOLE_ISAAC_SCRIPTS:-/home/soojik/scripts}"

robot="rover"
world="flat_grid"
headless=0
collider_flag="--no-colliders"

usage() {
  cat <<'EOF'
Usage: run_manual_sim.sh [options]

Options:
  --robot NAME        Robot model passed to gole_isaacsim.py (default: rover)
  --world NAME        World model passed to gole_isaacsim.py (default: flat_grid)
  --headless          Run without GUI
  --colliders         Show PhysX collision geometry
  --no-colliders      Hide PhysX collision geometry (default)
  -h, --help          Show this help
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --robot)
      robot="$2"
      shift 2
      ;;
    --world)
      world="$2"
      shift 2
      ;;
    --headless)
      headless=1
      shift
      ;;
    --colliders)
      collider_flag="--colliders"
      shift
      ;;
    --no-colliders)
      collider_flag="--no-colliders"
      shift
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "Unknown argument: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
done

if [[ -f "$ISAACSIM_ROOT/setup_ros_env.sh" ]]; then
  set +u
  # shellcheck disable=SC1090
  source "$ISAACSIM_ROOT/setup_ros_env.sh"
  set -u
fi

cmd=(
  "$ISAACSIM_ROOT/python.sh"
  "$GOLE_ISAAC_SCRIPTS/gole_isaacsim.py"
  --robot "$robot"
  --world "$world"
  "$collider_flag"
)

if [[ "$headless" -eq 1 ]]; then
  cmd+=(--headless)
fi

echo "Launching Isaac Sim:"
printf '  %q' "${cmd[@]}"
echo

exec "${cmd[@]}"
