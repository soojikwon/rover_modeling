# Stage 3 Drive Performance Evaluation

- Variant: `candidate_mpc_closed_loop_flat_grid`
- Run count: 5

## Aggregate Metrics

| metric | median | min | max | CV |
| --- | ---: | ---: | ---: | ---: |
| final displacement (m) | 0.000 | 0.000 | 0.000 | - |
| final yaw delta (rad) | 0.000 | 0.000 | 0.000 | - |
| path length (m) | - | - | - | - |
| vx gain | -0.002 | -0.002 | -0.002 | 0.000 |
| wz gain | - | - | - | - |
| mean abs vx error (m/s) | 0.144 | 0.144 | 0.144 | 0.000 |
| mean abs wz error (rad/s) | - | - | - | - |
| total stop drift (m) | 0.000 | 0.000 | 0.000 | - |
| max stop drift (m) | 0.000 | 0.000 | 0.000 | - |
| max stop yaw drift (rad) | 0.000 | 0.000 | 0.000 | - |
| final stop abs vx (m/s) | 0.000 | 0.000 | 0.000 | 0.000 |
| final stop abs wz (rad/s) | 0.000 | 0.000 | 0.000 | 0.000 |

## Repeatability

- Final delta center: x=`0.0`, y=`0.0`
- Final delta radius median: `0.0` m
- Final delta radius max: `0.0` m

## Per-Run Summary

| run | final displacement | path length | vx gain | wz gain | total stop drift |
| --- | ---: | ---: | ---: | ---: | ---: |
| 20260708_044313_mpc_closed_loop_candidate | None | None | None | None | 0.0 |
| 20260708_044444_mpc_closed_loop_candidate | None | None | None | None | 0.0 |
| 20260708_044620_mpc_closed_loop_candidate | None | None | None | None | 0.0 |
| 20260708_044754_mpc_closed_loop_candidate | 0.0 | None | -0.001554 | None | 0 |
| 20260708_044931_mpc_closed_loop_candidate | 0.0 | None | None | None | 0.0 |
