# Stage 3 Drive Performance Evaluation

- Variant: `straight_candidate_clean5`
- Run count: 5

## Aggregate Metrics

| metric | median | min | max | CV |
| --- | ---: | ---: | ---: | ---: |
| final displacement (m) | 1.592 | 0.402 | 2.457 | 0.511 |
| final yaw delta (rad) | 0.001 | 0.000 | 0.006 | 1.546 |
| path length (m) | 1.593 | 0.403 | 2.460 | 0.511 |
| vx gain | 1.091 | 1.050 | 1.618 | 0.223 |
| wz gain | - | - | - | - |
| mean abs vx error (m/s) | 0.032 | 0.013 | 0.093 | 0.948 |
| mean abs wz error (rad/s) | - | - | - | - |
| total stop drift (m) | 0.267 | 0.102 | 0.351 | 0.347 |
| max stop drift (m) | 0.102 | 0.081 | 0.128 | 0.164 |
| max stop yaw drift (rad) | 0.002 | 0.001 | 0.007 | 1.650 |
| final stop abs vx (m/s) | 0.000 | 0.000 | 0.001 | 0.740 |
| final stop abs wz (rad/s) | 0.000 | 0.000 | 0.000 | 2.413 |

## Repeatability

- Final delta center: x=`1.592022`, y=`0.003625`
- Final delta radius median: `0.711805` m
- Final delta radius max: `1.189968` m

## Per-Run Summary

| run | final displacement | path length | vx gain | wz gain | total stop drift |
| --- | ---: | ---: | ---: | ---: | ---: |
| 20260708_070633_mpc_closed_loop_straight_characterization_candidate | 1.570151 | 1.57149 | 1.105928 | None | 0.218473 |
| 20260708_070817_mpc_closed_loop_straight_characterization_candidate | 1.592026 | 1.593286 | 1.090904 | None | 0.283179 |
| 20260708_071003_mpc_closed_loop_straight_characterization_candidate | 2.303823 | 2.305702 | 1.05728 | None | 0.267041 |
| 20260708_071149_mpc_closed_loop_straight_characterization_candidate | 2.456571 | 2.459932 | 1.049691 | None | 0.351316 |
| 20260708_071333_mpc_closed_loop_straight_characterization_candidate | 0.402058 | 0.40279 | 1.618333 | None | 0.102477 |

## Phase Metrics

| phase | displacement | yaw delta | vx gain | wz gain | stop drift |
| --- | ---: | ---: | ---: | ---: | ---: |
| settle_stop | 0.000 | -0.000 | - | - | 0.000 |
| straight_low | 0.365 | 0.000 | 1.229 | - | - |
| stop_after_low | 0.085 | 0.001 | - | - | 0.085 |
| straight_mid | 0.610 | -0.001 | 1.055 | - | - |
| stop_after_mid | 0.102 | 0.002 | - | - | 0.102 |
| straight_high | 0.480 | 0.001 | 1.091 | - | - |
| stop_final | 0.099 | -0.000 | - | - | 0.099 |
