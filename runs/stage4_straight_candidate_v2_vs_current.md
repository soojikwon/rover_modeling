# Drive Performance Comparison

- Before: `straight_current_clean5` (5 runs)
- After: `straight_candidate_v2_clean5` (5 runs)

| metric | before | after | delta | improvement | verdict |
| --- | ---: | ---: | ---: | ---: | --- |
| final_displacement_m | 1.691 | 1.643 | -0.048 | - | reference |
| final_stop_tail_abs_vx_mps | 0.000 | 0.000 | 0.000 | -4.5% | regressed |
| final_stop_tail_abs_wz_radps | 0.000 | 0.000 | -0.000 | 9.0% | improved |
| final_yaw_delta_rad | 0.001 | -0.002 | -0.003 | - | reference |
| max_stop_drift_m | 0.091 | 0.101 | 0.010 | -11.0% | regressed |
| max_stop_yaw_drift_rad | 0.002 | 0.003 | 0.002 | -112.9% | regressed |
| mean_abs_vx_error_mps | 0.025 | 0.025 | -0.001 | 2.2% | improved |
| median_vx_gain | 1.120 | 1.111 | -0.009 | 7.9% | improved |
| path_length_m | 1.693 | 1.648 | -0.045 | - | reference |
| total_stop_drift_m | 0.261 | 0.249 | -0.012 | 4.7% | improved |
| final_delta_radius_m | 0.142 | 0.100 | -0.042 | 29.8% | improved |
