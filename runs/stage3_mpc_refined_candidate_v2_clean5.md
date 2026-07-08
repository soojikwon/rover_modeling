# Stage 3 Drive Performance Evaluation

- Variant: `candidate_v2_refined_stage3_clean5`
- Run count: 5

## Aggregate Metrics

| metric | median | min | max | CV |
| --- | ---: | ---: | ---: | ---: |
| final displacement (m) | 1.260 | 1.241 | 1.476 | 0.084 |
| final yaw delta (rad) | 0.015 | -0.008 | 0.035 | 1.057 |
| path length (m) | 1.261 | 1.243 | 1.481 | 0.085 |
| vx gain | 1.092 | 1.070 | 1.107 | 0.014 |
| wz gain | 0.092 | -0.062 | 0.253 | 1.619 |
| mean abs vx error (m/s) | 0.022 | 0.021 | 0.040 | 0.381 |
| mean abs wz error (rad/s) | 0.030 | 0.024 | 0.036 | 0.171 |
| total stop drift (m) | 0.219 | 0.214 | 0.241 | 0.050 |
| max stop drift (m) | 0.093 | 0.089 | 0.106 | 0.068 |
| max stop yaw drift (rad) | 0.010 | 0.003 | 0.032 | 1.169 |
| final stop abs vx (m/s) | 0.000 | 0.000 | 0.000 | 0.077 |
| final stop abs wz (rad/s) | 0.000 | 0.000 | 0.000 | 1.146 |

## Repeatability

- Final delta center: x=`1.259822`, y=`0.018798`
- Final delta radius median: `0.021638` m
- Final delta radius max: `0.216289` m

## Per-Run Summary

| run | final displacement | path length | vx gain | wz gain | total stop drift |
| --- | ---: | ---: | ---: | ---: | ---: |
| 20260708_062757_mpc_closed_loop_refined_stage3_candidate_v2 | 1.398577 | 1.401649 | 1.08157 | -0.061593 | 0.213794 |
| 20260708_062946_mpc_closed_loop_refined_stage3_candidate_v2 | 1.241318 | 1.243253 | 1.069944 | 0.182058 | 0.215302 |
| 20260708_063129_mpc_closed_loop_refined_stage3_candidate_v2 | 1.260033 | 1.261308 | 1.107003 | 0.252729 | 0.224788 |
| 20260708_063317_mpc_closed_loop_refined_stage3_candidate_v2 | 1.25116 | 1.25482 | 1.103298 | 0.000955 | 0.241029 |
| 20260708_063512_mpc_closed_loop_refined_stage3_candidate_v2 | 1.47621 | 1.480824 | 1.09212 | None | 0.218945 |

## Phase Metrics

| phase | displacement | yaw delta | vx gain | wz gain | stop drift |
| --- | ---: | ---: | ---: | ---: | ---: |
| settle_stop | 0.000 | -0.000 | - | - | 0.000 |
| straight_tracking | 0.396 | 0.000 | 1.133 | - | - |
| stop_after_straight | 0.093 | 0.002 | - | - | 0.093 |
| curve_left | 0.349 | 0.049 | 1.060 | 0.009 | - |
| stop_after_curve_left | 0.066 | -0.004 | - | - | 0.066 |
| curve_right | 0.342 | -0.043 | 1.070 | -0.047 | - |
| stop_final | 0.062 | 0.009 | - | - | 0.062 |
