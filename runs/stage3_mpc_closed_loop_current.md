# Stage 3 Drive Performance Evaluation

- Variant: `current_mpc_closed_loop_flat_grid`
- Run count: 5

## Aggregate Metrics

| metric | median | min | max | CV |
| --- | ---: | ---: | ---: | ---: |
| final displacement (m) | 0.592 | 0.566 | 0.636 | 0.060 |
| final yaw delta (rad) | -0.076 | -0.094 | -0.058 | 0.234 |
| path length (m) | 0.592 | 0.566 | 0.636 | 0.060 |
| vx gain | 1.010 | 1.006 | 1.053 | 0.026 |
| wz gain | - | - | - | - |
| mean abs vx error (m/s) | 0.002 | 0.001 | 0.011 | 2.381 |
| mean abs wz error (rad/s) | - | - | - | - |
| total stop drift (m) | 0.000 | 0.000 | 0.000 | - |
| max stop drift (m) | 0.000 | 0.000 | 0.000 | - |
| max stop yaw drift (rad) | 0.000 | 0.000 | 0.000 | - |
| final stop abs vx (m/s) | - | - | - | - |
| final stop abs wz (rad/s) | - | - | - | - |

## Repeatability

- Final delta center: x=`0.591629`, y=`-0.004362`
- Final delta radius median: `0.025583` m
- Final delta radius max: `0.044319` m

## Per-Run Summary

| run | final displacement | path length | vx gain | wz gain | total stop drift |
| --- | ---: | ---: | ---: | ---: | ---: |
| 20260708_043633_mpc_closed_loop_current | 0.63596 | 0.636395 | 1.006351 | None | 0 |
| 20260708_043800_mpc_closed_loop_current | 0.566251 | 0.566487 | 1.010116 | None | 0 |
| 20260708_043909_mpc_closed_loop_current | 0.591645 | 0.591966 | 1.052761 | None | 0 |
| 20260708_044019_mpc_closed_loop_current | None | None | None | None | 0.0 |
| 20260708_044146_mpc_closed_loop_current | None | None | None | None | 0.0 |
