# Stage 3 Drive Performance Evaluation

- Variant: `straight_candidate_v2_clean5`
- Run count: 5

## Aggregate Metrics

| metric | median | min | max | CV |
| --- | ---: | ---: | ---: | ---: |
| final displacement (m) | 1.643 | 1.482 | 2.014 | 0.126 |
| final yaw delta (rad) | -0.002 | -0.009 | 0.004 | 2.635 |
| path length (m) | 1.648 | 1.484 | 2.016 | 0.126 |
| vx gain | 1.111 | 1.070 | 1.127 | 0.024 |
| wz gain | - | - | - | - |
| mean abs vx error (m/s) | 0.025 | 0.018 | 0.030 | 0.191 |
| mean abs wz error (rad/s) | - | - | - | - |
| total stop drift (m) | 0.249 | 0.247 | 0.299 | 0.090 |
| max stop drift (m) | 0.101 | 0.087 | 0.123 | 0.143 |
| max stop yaw drift (rad) | 0.003 | 0.002 | 0.010 | 1.084 |
| final stop abs vx (m/s) | 0.000 | 0.000 | 0.000 | 0.404 |
| final stop abs wz (rad/s) | 0.000 | 0.000 | 0.000 | 0.270 |

## Repeatability

- Final delta center: x=`1.643462`, y=`-0.000463`
- Final delta radius median: `0.099783` m
- Final delta radius max: `0.371025` m

## Per-Run Summary

| run | final displacement | path length | vx gain | wz gain | total stop drift |
| --- | ---: | ---: | ---: | ---: | ---: |
| 20260708_072343_mpc_closed_loop_straight_characterization_candidate_v2 | 1.643463 | 1.647976 | 1.076899 | None | 0.250924 |
| 20260708_072535_mpc_closed_loop_straight_characterization_candidate_v2 | 1.482159 | 1.483912 | 1.126966 | None | 0.24711 |
| 20260708_072725_mpc_closed_loop_straight_characterization_candidate_v2 | 1.55249 | 1.554572 | 1.121909 | None | 0.249054 |
| 20260708_072915_mpc_closed_loop_straight_characterization_candidate_v2 | 1.743134 | 1.744939 | 1.110618 | None | 0.248992 |
| 20260708_073107_mpc_closed_loop_straight_characterization_candidate_v2 | 2.014487 | 2.016324 | 1.069801 | None | 0.299144 |

## Phase Metrics

| phase | displacement | yaw delta | vx gain | wz gain | stop drift |
| --- | ---: | ---: | ---: | ---: | ---: |
| settle_stop | 0.000 | -0.000 | - | - | 0.000 |
| straight_low | 0.404 | 0.000 | 1.077 | - | - |
| stop_after_low | 0.081 | 0.000 | - | - | 0.081 |
| straight_mid | 0.542 | 0.000 | 1.075 | - | - |
| stop_after_mid | 0.101 | -0.003 | - | - | 0.101 |
| straight_high | 0.433 | 0.001 | 1.116 | - | - |
| stop_final | 0.082 | -0.000 | - | - | 0.082 |
