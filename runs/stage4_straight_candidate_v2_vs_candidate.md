# Drive Performance Comparison

- Before: `straight_candidate_clean5` (5 runs)
- After: `straight_candidate_v2_clean5` (5 runs)

| metric | before | after | delta | improvement | verdict |
| --- | ---: | ---: | ---: | ---: | --- |
| final_displacement_m | 1.592 | 1.643 | 0.051 | - | reference |
| final_stop_tail_abs_vx_mps | 0.000 | 0.000 | 0.000 | -7.3% | regressed |
| final_stop_tail_abs_wz_radps | 0.000 | 0.000 | 0.000 | -42.0% | regressed |
| final_yaw_delta_rad | 0.001 | -0.002 | -0.003 | - | reference |
| max_stop_drift_m | 0.102 | 0.101 | -0.002 | 1.6% | improved |
| max_stop_yaw_drift_rad | 0.002 | 0.003 | 0.002 | -95.9% | regressed |
| mean_abs_vx_error_mps | 0.032 | 0.025 | -0.008 | 23.3% | improved |
| median_vx_gain | 1.091 | 1.111 | 0.020 | -21.7% | regressed |
| path_length_m | 1.593 | 1.648 | 0.055 | - | reference |
| total_stop_drift_m | 0.267 | 0.249 | -0.018 | 6.7% | improved |
| final_delta_radius_m | 0.712 | 0.100 | -0.612 | 86.0% | improved |
