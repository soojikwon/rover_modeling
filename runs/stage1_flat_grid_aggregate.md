# Rover Characterization Aggregate

## Criteria

- Minimum clean runs: 5
- Clean run condition: `Quality flags` must be empty
- Gain candidate: CV <= 0.15, IQR <= 0.15, and median in [0.0, 1.5]
- Delay candidate: IQR <= 0.5 sec and CV <= 0.35, or at least 4 of 5 samples within 0.4 sec of median
- Time-constant candidate: IQR <= 0.25 sec and range <= 0.5 sec

## Runs

- Accepted: 5
- Rejected: 3

### Accepted Runs

- `20260706_062604_flat_grid_characterization`
- `20260706_064311_flat_grid_characterization`
- `20260706_064457_flat_grid_characterization`
- `20260706_064922_flat_grid_characterization`
- `20260706_065110_flat_grid_characterization`

### Rejected Runs

- `20260706_061622_flat_grid_characterization`: quality_flags (odom_stamp_regression, odom_pose_jump)
- `20260706_064614_flat_grid_characterization`: quality_flags (odom_stamp_regression, odom_pose_jump)
- `20260706_064731_flat_grid_characterization`: quality_flags (odom_stamp_regression, odom_pose_jump)

## Parameter Metrics

| metric | median | stdev | iqr | cv | min | max | decision | reason |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| vx_command_delay_sec | 2.090 | 0.622 | 0.199 | 0.297 | 0.724 | 2.174 | promote_candidate | delay IQR <= 0.5 sec and CV/support/range is acceptable |
| vx_time_constant_sec | 0.241 | 0.382 | 0.120 | 1.589 | 0.121 | 1.025 | needs_more_data | time-constant spread is above stability threshold |
| wz_command_delay_sec | 2.022 | 0.675 | 0.240 | 0.334 | 0.563 | 2.168 | promote_candidate | delay IQR <= 0.5 sec and CV/support/range is acceptable |
| wz_time_constant_sec | 0.121 | 0.111 | 0.199 | 0.923 | 0.000 | 0.241 | promote_candidate | time-constant IQR <= 0.25 sec and range <= 0.5 sec |
| steady_vx_gain | 0.934 | 0.051 | 0.054 | 0.055 | 0.844 | 0.975 | promote_candidate | gain CV <= 0.15 and IQR <= 0.15 |
| steady_wz_gain | 0.624 | 0.053 | 0.041 | 0.085 | 0.568 | 0.711 | promote_candidate | gain CV <= 0.15 and IQR <= 0.15 |

## Transition Delay Metrics

| transition | median | stdev | iqr | cv | min | max | decision |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| ackermann_to_spin | 0.000 | 0.000 | 0.000 | - | 0.000 | 0.000 | promote_candidate |
| ackermann_to_stop | 1.486 | 0.911 | 1.419 | 0.613 | 0.482 | 2.301 | insufficient_runs |
| spin_to_ackermann | 0.916 | 0.385 | 0.625 | 0.420 | 0.302 | 1.165 | needs_more_data |
| spin_to_stop | 2.289 | 0.088 | 0.123 | 0.038 | 2.130 | 2.332 | promote_candidate |
| stop_to_spin | 2.189 | 0.144 | 0.222 | 0.066 | 2.011 | 2.353 | promote_candidate |
| stop_to_stop | 0.000 | 0.000 | 0.000 | - | 0.000 | 0.000 | insufficient_runs |

## Promoted Parameter Candidates

- `vx_command_delay_sec`: 2.090
- `wz_command_delay_sec`: 2.022
- `wz_time_constant_sec`: 0.121
- `steady_vx_gain`: 0.934
- `steady_wz_gain`: 0.624
- `transition_wz_delay_by_mode_sec`:
  - `ackermann_to_spin`: 0.000
  - `spin_to_stop`: 2.289
  - `stop_to_spin`: 2.189
