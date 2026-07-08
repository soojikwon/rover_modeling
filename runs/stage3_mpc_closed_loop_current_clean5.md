# Stage 3 Drive Performance Evaluation

- Variant: `current_mpc_closed_loop_flat_grid_clean5`
- Run count: 5

## Aggregate Metrics

| metric | median | min | max | CV |
| --- | ---: | ---: | ---: | ---: |
| final displacement (m) | 0.592 | 0.402 | 0.753 | 0.215 |
| final yaw delta (rad) | -0.076 | -0.223 | 0.000 | 1.083 |
| path length (m) | 0.592 | 0.402 | 0.755 | 0.216 |
| vx gain | 1.010 | 0.982 | 1.186 | 0.081 |
| wz gain | 4.861 | 4.861 | 4.861 | 0.000 |
| mean abs vx error (m/s) | 0.004 | 0.001 | 0.035 | 3.476 |
| mean abs wz error (rad/s) | 0.127 | 0.127 | 0.127 | 0.000 |
| total stop drift (m) | 0.000 | 0.000 | 0.000 | - |
| max stop drift (m) | - | - | - | - |
| max stop yaw drift (rad) | - | - | - | - |
| final stop abs vx (m/s) | - | - | - | - |
| final stop abs wz (rad/s) | - | - | - | - |

## Repeatability

- Final delta center: x=`0.591629`, y=`-0.004362`
- Final delta radius median: `0.044319` m
- Final delta radius max: `0.189784` m

## Per-Run Summary

| run | final displacement | path length | vx gain | wz gain | total stop drift |
| --- | ---: | ---: | ---: | ---: | ---: |
| 20260708_043633_mpc_closed_loop_current | 0.63596 | 0.636395 | 1.006351 | None | 0 |
| 20260708_043800_mpc_closed_loop_current | 0.566251 | 0.566487 | 1.010116 | None | 0 |
| 20260708_043909_mpc_closed_loop_current | 0.591645 | 0.591966 | 1.052761 | None | 0 |
| 20260708_050805_mpc_closed_loop_current | 0.402159 | 0.402304 | 1.186346 | None | 0 |
| 20260708_050919_mpc_closed_loop_current | 0.753269 | 0.754908 | 0.981895 | 4.861336 | 0 |
