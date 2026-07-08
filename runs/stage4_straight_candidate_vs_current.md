# Drive Performance Comparison

- Before: `straight_current_clean5` (5 runs)
- After: `straight_candidate_clean5` (5 runs)

| metric | before | after | delta | improvement | verdict |
| --- | ---: | ---: | ---: | ---: | --- |
| final_displacement_m | 1.691 | 1.592 | -0.099 | - | reference |
| final_stop_tail_abs_vx_mps | 0.000 | 0.000 | -0.000 | 2.6% | improved |
| final_stop_tail_abs_wz_radps | 0.000 | 0.000 | -0.000 | 35.9% | improved |
| final_yaw_delta_rad | 0.001 | 0.001 | -0.000 | - | reference |
| max_stop_drift_m | 0.091 | 0.102 | 0.012 | -12.8% | regressed |
| max_stop_yaw_drift_rad | 0.002 | 0.002 | 0.000 | -8.7% | regressed |
| mean_abs_vx_error_mps | 0.025 | 0.032 | 0.007 | -27.5% | regressed |
| median_vx_gain | 1.120 | 1.091 | -0.029 | 24.3% | improved |
| path_length_m | 1.693 | 1.593 | -0.100 | - | reference |
| total_stop_drift_m | 0.261 | 0.267 | 0.006 | -2.2% | regressed |
| final_delta_radius_m | 0.142 | 0.712 | 0.570 | -400.5% | regressed |
