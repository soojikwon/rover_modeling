#!/usr/bin/env bash
set -euo pipefail

HARNESS_DIR="/home/soojik/isaacsim/rover_test_harness"
CONFIG="${1:-${HARNESS_DIR}/config/straight_vx_gain_sweep.json}"
TRIALS="${2:-20}"
DOMAIN_BASE="${3:-300}"
STAMP="$(date +%Y%m%d_%H%M%S)"
LOG="${HARNESS_DIR}/runs/detached_sweep_${STAMP}.log"

cd "${HARNESS_DIR}"
nohup python3 ./scripts/run_mpc_closed_loop_sweep.py \
  --config "${CONFIG}" \
  --trials "${TRIALS}" \
  --domain-base "${DOMAIN_BASE}" \
  --keep-going \
  > "${LOG}" 2>&1 &

PID="$!"
echo "${PID}" > "${HARNESS_DIR}/runs/detached_sweep_${STAMP}.pid"
echo "started detached sweep"
echo "pid: ${PID}"
echo "log: ${LOG}"
