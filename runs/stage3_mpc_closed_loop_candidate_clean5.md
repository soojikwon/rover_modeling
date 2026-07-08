# Stage 3 Drive Performance Evaluation

- Variant: `candidate_mpc_closed_loop_flat_grid_clean5`
- Run count: 5

## Aggregate Metrics

| metric | median | min | max | CV |
| --- | ---: | ---: | ---: | ---: |
| final displacement (m) | 0.694 | 0.598 | 0.755 | 0.090 |
| final yaw delta (rad) | -0.100 | -0.138 | -0.063 | 0.294 |
| path length (m) | 0.694 | 0.598 | 0.756 | 0.090 |
| vx gain | 0.978 | 0.957 | 1.027 | 0.029 |
| wz gain | 2.700 | 2.700 | 2.700 | 0.000 |
| mean abs vx error (m/s) | 0.006 | 0.002 | 0.009 | 0.499 |
| mean abs wz error (rad/s) | 0.063 | 0.063 | 0.063 | 0.000 |
| total stop drift (m) | 0.000 | 0.000 | 0.000 | - |
| max stop drift (m) | - | - | - | - |
| max stop yaw drift (rad) | - | - | - | - |
| final stop abs vx (m/s) | - | - | - | - |
| final stop abs wz (rad/s) | - | - | - | - |

## Repeatability

- Final delta center: x=`0.693584`, y=`-0.006185`
- Final delta radius median: `0.044896` m
- Final delta radius max: `0.095974` m

## Per-Run Summary

| run | final displacement | path length | vx gain | wz gain | total stop drift |
| --- | ---: | ---: | ---: | ---: | ---: |
| 20260708_045222_mpc_closed_loop_candidate | 0.693612 | 0.69414 | 0.977936 | None | 0 |
| 20260708_045453_mpc_closed_loop_candidate | 0.665986 | 0.6664 | 0.990731 | None | 0 |
| 20260708_045613_mpc_closed_loop_candidate | 0.738506 | 0.73921 | 0.960182 | None | 0 |
| 20260708_045730_mpc_closed_loop_candidate | 0.597684 | 0.597935 | 1.027354 | None | 0 |
| 20260708_045839_mpc_closed_loop_candidate | 0.754604 | 0.755549 | 0.9567 | 2.699514 | 0 |
