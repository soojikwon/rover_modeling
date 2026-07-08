# Stage 3 Drive Performance Evaluation

- Variant: `candidate_refined_stage3_clean5`
- Run count: 5

## Aggregate Metrics

| metric | median | min | max | CV |
| --- | ---: | ---: | ---: | ---: |
| final displacement (m) | 1.665 | 1.487 | 1.877 | 0.093 |
| final yaw delta (rad) | -0.003 | -0.041 | 0.027 | 10.107 |
| path length (m) | 1.668 | 1.489 | 1.883 | 0.094 |
| vx gain | 1.069 | 1.035 | 1.072 | 0.015 |
| wz gain | -0.060 | -0.060 | -0.060 | 0.000 |
| mean abs vx error (m/s) | 0.016 | 0.007 | 0.020 | 0.293 |
| mean abs wz error (rad/s) | 0.040 | 0.040 | 0.040 | 0.000 |
| total stop drift (m) | 0.215 | 0.206 | 0.273 | 0.126 |
| max stop drift (m) | 0.096 | 0.079 | 0.112 | 0.137 |
| max stop yaw drift (rad) | 0.014 | 0.009 | 0.026 | 0.496 |
| final stop abs vx (m/s) | 0.000 | 0.000 | 0.000 | 0.094 |
| final stop abs wz (rad/s) | 0.000 | 0.000 | 0.000 | 0.465 |

## Repeatability

- Final delta center: x=`1.665056`, y=`0.014898`
- Final delta radius median: `0.137456` m
- Final delta radius max: `0.216557` m

## Per-Run Summary

| run | final displacement | path length | vx gain | wz gain | total stop drift |
| --- | ---: | ---: | ---: | ---: | ---: |
| 20260708_053830_mpc_closed_loop_refined_stage3_candidate | 1.665123 | 1.667553 | 1.069223 | None | 0.212481 |
| 20260708_054014_mpc_closed_loop_refined_stage3_candidate | 1.696344 | 1.710467 | 1.053424 | None | 0.222735 |
| 20260708_054200_mpc_closed_loop_refined_stage3_candidate | 1.877298 | 1.883437 | 1.070158 | None | 0.273376 |
| 20260708_054345_mpc_closed_loop_refined_stage3_candidate | 1.529045 | 1.533884 | 1.035262 | None | 0.206456 |
| 20260708_054930_mpc_closed_loop_refined_stage3_candidate | 1.487325 | 1.489092 | 1.072271 | -0.060473 | 0.215352 |

## Phase Metrics

| phase | displacement | yaw delta | vx gain | wz gain | stop drift |
| --- | ---: | ---: | ---: | ---: | ---: |
| settle_stop | 0.000 | -0.000 | - | - | 0.000 |
| straight_tracking | 0.492 | -0.000 | 1.089 | - | - |
| stop_after_straight | 0.096 | 0.003 | - | - | 0.096 |
| curve_left | 0.458 | 0.041 | 1.041 | -0.064 | - |
| stop_after_curve_left | 0.073 | -0.013 | - | - | 0.073 |
| curve_right | 0.512 | -0.031 | 1.053 | -0.057 | - |
| stop_final | 0.060 | 0.014 | - | - | 0.060 |
