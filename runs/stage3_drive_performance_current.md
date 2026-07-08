# Stage 3 Drive Performance Evaluation

- Variant: `current_open_loop_flat_grid`
- Run count: 5

## Aggregate Metrics

| metric | median | min | max | CV |
| --- | ---: | ---: | ---: | ---: |
| final displacement (m) | 1.082 | 0.806 | 1.111 | 0.117 |
| final yaw delta (rad) | 0.227 | 0.162 | 0.279 | 0.211 |
| path length (m) | 1.150 | 0.866 | 1.182 | 0.115 |
| vx gain | 0.934 | 0.844 | 0.975 | 0.055 |
| wz gain | 0.624 | 0.568 | 0.711 | 0.085 |
| mean abs vx error (m/s) | 0.019 | 0.009 | 0.057 | 1.044 |
| mean abs wz error (rad/s) | 0.113 | 0.099 | 0.134 | 0.122 |
| total stop drift (m) | 0.369 | 0.347 | 0.389 | 0.054 |
| max stop drift (m) | 0.200 | 0.171 | 0.221 | 0.101 |
| max stop yaw drift (rad) | 0.178 | 0.167 | 0.186 | 0.043 |
| final stop abs vx (m/s) | 0.000 | 0.000 | 0.001 | 1.553 |
| final stop abs wz (rad/s) | 0.001 | 0.000 | 0.002 | 1.119 |

## Repeatability

- Final delta center: x=`1.055746`, y=`0.096661`
- Final delta radius median: `0.050861` m
- Final delta radius max: `0.254804` m

## Per-Run Summary

| run | final displacement | path length | vx gain | wz gain | total stop drift |
| --- | ---: | ---: | ---: | ---: | ---: |
| 20260706_062604_flat_grid_characterization | 1.110821 | 1.182217 | 0.904912 | 0.61962 | 0.389024 |
| 20260706_064311_flat_grid_characterization | 1.082078 | 1.142614 | 0.958568 | 0.71116 | 0.368548 |
| 20260706_064457_flat_grid_characterization | 1.092395 | 1.160605 | 0.974557 | 0.660665 | 0.346728 |
| 20260706_064922_flat_grid_characterization | 1.062306 | 1.150041 | 0.933798 | 0.567882 | 0.382569 |
| 20260706_065110_flat_grid_characterization | 0.805975 | 0.866207 | 0.844108 | 0.623889 | 0.346506 |
