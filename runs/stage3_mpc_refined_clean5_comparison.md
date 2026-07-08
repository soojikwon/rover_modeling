# Drive Performance Comparison

- Before: `current_refined_stage3_clean5` (5 runs)
- After: `candidate_refined_stage3_clean5` (5 runs)

| metric | before | after | delta | improvement | verdict |
| --- | ---: | ---: | ---: | ---: | --- |
| final_displacement_m | 1.288 | 1.665 | 0.377 | - | reference |
| final_stop_tail_abs_vx_mps | 0.000 | 0.000 | 0.000 | -0.9% | regressed |
| final_stop_tail_abs_wz_radps | 0.000 | 0.000 | 0.000 | -277.5% | regressed |
| final_yaw_delta_rad | 0.006 | -0.003 | -0.009 | - | reference |
| max_stop_drift_m | 0.096 | 0.096 | 0.000 | -0.1% | regressed |
| max_stop_yaw_drift_rad | 0.006 | 0.014 | 0.009 | -156.0% | regressed |
| mean_abs_vx_error_mps | 0.023 | 0.016 | -0.007 | 31.8% | improved |
| mean_abs_wz_error_radps | 0.019 | 0.040 | 0.021 | -114.6% | regressed |
| median_vx_gain | 1.081 | 1.069 | -0.011 | 14.1% | improved |
| median_wz_gain | 0.426 | -0.060 | -0.487 | -84.9% | regressed |
| path_length_m | 1.290 | 1.668 | 0.378 | - | reference |
| total_stop_drift_m | 0.219 | 0.215 | -0.004 | 1.8% | improved |
| final_delta_radius_m | 0.226 | 0.137 | -0.088 | 39.1% | improved |
