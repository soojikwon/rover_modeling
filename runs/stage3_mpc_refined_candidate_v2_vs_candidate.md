# Drive Performance Comparison

- Before: `candidate_refined_stage3_clean5` (5 runs)
- After: `candidate_v2_refined_stage3_clean5` (5 runs)

| metric | before | after | delta | improvement | verdict |
| --- | ---: | ---: | ---: | ---: | --- |
| final_displacement_m | 1.665 | 1.260 | -0.405 | - | reference |
| final_stop_tail_abs_vx_mps | 0.000 | 0.000 | 0.000 | -0.9% | regressed |
| final_stop_tail_abs_wz_radps | 0.000 | 0.000 | -0.000 | 64.6% | improved |
| final_yaw_delta_rad | -0.003 | 0.015 | 0.018 | - | reference |
| max_stop_drift_m | 0.096 | 0.093 | -0.003 | 3.1% | improved |
| max_stop_yaw_drift_rad | 0.014 | 0.010 | -0.004 | 27.0% | improved |
| mean_abs_vx_error_mps | 0.016 | 0.022 | 0.006 | -38.6% | regressed |
| mean_abs_wz_error_radps | 0.040 | 0.030 | -0.009 | 23.6% | improved |
| median_vx_gain | 1.069 | 1.092 | 0.023 | -33.1% | regressed |
| median_wz_gain | -0.060 | 0.092 | 0.152 | 14.3% | improved |
| path_length_m | 1.668 | 1.261 | -0.406 | - | reference |
| total_stop_drift_m | 0.215 | 0.219 | 0.004 | -1.7% | regressed |
| final_delta_radius_m | 0.137 | 0.022 | -0.116 | 84.3% | improved |
