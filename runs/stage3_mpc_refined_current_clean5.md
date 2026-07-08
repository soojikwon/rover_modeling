# Stage 3 Drive Performance Evaluation

- Variant: `current_refined_stage3_clean5`
- Run count: 5

## Aggregate Metrics

| metric | median | min | max | CV |
| --- | ---: | ---: | ---: | ---: |
| final displacement (m) | 1.288 | 0.976 | 1.556 | 0.187 |
| final yaw delta (rad) | 0.006 | -0.006 | 0.017 | 1.427 |
| path length (m) | 1.290 | 0.976 | 1.561 | 0.188 |
| vx gain | 1.081 | 1.067 | 1.093 | 0.009 |
| wz gain | 0.426 | 0.426 | 0.426 | 0.000 |
| mean abs vx error (m/s) | 0.023 | 0.017 | 0.040 | 0.368 |
| mean abs wz error (rad/s) | 0.019 | 0.019 | 0.019 | 0.000 |
| total stop drift (m) | 0.219 | 0.184 | 0.235 | 0.085 |
| max stop drift (m) | 0.096 | 0.081 | 0.105 | 0.100 |
| max stop yaw drift (rad) | 0.006 | 0.002 | 0.027 | 1.908 |
| final stop abs vx (m/s) | 0.000 | 0.000 | 0.000 | 0.068 |
| final stop abs wz (rad/s) | 0.000 | 0.000 | 0.000 | 1.116 |

## Repeatability

- Final delta center: x=`1.288324`, y=`0.013416`
- Final delta radius median: `0.225756` m
- Final delta radius max: `0.312864` m

## Per-Run Summary

| run | final displacement | path length | vx gain | wz gain | total stop drift |
| --- | ---: | ---: | ---: | ---: | ---: |
| 20260708_052946_mpc_closed_loop_refined_stage3_current | 1.555566 | 1.560967 | 1.08055 | None | 0.234708 |
| 20260708_053127_mpc_closed_loop_refined_stage3_current | 1.288394 | 1.28967 | 1.067316 | None | 0.208656 |
| 20260708_053308_mpc_closed_loop_refined_stage3_current | 0.975542 | 0.976471 | 1.075369 | 0.42639 | 0.184353 |
| 20260708_053458_mpc_closed_loop_refined_stage3_current | 1.178417 | 1.181606 | 1.08131 | None | 0.219378 |
| 20260708_053648_mpc_closed_loop_refined_stage3_current | 1.514145 | 1.517299 | 1.093069 | None | 0.220179 |

## Phase Metrics

| phase | displacement | yaw delta | vx gain | wz gain | stop drift |
| --- | ---: | ---: | ---: | ---: | ---: |
| settle_stop | 0.000 | -0.000 | - | - | 0.000 |
| straight_tracking | 0.445 | -0.000 | 1.140 | - | - |
| stop_after_straight | 0.096 | 0.002 | - | - | 0.096 |
| curve_left | 0.348 | 0.043 | 1.067 | 0.426 | - |
| stop_after_curve_left | 0.061 | -0.006 | - | - | 0.061 |
| curve_right | 0.370 | -0.041 | 1.081 | - | - |
| stop_final | 0.065 | 0.004 | - | - | 0.065 |
