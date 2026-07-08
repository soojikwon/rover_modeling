# Rover Isaac Sim Test Harness

This directory is a small test harness around the existing GOLE Isaac Sim
launcher in `/home/soojik/scripts/gole_isaacsim.py`.

The goal is to make the workflow comfortable in three stages:

1. Manual smoke tests in the GUI.
2. Repeatable command-profile tests with telemetry CSV output.
3. Later, headless/semi-automated trial sweeps for MPC tuning.

The harness does not replace the existing Isaac scene code. It drives the rover
through ROS 2 `/cmd_vel` and records the published odometry from
`/motor_driver_node/odom`.

## Current Paths

```text
Isaac Sim root: /home/soojik/isaacsim
Existing launcher: /home/soojik/scripts/gole_isaacsim.py
Rover USD: /home/soojik/isaacsim/assets/robots/rover/rover/rover.usd
Default manual world: flat_grid
Default manual robot: rover
```

`/opt/isaacsim` is also present on this server and points at the shared Isaac
Sim install/assets used by the existing launcher.

## Important Blocker Check

Isaac Sim needs the NVIDIA driver, ROS 2 Humble, and the built GOLE workspace
overlay. Run the environment check first before expecting GUI or headless
simulation to work.

```bash
/home/soojik/isaacsim/rover_test_harness/scripts/check_env.sh
```

The check sources `rover_test_harness/scripts/source_ros_env.sh`, which expects:

```text
ROS 2 setup: /opt/ros/humble/setup.bash
GOLE workspace: /home/soojik/gole_ws/install/setup.bash
```

Gazebo is intentionally not part of this harness. The rover Isaac Sim launcher
owns `/cmd_vel`, `/motor_driver_node/odom`, `/clock`, and `/rtf` for the
low-level smoke tests here.

## Manual GUI Smoke Test

Run the GUI command from a desktop/Remmina/XFCE terminal where `DISPLAY` is set.
If `DISPLAY` is empty, Isaac Sim automatically falls back to headless
`--no-window` mode, so the ROS smoke test can still run but no GUI will appear.

Terminal A: start Isaac Sim with the bare rover on the flat grid.

```bash
cd /home/soojik/isaacsim
./rover_test_harness/scripts/run_manual_sim.sh --robot rover --world flat_grid
```

Terminal B: publish a simple profile and record odometry telemetry.

```bash
cd /home/soojik/isaacsim
source ./rover_test_harness/scripts/source_ros_env.sh
python3 ./rover_test_harness/scripts/cmd_vel_profile.py \
  --profile ./rover_test_harness/config/manual_smoke.json \
  --out ./rover_test_harness/runs/manual_smoke/telemetry.csv \
  --summary ./rover_test_harness/runs/manual_smoke/summary.json
```

For the first manual tests, keep Remmina open so you can see whether the rover
actually moves, whether the steering oscillates, and whether the odometry
matches the visual motion.

## Transition Probe

This profile deliberately alternates Ackermann-like motion and spin-in-place
commands. It is a better first probe for the delay-compensation work than a
pure straight-line test.

```bash
source ./rover_test_harness/scripts/source_ros_env.sh
python3 ./rover_test_harness/scripts/cmd_vel_profile.py \
  --profile ./rover_test_harness/config/spin_transition_probe.json \
  --out ./rover_test_harness/runs/spin_transition_probe/telemetry.csv \
  --summary ./rover_test_harness/runs/spin_transition_probe/summary.json
```

## Stage 1: Flat Grid Characterization

This is the first automated test for rover model parameter extraction. The goal
is to remove obstacles and planner decisions, then measure the rover `/odom`
response to `/cmd_vel` on `flat_grid`.

The scenario includes:

- initial settle at zero command
- slow and nominal straight velocity step responses
- stop response
- left and right spin step responses
- spin-to-Ackermann transition
- Ackermann-to-spin transition

```bash
cd /home/soojik/isaacsim
python3 ./rover_test_harness/scripts/run_trial.py \
  --profile ./rover_test_harness/config/flat_grid_characterization.json \
  --robot rover \
  --world flat_grid \
  --headless \
  --ros-domain-id 77
```

Each run directory contains:

- `profile.json`: command profile used for the trial
- `telemetry.csv`: command, odom, and rtf samples by phase
- `summary.json`: basic summary
- `analysis.json`: delay, gain, and time-constant candidates
- `analysis.md`: human-readable analysis report
- `trial_manifest.json`: robot/world/domain/return-code metadata

Check `Quality flags` in `analysis.md` first. If it reports
`odom_stamp_regression` or `odom_pose_jump`, the telemetry continuity is broken,
so do not use that run for model tuning.

## Optional Rosbag Recording

If you want a bag alongside the CSV:

```bash
./rover_test_harness/scripts/record_topics.sh ./rover_test_harness/runs/manual_smoke/bag
```

Stop the recorder with `Ctrl-C` after the profile finishes.

## Semi-Automated Trial Wrapper

Once GUI/manual behavior is understood, the same profile can be run through the
wrapper. Start without `--headless` until the environment is stable. The wrapper
sources the GOLE ROS environment automatically.

```bash
python3 ./rover_test_harness/scripts/run_trial.py \
  --profile ./rover_test_harness/config/manual_smoke.json \
  --robot rover \
  --world flat_grid
```

Headless mode:

```bash
python3 ./rover_test_harness/scripts/run_trial.py \
  --profile ./rover_test_harness/config/spin_transition_probe.json \
  --robot rover \
  --world flat_grid \
  --headless \
  --ros-domain-id 77 \
  --record-bag
```

Each trial creates a timestamped directory under `rover_test_harness/runs/`
containing:

- `profile.json`
- `telemetry.csv`
- `summary.json`
- `analysis.json`
- `analysis.md`
- `trial_manifest.json`
- `isaacsim.log` when the wrapper launches Isaac Sim
- optional `bag/`

## Metrics Captured in This First Version

The first version intentionally keeps metrics simple:

- final odometry pose
- final displacement
- approximate odometry path length
- max absolute odometry angular velocity
- max absolute commanded angular velocity
- sample count

Later, once the target path and map are fixed, add:

- cross-track error
- heading error to reference path
- lap time or goal arrival time
- steering oscillation score
- collision/failure flag
- RTF stability
