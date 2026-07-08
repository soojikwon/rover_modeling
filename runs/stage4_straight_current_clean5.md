# Stage 3 Drive Performance Evaluation

- Variant: `straight_current_clean5`
- Run count: 5

## Aggregate Metrics

| metric | median | min | max | CV |
| --- | ---: | ---: | ---: | ---: |
| final displacement (m) | 1.691 | 1.348 | 2.093 | 0.164 |
| final yaw delta (rad) | 0.001 | -0.005 | 0.003 | 2.062 |
| path length (m) | 1.693 | 1.349 | 2.094 | 0.164 |
| vx gain | 1.120 | 1.067 | 1.146 | 0.026 |
| wz gain | - | - | - | - |
| mean abs vx error (m/s) | 0.025 | 0.020 | 0.046 | 0.394 |
| mean abs wz error (rad/s) | - | - | - | - |
| total stop drift (m) | 0.261 | 0.218 | 0.301 | 0.123 |
| max stop drift (m) | 0.091 | 0.082 | 0.127 | 0.217 |
| max stop yaw drift (rad) | 0.002 | 0.001 | 0.006 | 1.412 |
| final stop abs vx (m/s) | 0.000 | 0.000 | 0.000 | 0.415 |
| final stop abs wz (rad/s) | 0.000 | 0.000 | 0.000 | 0.621 |

## Repeatability

- Final delta center: x=`1.69127`, y=`0.000407`
- Final delta radius median: `0.14223` m
- Final delta radius max: `0.401784` m

## Per-Run Summary

| run | final displacement | path length | vx gain | wz gain | total stop drift |
| --- | ---: | ---: | ---: | ---: | ---: |
| 20260708_065747_mpc_closed_loop_straight_characterization_current | 1.69127 | 1.692887 | 1.120471 | None | 0.261355 |
| 20260708_065930_mpc_closed_loop_straight_characterization_current | 1.589924 | 1.59101 | 1.114491 | None | 0.218385 |
| 20260708_070113_mpc_closed_loop_straight_characterization_current | 1.347996 | 1.349241 | 1.145534 | None | 0.243083 |
| 20260708_070302_mpc_closed_loop_straight_characterization_current | 1.833459 | 1.834909 | 1.12008 | None | 0.28041 |
| 20260708_070451_mpc_closed_loop_straight_characterization_current | 2.093038 | 2.09427 | 1.067016 | None | 0.301289 |

## Phase Metrics

| phase | displacement | yaw delta | vx gain | wz gain | stop drift |
| --- | ---: | ---: | ---: | ---: | ---: |
| settle_stop | 0.000 | -0.000 | - | - | 0.000 |
| straight_low | 0.434 | 0.000 | 1.120 | - | - |
| stop_after_low | 0.086 | 0.000 | - | - | 0.086 |
| straight_mid | 0.551 | 0.000 | 1.072 | - | - |
| stop_after_mid | 0.091 | 0.000 | - | - | 0.091 |
| straight_high | 0.435 | 0.000 | 1.118 | - | - |
| stop_final | 0.075 | 0.001 | - | - | 0.075 |
