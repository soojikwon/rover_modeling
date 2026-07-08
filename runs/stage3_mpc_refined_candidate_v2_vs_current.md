# Drive Performance Comparison

- Before: `current_refined_stage3_clean5` (5 runs)
- After: `candidate_v2_refined_stage3_clean5` (5 runs)

| metric | before | after | delta | improvement | verdict |
| --- | ---: | ---: | ---: | ---: | --- |
| final_displacement_m | 1.288 | 1.260 | -0.028 | - | reference |
| final_stop_tail_abs_vx_mps | 0.000 | 0.000 | 0.000 | -1.8% | regressed |
| final_stop_tail_abs_wz_radps | 0.000 | 0.000 | 0.000 | -33.8% | regressed |
| final_yaw_delta_rad | 0.006 | 0.015 | 0.009 | - | reference |
| max_stop_drift_m | 0.096 | 0.093 | -0.003 | 3.0% | improved |
| max_stop_yaw_drift_rad | 0.006 | 0.010 | 0.005 | -86.7% | regressed |
| mean_abs_vx_error_mps | 0.023 | 0.022 | -0.001 | 5.5% | improved |
| mean_abs_wz_error_radps | 0.019 | 0.030 | 0.012 | -64.0% | regressed |
| median_vx_gain | 1.081 | 1.092 | 0.012 | -14.4% | regressed |
| median_wz_gain | 0.426 | 0.092 | -0.335 | -58.4% | regressed |
| path_length_m | 1.290 | 1.261 | -0.028 | - | reference |
| total_stop_drift_m | 0.219 | 0.219 | -0.000 | 0.2% | improved |
| final_delta_radius_m | 0.226 | 0.022 | -0.204 | 90.4% | improved |
